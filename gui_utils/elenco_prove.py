"""Elenco delle prove salvate: cosa contengono, ordinamento ed eliminazione di quelle meno utili."""

import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from tkinter import messagebox, ttk

from gui_utils.archivio import Prova, elenca_prove, elimina_prova
from utils.esito import righe_esito
from utils.misure import leggi_punti

COLONNE = (("data", "Prova", 150), ("nota", "Nota", 220), ("processo", "Impasto → stesura", 210),
           ("dati", "Dati misurati", 170), ("esito", "Esito", 60))


@dataclass(frozen=True)
class Riassunto:
    """Quanti dati contiene una prova (per decidere se è significativa)."""

    temperature: int    # punti con temperatura dell'impasto
    volumi: int         # punti con volume
    aria: int           # punti con temperatura dell'aria
    esito: bool         # esito compilato
    valido: bool        # False se le misure salvate non si riescono a leggere

    @property
    def vuota(self) -> bool:
        """True se la prova non ha misure né esito (e le misure sono leggibili)."""
        return self.valido and not (self.temperature or self.volumi or self.aria or self.esito)

    @property
    def quantita(self) -> int:
        """Numero totale di valori misurati (per ordinare le prove per ricchezza di dati)."""
        return self.temperature + self.volumi + self.aria

    def testo(self) -> str:
        """'T 5 · V 7 · aria 3', 'nessuna misura' o 'dati non leggibili'."""
        if not self.valido:
            return "dati non leggibili"
        pezzi = [f"{nome} {n}" for nome, n in (("T", self.temperature), ("V", self.volumi),
                                               ("aria", self.aria)) if n]
        return " · ".join(pezzi) if pezzi else "nessuna misura"


def riassumi(p: Prova) -> Riassunto:
    """Conta i punti di temperatura, volume e aria di una prova e verifica se ha un esito."""
    esito = bool(righe_esito(p.vars))
    m = p.misure
    righe = list(m.get("prima", [])) + list(m.get("frigo", [])) + list(m.get("dopo", []))
    try:
        return Riassunto(
            temperature=len(leggi_punti(righe, "misure", "temp")),
            volumi=len(leggi_punti(righe, "misure", "vol", "volume non valido")),
            aria=len(leggi_punti(righe, "misure", "aria", "temperatura dell'aria non valida")),
            esito=esito, valido=True)
    except ValueError:
        return Riassunto(0, 0, 0, esito, valido=False)


def _giorno(testo: object) -> str:
    """'30/11' da una data ISO, o '?' se non è valida."""
    try:
        return f"{date.fromisoformat(str(testo)):%d/%m}"
    except ValueError:
        return "?"


def processo(vars_: dict) -> str:
    """'30/11 16:12 → 01/12 18:30' dalle date e ore salvate; '—' se mancano."""
    try:
        pezzi = []
        for data, ora in (("impasto_data", "impasto_ora"), ("stesura_data", "stesura_ora")):
            h, m = int(float(vars_[ora + "_h"])), int(float(vars_[ora + "_m"]))
            pezzi.append(f"{_giorno(vars_[data])} {h:02d}:{m:02d}")
        return " → ".join(pezzi)
    except (KeyError, ValueError):
        return "—"


class ElencoProve(tk.Toplevel):
    """Finestra con la tabella di tutte le prove, selezione multipla ed eliminazione."""

    def __init__(self, parent: tk.Widget, id_corrente: str,
                 apri: Callable[[str], None]) -> None:
        """Crea la finestra; `apri(id)` apre una prova come corrente (la prova corrente non
        si può eliminare)."""
        super().__init__(parent)
        self.title("Elenco e pulizia delle prove")
        self.geometry("980x460")
        self.id_corrente, self.apri = id_corrente, apri
        self.prove: list[Prova] = []
        self.riassunti: dict[str, Riassunto] = {}
        self._ordine: tuple[str, bool] = ("data", True)    # colonna e verso (True = decrescente)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self.conteggio = ttk.Label(self, padding=(8, 8, 8, 0))
        self.conteggio.grid(row=0, column=0, sticky="w")
        corpo = ttk.Frame(self)
        corpo.grid(row=1, column=0, sticky="nsew", padx=8, pady=8)
        corpo.columnconfigure(0, weight=1)
        corpo.rowconfigure(0, weight=1)
        self.tabella = ttk.Treeview(corpo, columns=[c[0] for c in COLONNE], show="headings",
                                    selectmode="extended")
        for chiave, titolo, larghezza in COLONNE:
            self.tabella.heading(chiave, text=titolo, command=lambda c=chiave: self._ordina(c))
            self.tabella.column(chiave, width=larghezza, anchor="w")
        self.tabella.grid(row=0, column=0, sticky="nsew")
        scorri = ttk.Scrollbar(corpo, orient="vertical", command=self.tabella.yview)
        scorri.grid(row=0, column=1, sticky="ns")
        self.tabella.configure(yscrollcommand=scorri.set)
        self.tabella.bind("<Delete>", lambda _e: self._elimina())
        self.tabella.bind("<Double-1>", lambda _e: self._apri())

        barra = ttk.Frame(self)
        barra.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 8))
        ttk.Button(barra, text="Seleziona le prove vuote", command=self._seleziona_vuote
                   ).pack(side="left")
        ttk.Label(barra, text="(clic sulle intestazioni per ordinare)").pack(side="left", padx=8)
        ttk.Button(barra, text="Chiudi", command=self.destroy).pack(side="right")
        ttk.Button(barra, text="Elimina selezionate", command=self._elimina
                   ).pack(side="right", padx=6)
        ttk.Button(barra, text="Apri come prova corrente", command=self._apri
                   ).pack(side="right")
        self._ricarica()

    # ----------------------------------------------------------------- dati
    def _chiave_ordine(self, p: Prova, colonna: str) -> object:
        """Valore con cui ordinare la prova `p` per la colonna data."""
        r = self.riassunti[p.id]
        return {"data": p.creata, "nota": p.nota.lower(), "processo": processo(p.vars),
                "dati": r.quantita, "esito": r.esito}[colonna]

    def _ordina(self, colonna: str) -> None:
        """Ordina per la colonna cliccata; un secondo clic inverte il verso."""
        precedente, decrescente = self._ordine
        self._ordine = (colonna, not decrescente if colonna == precedente else colonna == "data")
        self._mostra()

    def _ricarica(self) -> None:
        """Rilegge le prove dall'archivio e riempie la tabella."""
        self.prove = elenca_prove()
        self.riassunti = {p.id: riassumi(p) for p in self.prove}
        self._mostra()

    def _mostra(self) -> None:
        """Riempie la tabella con le prove nell'ordine scelto."""
        colonna, decrescente = self._ordine
        self.tabella.delete(*self.tabella.get_children())
        for p in sorted(self.prove, key=lambda q: self._chiave_ordine(q, colonna),
                        reverse=decrescente):
            r = self.riassunti[p.id]
            marca = "● " if p.id == self.id_corrente else ""
            self.tabella.insert("", "end", iid=p.id, values=(
                marca + p.etichetta(con_nota=False), p.nota, processo(p.vars), r.testo(),
                "sì" if r.esito else "—"))
        vuote = sum(1 for r in self.riassunti.values() if r.vuota)
        self.conteggio.configure(
            text=f"{len(self.prove)} prove, {vuote} senza misure né esito.  ● = prova corrente")

    def _selezionate(self) -> list[Prova]:
        """Le prove selezionate nella tabella."""
        scelti = set(self.tabella.selection())
        return [p for p in self.prove if p.id in scelti]

    # -------------------------------------------------------------- azioni
    def _seleziona_vuote(self) -> None:
        """Seleziona le prove senza misure né esito (esclusa la corrente)."""
        self.tabella.selection_set([p.id for p in self.prove
                                    if self.riassunti[p.id].vuota and p.id != self.id_corrente])

    def _elimina(self) -> None:
        """Elimina le prove selezionate dopo conferma; la prova corrente viene sempre saltata."""
        scelte = self._selezionate()
        da_eliminare = [p for p in scelte if p.id != self.id_corrente]
        if len(da_eliminare) < len(scelte):
            messagebox.showinfo("Elenco prove", "La prova corrente non si può eliminare: "
                                "crea prima una nuova prova. Le altre selezionate restano in lista.",
                                parent=self)
        if not da_eliminare:
            return
        domanda = (f"Eliminare {len(da_eliminare)} prov{'a' if len(da_eliminare) == 1 else 'e'}?\n"
                   "L'operazione non si può annullare.")
        if messagebox.askyesno("Elimina prove", domanda, parent=self):
            for p in da_eliminare:
                elimina_prova(p.id)
            self._ricarica()

    def _apri(self) -> None:
        """Apre la prova selezionata (una sola) come prova corrente e chiude la finestra."""
        scelte = self._selezionate()
        if len(scelte) != 1:
            messagebox.showinfo("Elenco prove", "Seleziona una sola prova da aprire.", parent=self)
            return
        self.apri(scelte[0].id)
        self.destroy()

"""Pannello per inserire le misure: prima del frigo, ingresso in frigo, in frigo, fuori frigo."""

import tkinter as tk
from collections.abc import Callable
from datetime import date, datetime, timedelta
from tkinter import ttk

from gui_utils.aiuti import AIUTI
from gui_utils.tooltip import Tooltip
from utils.misure import GIORNI_MAX, ore_da_dict

ROSSO = "#b00020"
SEZIONI = {"prima": "Prima del frigo", "frigo": "In frigo", "dopo": "Fuori frigo (appretto)"}


def _ora_adesso(giorno: int) -> dict:
    """Giorno dato e ora attuale come {"g", "h", "m"} di stringhe."""
    ora = datetime.now()
    return {"g": str(giorno), "h": f"{ora.hour:02d}", "m": f"{ora.minute:02d}"}


class OraGiorno(ttk.Frame):
    """Giorno (1 = giorno dell'impasto) e ora in tre blocchi: G [g] [hh] : [mm]."""

    def __init__(self, parent: tk.Widget, dati: dict) -> None:
        """Crea i tre campi con i valori di `dati` ({"g", "h", "m"}, anche parziale)."""
        super().__init__(parent)
        self.vars = {k: tk.StringVar(value=str(dati.get(k, ""))) for k in ("g", "h", "m")}
        ttk.Label(self, text="G").pack(side="left")
        ttk.Spinbox(self, from_=1, to=GIORNI_MAX, width=2, textvariable=self.vars["g"]
                    ).pack(side="left", padx=(0, 4))
        ttk.Spinbox(self, from_=0, to=23, width=3, wrap=True, format="%02.0f",
                    textvariable=self.vars["h"]).pack(side="left")
        ttk.Label(self, text=":").pack(side="left")
        ttk.Spinbox(self, from_=0, to=59, width=3, wrap=True, format="%02.0f",
                    textvariable=self.vars["m"]).pack(side="left")

    def valore(self) -> dict:
        """Valori dei campi come stringhe: {"g", "h", "m"}."""
        return {k: v.get() for k, v in self.vars.items()}


class RigaMisura(ttk.Frame):
    """Un punto di misura: ora, temperatura dell'impasto (°C), volume (L), temperatura
    dell'aria (°C) e pulsante per toglierlo."""

    def __init__(self, parent: tk.Widget, dati: dict,
                 rimuovi: Callable[["RigaMisura"], None]) -> None:
        """Crea la riga con i valori di `dati`; `rimuovi` è chiamata dal pulsante ×."""
        super().__init__(parent)
        self.ora = OraGiorno(self, dati)
        self.ora.pack(side="left")
        self.temp = tk.StringVar(value=str(dati.get("temp", "")))
        self.vol = tk.StringVar(value=str(dati.get("vol", "")))
        self.aria = tk.StringVar(value=str(dati.get("aria", "")))
        for variabile, unita, chiave in ((self.temp, "°C", "valore_temp"),
                                         (self.vol, "L", "valore_volume"),
                                         (self.aria, "°C aria", "valore_aria")):
            campo = ttk.Entry(self, textvariable=variabile, width=5)
            campo.pack(side="left", padx=(6, 2))
            etichetta = ttk.Label(self, text=unita)
            etichetta.pack(side="left")
            for w in (campo, etichetta):
                Tooltip(w, AIUTI[chiave])
        ttk.Button(self, text="×", width=2, command=lambda: rimuovi(self)
                   ).pack(side="left", padx=(4, 0))

    def valore(self) -> dict:
        """Il punto come dizionario di stringhe: ora, "temp", "vol" e "aria"."""
        return {**self.ora.valore(), "temp": self.temp.get(), "vol": self.vol.get(),
                "aria": self.aria.get()}


class PannelloMisure(ttk.LabelFrame):
    """
    Pannello delle misure. `al_cambio` è chiamata quando si aggiunge o toglie un punto o si
    registra l'ingresso (per salvare). `giorno_oggi` dà il giorno (1..7) da proporre per i
    nuovi punti e `data_base` la data del giorno 1 (per scrivere la data dell'ingresso).
    """

    def __init__(self, parent: tk.Widget, al_cambio: Callable[[], None],
                 giorno_oggi: Callable[[], int], data_base: Callable[[], date]) -> None:
        """Costruisce le liste di punti, il pulsante "Ho messo in frigo" e l'etichetta di τ."""
        super().__init__(parent, text="3) Misure di temperatura e volume", padding=6)
        self.al_cambio, self.giorno_oggi, self.data_base = al_cambio, giorno_oggi, data_base
        self.righe: dict[str, list[RigaMisura]] = {s: [] for s in SEZIONI}
        self.contenitori: dict[str, ttk.Frame] = {}
        self._ingresso: dict | None = None      # {"g","h","m"} dell'ingresso in frigo
        self._edit: OraGiorno | None = None     # campi di modifica, solo mentre si modifica

        self._sezione("prima")
        self.riga_ingresso = ttk.Frame(self)
        self.riga_ingresso.pack(fill="x", pady=(6, 2))
        self.btn_ingresso = ttk.Button(self.riga_ingresso, text="Ho messo in frigo",
                                       command=self._registra_ingresso)
        self.btn_ingresso.pack(side="left")
        Tooltip(self.btn_ingresso, AIUTI["ingresso_frigo"])
        self.box_ingresso = ttk.Frame(self.riga_ingresso)
        self.box_ingresso.pack(side="left", padx=(8, 0))
        self._sezione("frigo")
        self._sezione("dopo")
        self.risultato = ttk.Label(self, text="τ: nessuna misura", wraplength=330, justify="left")
        self.risultato.pack(anchor="w", pady=(6, 0))
        Tooltip(self.risultato, AIUTI["tau_stimato"])

    # ------------------------------------------------------------ costruzione
    def _sezione(self, nome: str) -> None:
        """Intestazione con il pulsante + e il contenitore delle righe della sezione `nome`."""
        testa = ttk.Frame(self)
        testa.pack(fill="x", pady=(4, 0))
        etichetta = ttk.Label(testa, text=SEZIONI[nome])
        etichetta.pack(side="left")
        piu = ttk.Button(testa, text="+", width=3, command=lambda: self.aggiungi(nome))
        piu.pack(side="left", padx=(8, 0))
        for w in (etichetta, piu):
            Tooltip(w, AIUTI["misure_" + nome])
        self.contenitori[nome] = ttk.Frame(self)
        self.contenitori[nome].pack(fill="x")

    def aggiungi(self, sezione: str, dati: dict | None = None, notifica: bool = True) -> None:
        """Aggiunge una riga; senza `dati` propone giorno e ora attuali."""
        riga = RigaMisura(self.contenitori[sezione],
                          dati or {**_ora_adesso(self.giorno_oggi()), "temp": "", "vol": "", "aria": ""},
                          lambda r, s=sezione: self._rimuovi(s, r))
        riga.pack(anchor="w", pady=1)
        self.righe[sezione].append(riga)
        if notifica:
            self.al_cambio()

    def _comprimi(self) -> None:
        """Un contenitore svuotato mantiene l'altezza di prima: la azzera."""
        for sezione, contenitore in self.contenitori.items():
            if not self.righe[sezione]:
                contenitore.configure(height=1)

    def _rimuovi(self, sezione: str, riga: RigaMisura) -> None:
        """Toglie una riga dalla sezione e notifica il cambiamento."""
        self.righe[sezione].remove(riga)
        riga.destroy()
        self._comprimi()
        self.al_cambio()

    # ------------------------------------------------- ingresso in frigo
    def _svuota_ingresso(self) -> None:
        """Toglie i widget accanto al pulsante "Ho messo in frigo"."""
        for w in self.box_ingresso.winfo_children():
            w.destroy()

    def _testo_ingresso(self, d: dict) -> str:
        """'30/11/2026 18:20' (data reale = data della prova + giorni)."""
        try:
            ore_da_dict(d)
            giorno = self.data_base() + timedelta(days=int(float(d["g"])) - 1)
            return f"{giorno:%d/%m/%Y} {int(float(d['h'])):02d}:{int(float(d['m'])):02d}"
        except ValueError:
            return "ora non valida"

    def _vista_ingresso(self) -> None:
        """Solo data e ora accanto al pulsante, più il pulsante per modificarle."""
        self._svuota_ingresso()
        self._edit = None
        if self._ingresso is None:
            return
        ttk.Label(self.box_ingresso, text=self._testo_ingresso(self._ingresso)
                  ).pack(side="left")
        b = ttk.Button(self.box_ingresso, text="Modifica", command=self._modifica_ingresso)
        b.pack(side="left", padx=(8, 0))
        Tooltip(b, AIUTI["ingresso_modifica"])

    def _modifica_ingresso(self) -> None:
        """Mostra i campi giorno, ora e minuti con OK (conferma) e × (rimuove la registrazione)."""
        self._svuota_ingresso()
        self._edit = OraGiorno(self.box_ingresso, self._ingresso or {})
        self._edit.pack(side="left")
        ttk.Button(self.box_ingresso, text="OK", width=4, command=self._conferma_ingresso
                   ).pack(side="left", padx=(6, 0))
        ttk.Button(self.box_ingresso, text="×", width=2, command=self._rimuovi_ingresso
                   ).pack(side="left", padx=(4, 0))

    def _conferma_ingresso(self) -> None:
        """Applica la modifica dell'ingresso se l'ora è valida, altrimenti resta in modifica."""
        if self._edit is None:
            return
        d = self._edit.valore()
        try:
            ore_da_dict(d, "ingresso in frigo")
        except ValueError as e:
            self.mostra_risultato(f"Errore: {e}", errore=True)
            return
        self._ingresso = d
        self._vista_ingresso()
        self.al_cambio()

    def _rimuovi_ingresso(self) -> None:
        """Cancella la registrazione dell'ingresso in frigo."""
        self._ingresso = None
        self._vista_ingresso()
        self.al_cambio()

    def _registra_ingresso(self) -> None:
        """Registra data e ora attuali come ingresso in frigo."""
        self._ingresso = _ora_adesso(self.giorno_oggi())
        self._vista_ingresso()
        self.al_cambio()

    # ----------------------------------------------------------------- dati
    def get(self) -> dict:
        """Misure come scritte nei campi (stringhe): la validazione è in utils/misure.py."""
        ingresso = self._edit.valore() if self._edit else self._ingresso
        return {"prima": [r.valore() for r in self.righe["prima"]],
                "ingresso": dict(ingresso) if ingresso else None,
                "frigo": [r.valore() for r in self.righe["frigo"]],
                "dopo": [r.valore() for r in self.righe["dopo"]]}

    def set(self, misure: dict) -> None:
        """Sostituisce tutte le righe e l'ingresso con quelli di `misure`."""
        for sezione in self.righe:
            for r in self.righe[sezione]:
                r.destroy()
            self.righe[sezione] = []
            for d in misure.get(sezione, []):
                self.aggiungi(sezione, d, notifica=False)
        self._comprimi()
        ingresso = misure.get("ingresso")
        self._ingresso = dict(ingresso) if ingresso else None
        self._vista_ingresso()

    def mostra_risultato(self, testo: str, errore: bool = False) -> None:
        """Mostra sotto le liste il riepilogo di τ (o un errore, in rosso)."""
        self.risultato.configure(text=testo, foreground=ROSSO if errore else "")

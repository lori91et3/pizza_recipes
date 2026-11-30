"""Finestra con le prove passate: elenco, dettaglio con misure e grafico, apri, elimina."""

import tkinter as tk
from collections.abc import Callable
from datetime import date
from tkinter import messagebox, ttk

from gui_utils.archivio import Prova, elenca_prove, elimina_prova
from gui_utils.calendario import formatta_data
from gui_utils.grafico_temperature import GraficoTemperature
from utils.esito import righe_esito
from utils.misure import MisureModello, da_misure, formatta_ora, leggi_punti, ore_da_dict


def _num(vars_: dict, chiave: str, default: float) -> float:
    """Numero dal campo `chiave` dei campi salvati, `default` se manca o non è valido."""
    try:
        return float(str(vars_.get(chiave, default)).replace(",", "."))
    except ValueError:
        return default


def _ora(vars_: dict, chiave: str) -> float | None:
    """Ora del giorno (ore decimali) dai campi salvati `<chiave>_h` e `<chiave>_m`; None se mancano."""
    try:
        return int(float(vars_[chiave + "_h"])) + int(float(vars_[chiave + "_m"])) / 60
    except (KeyError, ValueError):
        return None


def _quando(vars_: dict) -> str:
    """'Impasto: lun 30/11/2026 16:12, stesura: mar 01/12/2026 18:30'; vuoto se mancano le date."""
    try:
        pezzi = []
        for nome, data, ora in (("Impasto", "impasto_data", "impasto_ora"),
                                ("stesura", "stesura_data", "stesura_ora")):
            giorno = formatta_data(date.fromisoformat(str(vars_[data])))
            h, m = int(float(vars_[ora + "_h"])), int(float(vars_[ora + "_m"]))
            pezzi.append(f"{nome}: {giorno} {h:02d}:{m:02d}")
        return ", ".join(pezzi)
    except (KeyError, ValueError):
        return ""


def descrivi(p: Prova) -> tuple[list[str], MisureModello | None, float, float]:
    """(righe di testo, misure elaborate o None, T ambiente, T frigo) per una prova."""
    v = p.vars
    t_amb, t_frigo = _num(v, "temp_amb", 20.0), _num(v, "temp_frigo", 4.0)
    righe = [f"Prova del {p.etichetta()}"
             + (f"  (programma {p.versione})" if p.versione else "")]
    if v:
        righe += [
            f"Ricetta: {v.get('tipo_ricetta', '?')}, acqua {v.get('acqua', '?')} %, "
            f"sale {v.get('sale', '?')} %, lievito {v.get('lievito', '?')} % "
            f"({v.get('tipo_lievito', '?')}), {v.get('n_panetti', '?')} × {v.get('peso_panetto', '?')} g",
            f"Ambiente: {t_amb:g} °C, frigo {t_frigo:g} °C, W {v.get('w_min', '?')}"
            + (f"-{v['w_max']}" if v.get("w_max") else ""),
            f"Staglio prima del frigo: {'sì' if v.get('staglio') else 'no'}",
        ]
        quando = _quando(v)
        if quando:
            righe.insert(2, quando)
        if v.get("q10_liev"):
            righe.append(
                f"Costanti: obiettivi {v.get('obiettivo_puntata', '?')} e "
                f"{v.get('obiettivo_appretto', '?')} h-eq, lievito di riferimento "
                f"{v.get('y_rif', '?')} %, Q10 lievitazione {v['q10_liev']} e maturazione "
                f"{v.get('q10_matur', '?')}")
    m = p.misure
    try:
        for nome, chiave in (("Prima del frigo", "prima"), ("In frigo", "frigo"),
                             ("Fuori frigo", "dopo")):
            punti = leggi_punti(m.get(chiave, []), nome)
            if punti:
                righe.append(f"{nome}: " + ", ".join(
                    f"{formatta_ora(x.t)[3:]} {x.temp:g} °C" if x.t < 24 else
                    f"{formatta_ora(x.t)} {x.temp:g} °C" for x in punti))
        if m.get("ingresso"):
            righe.append(f"Ingresso in frigo: {formatta_ora(ore_da_dict(m['ingresso']))}")
        mm = da_misure(m, t_amb, t_frigo, bool(v.get("staglio")), _ora(v, "impasto_ora"))
    except ValueError as e:
        return righe + [f"Misure non valide: {e}"], None, t_amb, t_frigo
    if not (mm.prima or mm.frigo or mm.dopo):
        righe.append("Nessuna misura di temperatura.")
    esito = righe_esito(v)
    return righe + [""] + mm.righe + ([""] + esito if esito else []), mm, t_amb, t_frigo


class Storico(tk.Toplevel):
    """Finestra con l'elenco delle prove e, per quella scelta, dettaglio e grafico."""

    def __init__(self, parent: tk.Widget, id_corrente: str,
                 apri: Callable[[str], None]) -> None:
        """Crea la finestra; `apri(id)` è chiamata dal pulsante "Apri come prova corrente"."""
        super().__init__(parent)
        self.title("Storico delle prove")
        self.geometry("980x600")
        self.id_corrente, self.apri = id_corrente, apri
        self.prove: list[Prova] = []
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self.lista = tk.Listbox(self, width=30, exportselection=False)
        self.lista.grid(row=0, column=0, sticky="ns", padx=(8, 4), pady=8)
        self.lista.bind("<<ListboxSelect>>", lambda _e: self._mostra())

        dx = ttk.Frame(self)
        dx.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=8)
        dx.columnconfigure(0, weight=1)
        dx.rowconfigure(0, weight=1)
        self.testo = tk.Text(dx, height=14, font=("Consolas", 10), wrap="word", state="disabled")
        self.testo.grid(row=0, column=0, sticky="nsew")
        self.testo.tag_configure("nota", foreground="#b00020")
        self.grafico = GraficoTemperature(dx)
        self.grafico.grid(row=1, column=0, sticky="ew", pady=(6, 0))

        barra = ttk.Frame(self)
        barra.grid(row=1, column=0, columnspan=2, sticky="e", padx=8, pady=(0, 8))
        ttk.Button(barra, text="Apri come prova corrente", command=self._apri).pack(side="left")
        ttk.Button(barra, text="Elimina", command=self._elimina).pack(side="left", padx=6)
        ttk.Button(barra, text="Chiudi", command=self.destroy).pack(side="left")
        self._ricarica()

    def _ricarica(self) -> None:
        """Rilegge le prove dall'archivio e riempie l'elenco."""
        self.prove = elenca_prove()
        self.lista.delete(0, "end")
        for p in self.prove:
            self.lista.insert("end", ("● " if p.id == self.id_corrente else "   ") + p.etichetta())
        if self.prove:
            self.lista.selection_set(0)
        self._mostra()

    def _selezionata(self) -> Prova | None:
        """La prova scelta nell'elenco, o None."""
        sel = self.lista.curselection()
        return self.prove[sel[0]] if sel else None

    def _mostra(self) -> None:
        """Mostra dettaglio e grafico della prova scelta."""
        p = self._selezionata()
        self.testo.configure(state="normal")
        self.testo.delete("1.0", "end")
        if p is None:
            self.testo.insert("end", "Nessuna prova salvata.")
            self.grafico.mostra(None, 0, 0)
        else:
            righe, mm, t_amb, t_frigo = descrivi(p)
            for riga in righe:
                self.testo.insert("end", riga + "\n",
                                  "nota" if riga.startswith(("  ! ", "Misure non valide")) else "")
            self.grafico.mostra(mm, t_amb, t_frigo)
        self.testo.configure(state="disabled")

    def _apri(self) -> None:
        """Apre la prova scelta come prova corrente e chiude la finestra."""
        p = self._selezionata()
        if p is not None:
            self.apri(p.id)
            self.destroy()

    def _elimina(self) -> None:
        """Elimina la prova scelta dopo conferma; la prova corrente non si può eliminare."""
        p = self._selezionata()
        if p is None:
            return
        if p.id == self.id_corrente:
            messagebox.showinfo("Storico", "La prova corrente non si può eliminare: "
                                "crea prima una nuova prova.", parent=self)
            return
        if messagebox.askyesno("Elimina prova", f"Eliminare la prova del {p.etichetta()}?",
                               parent=self):
            elimina_prova(p.id)
            self._ricarica()

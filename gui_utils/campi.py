"""Costruzione e lettura dei campi del modulo (numeri, scelte, spunte, orari, date)."""

import tkinter as tk
from collections.abc import Callable
from datetime import date
from tkinter import ttk

from gui_utils.aiuti import AIUTI
from gui_utils.calendario import SelettoreDataOra
from gui_utils.tooltip import Tooltip


def _txt(x: float | None) -> str:
    """Valore di default come testo (la virgola decimale è ammessa in ingresso)."""
    return "" if x is None else f"{x:g}"


def _hm(ore: float) -> tuple[str, str]:
    """Ore decimali -> ('HH', 'MM')."""
    minuti = round(ore * 60)
    return f"{minuti // 60:02d}", f"{minuti % 60:02d}"


class Campi:
    """Raccoglie le variabili dei campi e i gruppi di widget da abilitare o disabilitare."""

    def __init__(self) -> None:
        """Crea i contenitori vuoti delle variabili e dei gruppi di widget."""
        self.vars: dict[str, tk.Variable] = {}
        self.predefiniti: dict[str, str | bool] = {}   # valori iniziali, per `ripristina`
        self.gruppi: dict[str, list[tk.Widget]] = {}

    # ------------------------------------------------------------ costruzione
    @staticmethod
    def gruppo(parent: tk.Widget, titolo: str) -> ttk.LabelFrame:
        """Crea un riquadro con titolo dentro `parent`."""
        f = ttk.LabelFrame(parent, text=titolo, padding=6)
        f.pack(fill="x", pady=(0, 6))
        return f

    def _registra(self, w: tk.Widget, chiave: str, gruppo: str | None) -> None:
        """Aggiunge il suggerimento al widget e lo mette nel gruppo (se dato)."""
        Tooltip(w, AIUTI[chiave])
        if gruppo:
            self.gruppi.setdefault(gruppo, []).append(w)

    def _etichetta(self, f: tk.Widget, riga: int, chiave: str, testo: str) -> None:
        """Crea l'etichetta del campo `chiave` con il suo suggerimento."""
        lbl = ttk.Label(f, text=testo)
        lbl.grid(row=riga, column=0, sticky="w")
        Tooltip(lbl, AIUTI[chiave])

    def num(self, f: tk.Widget, riga: int, chiave: str, etichetta: str,
            valore: float | None, gruppo: str | None = None) -> int:
        """Campo numerico con etichetta; restituisce la riga successiva. Riusa la variabile
        se esiste già (per i campi in finestre aperte a richiesta, definiti con `definisci_num`)."""
        self._etichetta(f, riga, chiave, etichetta)
        self.definisci_num(chiave, valore)
        e = ttk.Entry(f, textvariable=self.vars[chiave], width=10)
        e.grid(row=riga, column=1, padx=(8, 0))
        self._registra(e, chiave, gruppo)
        return riga + 1

    def combo(self, f: tk.Widget, riga: int, chiave: str, etichetta: str, valore: str,
              valori: list[str], gruppo: str | None = None) -> int:
        """Campo a scelta con etichetta; restituisce la riga successiva."""
        self._etichetta(f, riga, chiave, etichetta)
        self.vars[chiave] = tk.StringVar(value=valore)
        c = ttk.Combobox(f, textvariable=self.vars[chiave], values=valori,
                         state="readonly", width=8)
        c.grid(row=riga, column=1, padx=(8, 0))
        self._registra(c, chiave, gruppo)
        return riga + 1

    def spunta(self, parent: tk.Widget, chiave: str, testo: str, valore: bool) -> ttk.Checkbutton:
        """Crea la spunta (riusando la variabile se esiste già); il chiamante la posiziona."""
        self.definisci_spunta(chiave, valore)
        c = ttk.Checkbutton(parent, text=testo, variable=self.vars[chiave])
        Tooltip(c, AIUTI[chiave])
        return c

    def definisci_num(self, chiave: str, valore: float | None) -> None:
        """Crea la variabile di un campo numerico (se non esiste già), senza widget."""
        if chiave not in self.vars:
            self.vars[chiave] = tk.StringVar(value=_txt(valore))
            self.predefiniti[chiave] = _txt(valore)

    def definisci_spunta(self, chiave: str, valore: bool) -> None:
        """Crea la variabile di una spunta (se non esiste già), senza widget."""
        if chiave not in self.vars:
            self.vars[chiave] = tk.BooleanVar(value=valore)
            self.predefiniti[chiave] = valore

    def ripristina(self, chiavi: list[str]) -> None:
        """Riporta i campi `chiavi` al loro valore iniziale (quelli senza valore iniziale noto
        restano come sono)."""
        for chiave in chiavi:
            if chiave in self.predefiniti:
                self.vars[chiave].set(self.predefiniti[chiave])

    def definisci_ora(self, chiave: str, ore: float) -> None:
        """Crea le variabili di un'ora (se non esistono già), senza widget: i campi
        possono stare in una finestra aperta solo a richiesta e il valore resta salvato."""
        if chiave + "_h" not in self.vars:
            h, m = _hm(ore)
            self.vars[chiave + "_h"] = tk.StringVar(value=h)
            self.vars[chiave + "_m"] = tk.StringVar(value=m)

    def ora(self, f: tk.Widget, riga: int, chiave: str, etichetta: str, ore: float) -> int:
        """Ora del giorno in due blocchi: ore e minuti (riusa le variabili esistenti)."""
        self._etichetta(f, riga, chiave, etichetta)
        self.definisci_ora(chiave, ore)
        box = ttk.Frame(f)
        box.grid(row=riga, column=1, padx=(8, 0), sticky="w")
        for sfx, massimo in (("_h", 23), ("_m", 59)):
            if sfx == "_m":
                ttk.Label(box, text=":").pack(side="left")
            s = ttk.Spinbox(box, from_=0, to=massimo, width=3, wrap=True, format="%02.0f",
                            textvariable=self.vars[chiave + sfx])
            s.pack(side="left")
            Tooltip(s, AIUTI[chiave])
        return riga + 1

    def definisci_data(self, chiave: str, giorno: date) -> None:
        """Crea la variabile di una data (testo ISO), se non esiste già."""
        if chiave not in self.vars:
            self.vars[chiave] = tk.StringVar(value=giorno.isoformat())

    def data_ora(self, f: tk.Widget, riga: int, chiave: str, etichetta: str, ore: float,
                 chiave_data: str, giorno: date,
                 minima: Callable[[], date | None] | None = None) -> int:
        """Data (con calendario a comparsa) e ora in due blocchi; `chiave` è la chiave
        dell'ora (`<chiave>_h`, `<chiave>_m`) e dei suggerimenti, `chiave_data` quella della data."""
        self._etichetta(f, riga, chiave, etichetta)
        self.definisci_ora(chiave, ore)
        self.definisci_data(chiave_data, giorno)
        selettore = SelettoreDataOra(f, self.vars[chiave_data], self.vars[chiave + "_h"],
                                     self.vars[chiave + "_m"], minima)
        selettore.grid(row=riga, column=1, padx=(8, 0), sticky="w")
        for w in selettore.winfo_children():
            Tooltip(w, AIUTI[chiave])
        return riga + 1

    # ----------------------------------------------------------------- stati
    def abilita(self, gruppo: str, attivo: bool) -> None:
        """Abilita o disabilita tutti i widget del gruppo."""
        for w in self.gruppi.get(gruppo, []):
            if isinstance(w, ttk.Combobox):
                w.configure(state="readonly" if attivo else "disabled")
            else:
                w.configure(state="normal" if attivo else "disabled")

    # --------------------------------------------------------------- lettura
    def n(self, chiave: str, opzionale: bool = False) -> float | None:
        """Numero dal campo `chiave` (virgola ammessa); se vuoto None con `opzionale`, altrimenti ValueError."""
        s = str(self.vars[chiave].get()).strip().replace(",", ".")
        if not s:
            if opzionale:
                return None
            raise ValueError(f"campo vuoto: {chiave}")
        try:
            return float(s)
        except ValueError:
            raise ValueError(f"valore non numerico in '{chiave}': {s!r}") from None

    def data(self, chiave: str) -> date:
        """Data dal campo `chiave` (testo ISO); ValueError se non è valida."""
        try:
            return date.fromisoformat(str(self.vars[chiave].get()))
        except ValueError:
            raise ValueError(f"data non valida in '{chiave}'") from None

    def ora_val(self, chiave: str) -> float:
        """Ora del giorno (ore decimali) dai due blocchi."""
        h, m = self.n(chiave + "_h"), self.n(chiave + "_m")
        if h != int(h) or m != int(m) or not (0 <= h <= 23) or not (0 <= m <= 59):
            raise ValueError(f"ora non valida in '{chiave}': {h:g}:{m:g}")
        return h + m / 60

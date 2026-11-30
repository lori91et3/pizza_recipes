"""Selezione di data e ora con un calendario a comparsa (solo tkinter, nessuna dipendenza)."""

import calendar
import tkinter as tk
from collections.abc import Callable
from datetime import date
from tkinter import ttk

GIORNI_ABBR = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"]
INTESTAZIONE = ["Lu", "Ma", "Me", "Gi", "Ve", "Sa", "Do"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
        "settembre", "ottobre", "novembre", "dicembre"]
C_SCELTO, C_OGGI, C_FESTIVO = "#2b7bbf", "#fbe7cc", "#a04040"


def formatta_data(d: date) -> str:
    """'lun 30/11/2026'."""
    return f"{GIORNI_ABBR[d.weekday()]} {d:%d/%m/%Y}"


class Calendario(tk.Toplevel):
    """Finestra con la griglia di un mese: un clic su un giorno lo sceglie e chiude."""

    def __init__(self, parent: tk.Widget, scelta: date, al_scelta: Callable[[date], None],
                 minima: date | None = None) -> None:
        """Apre il calendario sul mese di `scelta`; `al_scelta(data)` riceve il giorno scelto.
        I giorni prima di `minima` (se data) non sono selezionabili."""
        super().__init__(parent)
        self.title("Scegli la data")
        self.transient(parent.winfo_toplevel())
        self.resizable(False, False)
        self.scelta, self.al_scelta, self.minima = scelta, al_scelta, minima
        self.mese = date(scelta.year, scelta.month, 1)

        testa = ttk.Frame(self, padding=(8, 8, 8, 0))
        testa.pack(fill="x")
        ttk.Button(testa, text="◀", width=3, command=lambda: self._sposta(-1)).pack(side="left")
        self.titolo = ttk.Label(testa, anchor="center", font=("Segoe UI", 10, "bold"))
        self.titolo.pack(side="left", expand=True, fill="x")
        ttk.Button(testa, text="▶", width=3, command=lambda: self._sposta(1)).pack(side="right")
        self.griglia = ttk.Frame(self, padding=8)
        self.griglia.pack()
        piede = ttk.Frame(self, padding=(8, 0, 8, 8))
        piede.pack(fill="x")
        ttk.Button(piede, text="Oggi", command=lambda: self._scegli(date.today())).pack(side="left")
        ttk.Button(piede, text="Chiudi", command=self.destroy).pack(side="right")

        self._ridisegna()
        self.bind("<Escape>", lambda _e: self.destroy())
        x = parent.winfo_rootx()
        y = parent.winfo_rooty() + parent.winfo_height() + 2
        self.geometry(f"+{x}+{y}")
        try:
            self.wait_visibility()
            self.grab_set()
        except tk.TclError:
            pass

    def _sposta(self, mesi: int) -> None:
        """Passa al mese successivo (+1) o precedente (-1)."""
        indice = self.mese.year * 12 + self.mese.month - 1 + mesi
        self.mese = date(indice // 12, indice % 12 + 1, 1)
        self._ridisegna()

    def _ridisegna(self) -> None:
        """Ridisegna titolo e griglia dei giorni del mese mostrato."""
        self.titolo.configure(text=f"{MESI[self.mese.month - 1]} {self.mese.year}")
        for w in self.griglia.winfo_children():
            w.destroy()
        for colonna, nome in enumerate(INTESTAZIONE):
            ttk.Label(self.griglia, text=nome, anchor="center", width=4).grid(row=0, column=colonna)
        settimane = calendar.Calendar(firstweekday=0).monthdayscalendar(
            self.mese.year, self.mese.month)
        for riga, settimana in enumerate(settimane, start=1):
            for colonna, numero in enumerate(settimana):
                if numero:
                    self._giorno(riga, colonna, date(self.mese.year, self.mese.month, numero))

    def _giorno(self, riga: int, colonna: int, giorno: date) -> None:
        """Pulsante di un giorno: evidenziato se scelto o se è oggi, spento se prima di `minima`."""
        colori = {}
        if giorno == self.scelta:
            colori = {"bg": C_SCELTO, "fg": "#ffffff"}
        elif giorno == date.today():
            colori = {"bg": C_OGGI}
        if "fg" not in colori and colonna >= 5:
            colori["fg"] = C_FESTIVO
        disabilitato = self.minima is not None and giorno < self.minima
        tk.Button(self.griglia, text=str(giorno.day), width=3, relief="flat", borderwidth=1,
                  state="disabled" if disabilitato else "normal",
                  command=lambda g=giorno: self._scegli(g), **colori
                  ).grid(row=riga, column=colonna, padx=1, pady=1)

    def _scegli(self, giorno: date) -> None:
        """Comunica il giorno scelto e chiude il calendario."""
        self.al_scelta(giorno)
        self.destroy()


class SelettoreDataOra(ttk.Frame):
    """Data (con calendario a comparsa) e ora in due blocchi: [lun 30/11/2026] ▾  [hh] : [mm]."""

    def __init__(self, parent: tk.Widget, data: tk.StringVar, ore: tk.StringVar,
                 minuti: tk.StringVar, minima: Callable[[], date | None] | None = None) -> None:
        """`data` contiene la data come testo ISO (AAAA-MM-GG); `minima()` dà la data minima."""
        super().__init__(parent)
        self.data, self.minima = data, minima
        self._testo = tk.StringVar()
        campo = ttk.Entry(self, textvariable=self._testo, width=15, state="readonly",
                          cursor="hand2")
        campo.pack(side="left")
        campo.bind("<Button-1>", lambda _e: self.apri())
        ttk.Button(self, text="▾", width=2, command=self.apri).pack(side="left", padx=(2, 8))
        ttk.Spinbox(self, from_=0, to=23, width=3, wrap=True, format="%02.0f",
                    textvariable=ore).pack(side="left")
        ttk.Label(self, text=":").pack(side="left")
        ttk.Spinbox(self, from_=0, to=59, width=3, wrap=True, format="%02.0f",
                    textvariable=minuti).pack(side="left")
        data.trace_add("write", lambda *_: self._aggiorna())
        self._aggiorna()

    def valore(self) -> date | None:
        """La data scelta, o None se il testo non è una data valida."""
        try:
            return date.fromisoformat(self.data.get())
        except ValueError:
            return None

    def _aggiorna(self) -> None:
        """Mostra la data nel formato 'lun 30/11/2026' (o un avviso se non è valida)."""
        d = self.valore()
        self._testo.set(formatta_data(d) if d else "data non valida")

    def apri(self) -> None:
        """Apre il calendario sulla data attuale."""
        Calendario(self, self.valore() or date.today(), lambda d: self.data.set(d.isoformat()),
                   self.minima() if self.minima else None)

"""Timeline del processo: fasi colorate lungo l'asse del tempo e frecce sugli eventi."""

import tkinter as tk
from tkinter import font as tkfont

from utils.calcoli_tempo import fmt
from utils.pianificazione import Piano

SFONDO = "#fafafa"
MARGINE = 64          # px ai lati: lascia spazio alle etichette degli estremi
Y_BARRA, H_BARRA = 82, 30   # sopra la barra e sotto restano 3 righe di etichetta
Y_ASSE = 196

COLORI_FASI = {"Puntata": "#f0a04b", "Frigo": "#6fb7e9", "Appretto": "#7bc47f"}


class Timeline(tk.Canvas):
    """Canvas con le fasi del processo lungo l'asse del tempo e le frecce sugli eventi."""

    def __init__(self, parent: tk.Widget) -> None:
        """Crea il canvas; si ridisegna quando cambia la larghezza."""
        super().__init__(parent, height=Y_ASSE + 34, background=SFONDO, highlightthickness=0)
        self.f = tkfont.nametofont("TkDefaultFont")
        self.fb = self.f.copy()
        self.fb.configure(weight="bold")
        self._piano: Piano | None = None
        self._staglio = False
        self._msg = ""
        self._larg = 0
        self.bind("<Configure>", self._su_configure)

    def mostra(self, piano: Piano, staglio_prima_frigo: bool) -> None:
        """Mostra il calendario di `piano`; `staglio_prima_frigo` cambia le note degli eventi."""
        self._piano, self._staglio, self._msg = piano, staglio_prima_frigo, ""
        self._disegna()

    def vuoto(self, messaggio: str = "") -> None:
        """Svuota la timeline, con un messaggio al centro."""
        self._piano, self._msg = None, messaggio
        self._disegna()

    def _su_configure(self, e: tk.Event) -> None:
        """Ridisegna quando cambia la larghezza."""
        if e.width != self._larg:
            self._larg = e.width
            self._disegna()

    # ------------------------------------------------------------- disegno
    def _disegna(self) -> None:
        """Disegna le tre fasi, le frecce degli eventi e l'asse del tempo."""
        self.delete("all")
        if self._larg < 200:
            return
        if self._piano is None:
            if self._msg:
                self.create_text(self._larg / 2, Y_BARRA + H_BARRA / 2, text=self._msg,
                                 font=self.f, fill="#666666")
            return
        t = self._piano.tempi
        t0, t1 = t["impasto"], t["stesura"]
        if t1 <= t0:
            return
        larg = self._larg - 2 * MARGINE

        def x(ore: float) -> float:
            """Ora (h dalla mezzanotte di G1) -> coordinata x."""
            return MARGINE + (ore - t0) / (t1 - t0) * larg

        pr = self._piano.processo
        fasi = [("Puntata", t0, t["frigo_start"], pr["ore_punt"]),
                ("Frigo", t["frigo_start"], t["appretto"], t["ore_frigo"]),
                ("Appretto", t["appretto"], t1, pr["ore_appr"])]
        for nome, a, b, ore in fasi:
            if b <= a:
                continue
            self.create_rectangle(x(a), Y_BARRA, x(b), Y_BARRA + H_BARRA,
                                  fill=COLORI_FASI[nome], outline="#ffffff")
            w = x(b) - x(a)
            testo = next((s for s in (f"{nome} {ore:.1f} h", f"{ore:.1f} h")
                          if w >= self.f.measure(s) + 8), "")
            if testo:
                self.create_text((x(a) + x(b)) / 2, Y_BARRA + H_BARRA / 2, text=testo,
                                 font=self.f, fill="#222222")

        eventi = [  # (nome, dettaglio, ora, sopra la barra?)
            ("Impasto", "pieghe ogni 30 min", t0, True),
            ("In frigo", "dopo staglio" if self._staglio else "blocco unico", t["frigo_start"], False),
            ("Fuori frigo", "appretto" if self._staglio else "staglio + appretto", t["appretto"], True),
            ("Stesura", "", t1, False),
        ]
        for nome, dettaglio, ora, sopra in eventi:
            self._evento(x(ora), nome, dettaglio, fmt(ora, upper=True), sopra)
        self._asse(t0, t1, x)

    def _evento(self, px: float, nome: str, dettaglio: str, quando: str, sopra: bool) -> None:
        """Etichetta con freccia che punta alla barra, sopra o sotto."""
        riga = self.f.metrics("linespace")
        righe = [(nome, self.fb), (quando, self.f)] + ([(dettaglio, self.f)] if dettaglio else [])
        if sopra:
            y_fine, y_barra, y = Y_BARRA - 18, Y_BARRA, 4
            self.create_line(px, y_fine, px, y_barra, arrow=tk.LAST, width=2, fill="#444444")
        else:
            y_fine, y_barra = Y_BARRA + H_BARRA + 18, Y_BARRA + H_BARRA
            self.create_line(px, y_fine, px, y_barra, arrow=tk.LAST, width=2, fill="#444444")
            y = y_fine + 2
        for testo, carattere in righe:
            self.create_text(px, y, anchor="n", text=testo, font=carattere, fill="#222222")
            y += riga

    def _asse(self, t0: float, t1: float, x) -> None:
        """Asse del tempo con una tacca ogni 6 ore e il cambio di giorno evidenziato."""
        self.create_line(x(t0), Y_ASSE, x(t1), Y_ASSE, fill="#888888")
        ora = int(t0 // 6 + 1) * 6
        while ora <= t1:
            giorno = ora % 24 == 0
            self.create_line(x(ora), Y_ASSE - (6 if giorno else 3), x(ora),
                             Y_ASSE + (6 if giorno else 3), fill="#444444" if giorno else "#888888")
            etichetta = f"G{int(ora // 24) + 1}" if giorno else f"{int(ora % 24):02d}"
            self.create_text(x(ora), Y_ASSE + 8, anchor="n", text=etichetta, fill="#555555",
                             font=self.fb if giorno else self.f)
            ora += 6

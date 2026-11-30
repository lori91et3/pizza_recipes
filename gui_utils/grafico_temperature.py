"""Grafico delle temperature misurate, con la curva di raffreddamento stimata."""

import tkinter as tk
from tkinter import font as tkfont

from utils.misure import MisureModello, TauStima

SFONDO = "#fafafa"
SX, DX, ALTO, BASSO = 44, 14, 24, 30
COLORE_PRIMA, COLORE_FRIGO, COLORE_CURVA = "#e08a1e", "#2b7bbf", "#1f5f99"
COLORE_DOPO = "#3a9a4a"


class GraficoTemperature(tk.Canvas):
    """Canvas con le temperature misurate e le curve di raffreddamento stimate."""

    def __init__(self, parent: tk.Widget) -> None:
        """Crea il canvas; si ridisegna quando cambia la larghezza."""
        super().__init__(parent, height=240, background=SFONDO, highlightthickness=0)
        self.f = tkfont.nametofont("TkDefaultFont")
        self._dati: tuple[MisureModello, float, float] | None = None
        self._larg = 0
        self.bind("<Configure>", self._su_configure)

    def mostra(self, mm: MisureModello | None, t_amb: float, t_frigo: float) -> None:
        """Mostra le misure `mm` con le temperature ambiente e frigo (None svuota il grafico)."""
        self._dati = None if mm is None else (mm, t_amb, t_frigo)
        self._disegna()

    def _su_configure(self, e: tk.Event) -> None:
        """Ridisegna quando cambia la larghezza."""
        if e.width != self._larg:
            self._larg = e.width
            self._disegna()

    def _disegna(self) -> None:
        """Disegna assi, temperature di riferimento, ingresso in frigo, curve e punti."""
        self.delete("all")
        if self._larg < 150:
            return
        if self._dati is None or not (self._dati[0].prima or self._dati[0].frigo
                                      or self._dati[0].dopo):
            self.create_text(self._larg / 2, 100, text="Nessuna misura di temperatura",
                             font=self.f, fill="#666666")
            return
        mm, t_amb, t_frigo = self._dati
        punti = mm.prima + mm.frigo + mm.dopo
        ts = [p.t for p in punti] + ([mm.ingresso] if mm.ingresso is not None else [])
        t0, t1 = min(ts), max(ts)
        t1 = max(t1, t0 + 1.0)
        t1 += 0.05 * (t1 - t0)
        amb = bool(mm.prima or mm.dopo)
        temps = [p.temp for p in punti] + ([t_amb] if amb else []) + ([t_frigo] if mm.frigo else [])
        y0, y1 = min(temps) - 1, max(temps) + 1
        h = int(self.cget("height"))
        W, H = self._larg - SX - DX, h - ALTO - BASSO

        def px(t: float) -> float:
            """Ora (h dalla mezzanotte di G1) -> coordinata x."""
            return SX + (t - t0) / (t1 - t0) * W

        def py(temp: float) -> float:
            """Temperatura (°C) -> coordinata y."""
            return ALTO + (y1 - temp) / (y1 - y0) * H

        self._assi(t0, t1, y0, y1, px, py, h)
        for env, nome in ((t_amb, "ambiente"), (t_frigo, "frigo")):
            if (nome == "ambiente" and amb) or (nome == "frigo" and mm.frigo):
                self.create_line(SX, py(env), SX + W, py(env), dash=(4, 3), fill="#999999")
                self.create_text(SX + W, py(env) - 2, anchor="se", text=nome, fill="#777777", font=self.f)
        if mm.ingresso is not None:
            self.create_line(px(mm.ingresso), ALTO, px(mm.ingresso), ALTO + H, dash=(2, 3), fill="#444444")
            self.create_text(px(mm.ingresso), ALTO - 2, anchor="s", text="in frigo", font=self.f, fill="#444444")
        for stima, colore in ((mm.tau_ambiente, COLORE_PRIMA), (mm.tau_frigo, COLORE_CURVA),
                              (mm.tau_dopo, COLORE_DOPO)):
            if stima:
                self._curva(stima, colore, px, py, t1)
        for lista, colore in ((mm.prima, COLORE_PRIMA), (mm.frigo, COLORE_FRIGO),
                              (mm.dopo, COLORE_DOPO)):
            for p in lista:
                self.create_oval(px(p.t) - 4, py(p.temp) - 4, px(p.t) + 4, py(p.temp) + 4,
                                 fill=colore, outline="#ffffff")

    def _curva(self, s: TauStima, colore: str, px, py, t_max: float) -> None:
        """Disegna la curva esponenziale stimata `s` fino a quattro τ o a `t_max`."""
        fine = min(t_max, s.t_rif + 4 * s.tau)
        n = 60
        xy = []
        for i in range(n + 1):
            t = s.t_rif + (fine - s.t_rif) * i / n
            xy += [px(t), py(s.temp(t))]
        self.create_line(*xy, fill=colore, width=2, smooth=True)

    def _assi(self, t0: float, t1: float, y0: float, y1: float, px, py, h: int) -> None:
        """Disegna la cornice con le tacche delle temperature e delle ore."""
        W = self._larg - SX - DX
        self.create_rectangle(SX, ALTO, SX + W, h - BASSO, outline="#bbbbbb")
        passo_y = 5 if y1 - y0 > 12 else 2 if y1 - y0 > 5 else 1
        y = int(y0 // passo_y + 1) * passo_y
        while y < y1:
            self.create_line(SX - 3, py(y), SX, py(y), fill="#888888")
            self.create_text(SX - 6, py(y), anchor="e", text=f"{y:g}", font=self.f, fill="#555555")
            y += passo_y
        passo_x = next((p for p in (0.5, 1, 2, 3, 6, 12, 24) if (t1 - t0) / p <= 7), 24)
        t = int(t0 // passo_x + 1) * passo_x
        while t < t1:
            minuti = round(t * 60)
            ora = f"{minuti % 1440 // 60:02d}:{minuti % 60:02d}"
            etichetta = f"G{minuti // 1440 + 1}" if minuti % 1440 == 0 else ora
            self.create_line(px(t), h - BASSO, px(t), h - BASSO + 3, fill="#888888")
            self.create_text(px(t), h - BASSO + 5, anchor="n", text=etichetta, font=self.f, fill="#555555")
            t += passo_x
        self.create_text(4, 4, anchor="nw", text="°C", font=self.f, fill="#555555")

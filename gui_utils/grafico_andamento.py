"""
Andamento nel tempo della prova corrente, due pannelli con lo stesso asse del tempo:
- temperatura dell'impasto: curva del modello e punti misurati;
- volume misurato in litri (asse sinistro) con la lievitazione e la maturazione previste
  dal modello (asse destro, h-eq) e la curva V = a + b·L adattata ai punti.
Sono unità diverse: si confronta la forma, non i valori.
"""

import math
import tkinter as tk
from collections.abc import Callable
from tkinter import font as tkfont

from utils.misure import AdattamentoVolume, Misura, MisureModello
from utils.pianificazione import Piano

SFONDO = "#fafafa"
SX, DX = 56, 56
H_PANNELLO = 118
Y1 = 44                          # alto del pannello della temperatura
Y2 = Y1 + H_PANNELLO + 50        # alto del pannello del volume
RIGA_LEGENDA = 15                # altezza di una riga di legenda (la legenda va a capo)
ALTEZZA = Y2 + H_PANNELLO + 34
FASI = {"Puntata": "#fbe7cc", "Frigo": "#dcecf8", "Appretto": "#dff0df"}
C_MODELLO, C_PRIMA, C_FRIGO, C_DOPO = "#555555", "#e08a1e", "#2b7bbf", "#3a9a4a"
C_VOLUME, C_GAS, C_MATUR, C_ARIA = "#7b3fa0", "#1b9e77", "#a6761d", "#8a8a8a"


def _passo(span: float, n: int = 4) -> float:
    """Passo "tondo" (1, 2, 5 × 10^k) per circa n intervalli."""
    grezzo = span / n if span > 0 else 1.0
    base = 10 ** math.floor(math.log10(grezzo))
    return next(m * base for m in (1, 2, 5, 10) if grezzo <= m * base)


class GraficoAndamento(tk.Canvas):
    """Canvas con i due pannelli (temperatura; volume e lievitazione) della prova corrente."""

    def __init__(self, parent: tk.Widget) -> None:
        """Crea il canvas vuoto; si ridisegna quando cambia la larghezza."""
        super().__init__(parent, height=ALTEZZA, background=SFONDO, highlightthickness=0)
        self.f = tkfont.nametofont("TkDefaultFont")
        self._dati: tuple[Piano, MisureModello, float, AdattamentoVolume | None] | None = None
        self._msg = ""
        self._larg = 0
        self.bind("<Configure>", self._su_configure)

    def mostra(self, piano: Piano, mm: MisureModello, t_frigo: float,
               adattamento: AdattamentoVolume | None = None) -> None:
        """Disegna l'andamento per `piano` con le misure `mm` (e la curva del volume)."""
        self._dati, self._msg = (piano, mm, t_frigo, adattamento), ""
        self._disegna()

    def vuoto(self, messaggio: str = "") -> None:
        """Svuota il grafico, con un messaggio al centro."""
        self._dati, self._msg = None, messaggio
        self._disegna()

    def _su_configure(self, e: tk.Event) -> None:
        """Ridisegna quando cambia la larghezza."""
        if e.width != self._larg:
            self._larg = e.width
            self._disegna()

    # ------------------------------------------------------------- disegno
    def _disegna(self) -> None:
        """Ridisegna tutto: sfondo (cornici, fasi, griglia) e poi i due pannelli."""
        self.delete("all")
        if self._larg < 250:
            return
        if self._dati is None or not self._dati[0].processo["serie"]:
            self.create_text(self._larg / 2, ALTEZZA / 2, font=self.f, fill="#666666",
                             text=self._msg or "Andamento non disponibile")
            return
        piano, mm, t_frigo, adatt = self._dati
        tempi, serie = piano.tempi, piano.processo["serie"]
        t_imp = tempi["impasto"]
        punti_t = mm.prima + mm.frigo + mm.dopo
        punti_aria = mm.aria_prima + mm.aria_frigo + mm.aria_dopo
        tutti = [t_imp, tempi["stesura"]] + [p.t for p in punti_t + mm.volume + punti_aria]
        if mm.ingresso is not None:
            tutti.append(mm.ingresso)
        t0, t1 = min(tutti), max(tutti)
        larg = self._larg - SX - DX

        def px(t: float) -> float:
            """Ora (h dalla mezzanotte di G1) -> coordinata x."""
            return SX + (t - t0) / (t1 - t0) * larg

        passo = max(1, len(serie) // 400)
        campioni = serie[::passo] + [serie[-1]]

        # sfondo: cornici, fasi e griglia del tempo (sotto le curve)
        temps = [s[1] for s in campioni] + [p.temp for p in punti_t + punti_aria] + [t_frigo]
        py1 = self._riquadro(Y1, min(temps) - 1, max(temps) + 1, "sx")
        eq_max = max(max(s[2] for s in campioni), max(s[3] for s in campioni)) * 1.08 or 1.0
        py_eq = self._riquadro(Y2, 0, eq_max, "dx")
        for y in (Y1, Y2):
            self._fasi(y, px, tempi)
        self._asse_x(px, t0, t1)

        # --- pannello 1: temperatura
        self._linea([(px(t_imp + s[0]), py1(s[1])) for s in campioni], C_MODELLO, 2)
        self._punti(punti_aria, C_ARIA, px, py1, "rombo")
        for lista, colore in ((mm.prima, C_PRIMA), (mm.frigo, C_FRIGO), (mm.dopo, C_DOPO)):
            self._punti(lista, colore, px, py1)
        voci_t = [(C_MODELLO, "─", "Temperatura impasto (°C): modello"),
                  (C_PRIMA, "●", "misurata prima del frigo"),
                  (C_FRIGO, "●", "in frigo"), (C_DOPO, "●", "fuori frigo")]
        if punti_aria:
            voci_t.append((C_ARIA, "◆", "aria misurata"))
        self._legenda(Y1 - 34, voci_t)

        # --- pannello 2: volume (sinistra) e modello (destra)
        self._linea([(px(t_imp + s[0]), py_eq(s[2])) for s in campioni], C_GAS, 2)
        self._linea([(px(t_imp + s[0]), py_eq(s[3])) for s in campioni], C_MATUR, 2)
        voci = [(C_GAS, "─", "lievitazione modello (h-eq)"), (C_MATUR, "─", "maturazione (h-eq)")]
        if mm.volume:
            self._volume(mm, adatt, campioni, t_imp, px, voci)
        else:
            self.create_text(SX + larg / 2, Y2 + 12, font=self.f, fill="#888888",
                             text="nessuna misura di volume (scrivila nei punti)")
        self._legenda(Y2 - 34, voci)

        if mm.ingresso is not None:    # ingresso in frigo
            for y in (Y1, Y2):
                self.create_line(px(mm.ingresso), y, px(mm.ingresso), y + H_PANNELLO,
                                 dash=(2, 3), fill="#444444")

    def _volume(self, mm: MisureModello, adatt: AdattamentoVolume | None,
                campioni: list[tuple[float, float, float, float]], t_imp: float,
                px: Callable[[float], float], voci: list[tuple[str, str, str]]) -> None:
        """Volume misurato (asse sinistro, litri) e, se c'è, la curva V = a + b·L adattata."""
        valori = [p.temp for p in mm.volume]
        adattata = [adatt.volume(s[2]) for s in campioni] if adatt else []
        lo, hi = min(valori + adattata), max(valori + adattata)
        margine = (hi - lo) * 0.15 or abs(hi) * 0.1 or 1.0
        lo, hi = lo - margine, hi + margine

        def py_v(v: float) -> float:
            """Volume (L) -> coordinata y."""
            return Y2 + (hi - v) / (hi - lo) * H_PANNELLO

        self._tacche(SX, Y2, lo, hi, "sx", C_VOLUME)
        if adatt:
            self._linea([(px(t_imp + s[0]), py_v(v)) for s, v in zip(campioni, adattata)],
                        C_VOLUME, 1, tratteggio=(4, 3))
            voci.insert(0, (C_VOLUME, "┄", f"V = {adatt.a:.2f} + {adatt.b:.3f}·L"))
        self._linea([(px(p.t), py_v(p.temp)) for p in mm.volume], C_VOLUME, 1)
        self._punti(mm.volume, C_VOLUME, px, py_v, "quadrato")
        voci.insert(0, (C_VOLUME, "■", "volume misurato (L)"))

    def _riquadro(self, y: float, lo: float, hi: float,
                  lato: str) -> Callable[[float], float]:
        """Cornice con tacche sul lato `lato` ("sx" o "dx"); restituisce valore -> y."""
        x = SX if lato == "sx" else self._larg - DX
        self.create_rectangle(SX, y, self._larg - DX, y + H_PANNELLO, outline="#bbbbbb")
        self._tacche(x, y, lo, hi, lato)
        return lambda v: y + (hi - v) / (hi - lo) * H_PANNELLO

    def _tacche(self, x: float, y: float, lo: float, hi: float, lato: str,
                colore: str = "#555555") -> None:
        """Tacche e numeri dell'asse verticale a sinistra ("sx") o a destra ("dx") di x."""
        passo = _passo(hi - lo)
        v = math.ceil(lo / passo) * passo
        while v <= hi + 1e-9:
            yy = y + (hi - v) / (hi - lo) * H_PANNELLO
            segno = -1 if lato == "sx" else 1
            self.create_line(x, yy, x + 3 * segno, yy, fill="#888888")
            self.create_text(x + 5 * segno, yy, anchor="e" if lato == "sx" else "w",
                             text=f"{round(v, 6):g}", font=self.f, fill=colore)
            v += passo

    def _fasi(self, y: float, px: Callable[[float], float], tempi: dict) -> None:
        """Sfondo colorato delle tre fasi (puntata, frigo, appretto) nel pannello a quota y."""
        for nome, a, b in (("Puntata", tempi["impasto"], tempi["frigo_start"]),
                           ("Frigo", tempi["frigo_start"], tempi["appretto"]),
                           ("Appretto", tempi["appretto"], tempi["stesura"])):
            if b > a:
                self.create_rectangle(px(a), y + 1, px(b), y + H_PANNELLO,
                                      fill=FASI[nome], outline="")

    def _linea(self, xy: list[tuple[float, float]], colore: str, spessore: int,
               tratteggio: tuple[int, int] | None = None) -> None:
        """Poligonale che passa per i punti `xy` (se ce ne sono almeno due)."""
        if len(xy) >= 2:
            self.create_line(*[c for p in xy for c in p], fill=colore, width=spessore,
                             dash=tratteggio)

    def _punti(self, punti: list[Misura], colore: str, px: Callable[[float], float],
               py: Callable[[float], float], forma: str = "cerchio") -> None:
        """Marcatori ("cerchio", "quadrato" o "rombo") per i punti misurati."""
        for p in punti:
            x, y = px(p.t), py(p.temp)
            if forma == "rombo":
                self.create_polygon(x, y - 5, x + 5, y, x, y + 5, x - 5, y, fill=colore,
                                    outline="#ffffff")
            elif forma == "quadrato":
                self.create_rectangle(x - 4, y - 4, x + 4, y + 4, fill=colore, outline="#ffffff")
            else:
                self.create_oval(x - 4, y - 4, x + 4, y + 4, fill=colore, outline="#ffffff")

    def _legenda(self, y: float, voci: list[tuple[str, str, str]]) -> None:
        """Legenda a partire dalla quota y: (colore, simbolo, testo) per ogni voce; va a
        capo su una nuova riga quando non c'è più spazio."""
        x = SX
        for colore, simbolo, testo in voci:
            larghezza = self.f.measure(simbolo) + 3 + self.f.measure(testo)
            if x > SX and x + larghezza > self._larg - 8:
                x, y = SX, y + RIGA_LEGENDA
            self.create_text(x, y, anchor="w", text=simbolo, fill=colore, font=self.f)
            self.create_text(x + self.f.measure(simbolo) + 3, y, anchor="w", text=testo,
                             fill="#333333", font=self.f)
            x += larghezza + 14

    def _asse_x(self, px: Callable[[float], float], t0: float, t1: float) -> None:
        """Asse del tempo sotto il pannello del volume, con griglia verticale in entrambi."""
        y = Y2 + H_PANNELLO
        passo = next((p for p in (0.5, 1, 2, 3, 6, 12, 24) if (t1 - t0) / p <= 8), 24)
        t = math.ceil(t0 / passo) * passo
        while t <= t1:
            minuti = round(t * 60)
            etichetta = f"G{minuti // 1440 + 1}" if minuti % 1440 == 0 else \
                f"{minuti % 1440 // 60:02d}:{minuti % 60:02d}"
            for ya, yb in ((Y1, Y1 + H_PANNELLO), (Y2, y)):
                self.create_line(px(t), ya, px(t), yb, fill="#e4e4e4")
            self.create_line(px(t), y, px(t), y + 3, fill="#888888")
            self.create_text(px(t), y + 5, anchor="n", text=etichetta, font=self.f, fill="#555555")
            t += passo

"""Barra colorata con le quantità degli ingredienti (una barra per impasto, biga, rinfresco)."""

import tkinter as tk
from tkinter import font as tkfont

from utils.ingredienti import Ingredienti

SFONDO = "#fafafa"
MARGINE = 8
ALTEZZA_BARRA = 26
LARGHEZZA_MIN_SEGMENTO = 3

# nome: (colore di riempimento, colore del testo)
COLORI: dict[str, tuple[str, str]] = {
    "Farina": ("#e3b04b", "#222222"),
    "Acqua": ("#4f9bd9", "#102030"),
    "Sale": ("#9aa5b1", "#222222"),
    "Lievito": ("#d4577b", "#ffffff"),
    "Olio": ("#9bb23c", "#222222"),
    "Malto": ("#8a5a32", "#ffffff"),
    "Sale, olio, malto": ("#9aa5b1", "#222222"),
}

Segmenti = list[tuple[str, float]]


def righe_barre(ing: Ingredienti) -> list[tuple[str, float, Segmenti]]:
    """[(titolo, peso totale, segmenti)] per le barre da disegnare."""
    totale: Segmenti = [("Farina", ing.farina), ("Acqua", ing.acqua), ("Sale", ing.sale),
                        ("Lievito", ing.lievito), ("Olio", ing.olio), ("Malto", ing.malto)]
    righe = [("Impasto", ing.peso_impasto, totale)]
    if ing.biga and ing.rinfresco:
        b, r = ing.biga, ing.rinfresco
        righe.append(("Biga", b.peso, [("Farina", b.farina), ("Acqua", b.acqua),
                                       ("Lievito", b.lievito)]))
        altro = r.peso - r.farina - r.acqua - r.lievito
        righe.append(("Rinfresco", r.peso, [("Farina", r.farina), ("Acqua", r.acqua),
                                            ("Lievito", r.lievito),
                                            ("Sale, olio, malto", altro)]))
    return [(t, p, [(n, v) for n, v in s if v > 0.005]) for t, p, s in righe]


class BarraIngredienti(tk.Canvas):
    """Canvas con una barra colorata per l'impasto (e per biga e rinfresco) e la legenda."""

    def __init__(self, parent: tk.Widget) -> None:
        """Crea il canvas; si ridisegna quando cambia la larghezza."""
        super().__init__(parent, height=70, background=SFONDO, highlightthickness=0)
        self.f = tkfont.nametofont("TkDefaultFont")
        self.fb = self.f.copy()
        self.fb.configure(weight="bold")
        self._ing: Ingredienti | None = None
        self._larg = 0
        self.bind("<Configure>", self._su_configure)

    def mostra(self, ing: Ingredienti | None) -> None:
        """Mostra gli ingredienti `ing` (None svuota la barra)."""
        self._ing = ing
        self._disegna()

    def _su_configure(self, e: tk.Event) -> None:
        """Ridisegna quando cambia la larghezza."""
        if e.width != self._larg:
            self._larg = e.width
            self._disegna()

    def _disegna(self) -> None:
        """Disegna titolo e barra di ogni riga, poi la legenda dell'impasto."""
        self.delete("all")
        if self._ing is None or self._larg < 100:
            return
        W = self._larg - 2 * MARGINE
        y = MARGINE
        righe = righe_barre(self._ing)
        for titolo, peso, segmenti in righe:
            self.create_text(MARGINE, y, anchor="nw", font=self.fb, fill="#222222",
                             text=f"{titolo}: {peso:.0f} g")
            y += self.fb.metrics("linespace") + 2
            self._barra(MARGINE, y, W, peso, segmenti)
            y += ALTEZZA_BARRA + 10
        self._legenda(righe[0][2], righe[0][1], y)

    def _barra(self, x: float, y: float, W: float, peso: float, segmenti: Segmenti) -> None:
        """Disegna una barra larga W con un segmento per ingrediente (minimo 3 px)."""
        larghezze = [max(LARGHEZZA_MIN_SEGMENTO, W * v / peso) for _, v in segmenti]
        scala = W / sum(larghezze)
        for (nome, v), w in zip(segmenti, larghezze):
            w *= scala
            fill, testo = COLORI[nome]
            self.create_rectangle(x, y, x + w, y + ALTEZZA_BARRA, fill=fill, outline="#ffffff")
            etichetta = f"{v:.0f} g"
            if w >= self.f.measure(etichetta) + 8:
                self.create_text(x + w / 2, y + ALTEZZA_BARRA / 2, text=etichetta,
                                 fill=testo, font=self.f)
            x += w

    def _legenda(self, segmenti: Segmenti, peso: float, y: float) -> None:
        """Legenda con nome, grammi e percentuale di ogni ingrediente, a capo se serve."""
        x, riga_h = MARGINE, self.f.metrics("linespace") + 4
        for nome, v in segmenti:
            testo = f"{nome} {v:.1f} g ({100 * v / peso:.1f}%)"
            w = 14 + self.f.measure(testo) + 16
            if x + w > self._larg - MARGINE and x > MARGINE:
                x, y = MARGINE, y + riga_h
            self.create_rectangle(x, y + 2, x + 10, y + 12, fill=COLORI[nome][0], outline="")
            self.create_text(x + 14, y, anchor="nw", text=testo, font=self.f, fill="#222222")
            x += w
        self.configure(height=int(y + riga_h + MARGINE))

"""Icona della finestra: una pizza disegnata in codice (nessun file immagine)."""

import math
import tkinter as tk

Colore = tuple[int, int, int]

BORDO: Colore = (0xB9, 0x74, 0x2F)
CROSTA: Colore = (0xD9, 0x96, 0x4A)
SALSA: Colore = (0xC8, 0x38, 0x2B)
FORMAGGIO: Colore = (0xF4, 0xCF, 0x5D)
SALAME: Colore = (0xA5, 0x2A, 0x22)
BASILICO: Colore = (0x3F, 0x8F, 0x3A)

# (x, y, raggio) nel cerchio unitario della pizza
SALAMI = [(-0.30, -0.28, 0.17), (0.32, -0.18, 0.17), (0.0, 0.30, 0.17),
          (-0.42, 0.30, 0.13), (0.45, 0.35, 0.13)]
FOGLIE = [(0.12, -0.52, 0.08), (-0.12, 0.05, 0.06), (0.15, 0.08, 0.06)]


def _colore(x: float, y: float) -> Colore | None:
    """Colore della pizza nel punto (x, y) del cerchio unitario; None fuori dalla pizza."""
    r = math.hypot(x, y)
    if r > 1.0:
        return None
    if any(math.hypot(x - cx, y - cy) <= cr for cx, cy, cr in SALAMI):
        return SALAME
    if any(math.hypot(x - cx, y - cy) <= cr for cx, cy, cr in FOGLIE):
        return BASILICO
    if r > 0.93:
        return BORDO
    if r > 0.82:
        return CROSTA
    if r > 0.76:
        return SALSA
    return FORMAGGIO


def disegna_pizza(lato: int, campioni: int = 3) -> tk.PhotoImage:
    """Immagine quadrata `lato` x `lato`, sfondo trasparente, bordi levigati (campioni^2 per pixel)."""
    img = tk.PhotoImage(width=lato, height=lato)  # i pixel non scritti restano trasparenti
    for py in range(lato):
        for px in range(lato):
            somma, n = [0, 0, 0], 0
            for sy in range(campioni):
                for sx in range(campioni):
                    c = _colore(2 * (px + (sx + 0.5) / campioni) / lato - 1,
                                2 * (py + (sy + 0.5) / campioni) / lato - 1)
                    if c:
                        n += 1
                        somma = [s + v for s, v in zip(somma, c)]
            if 2 * n >= campioni * campioni:
                img.put("#%02x%02x%02x" % tuple(s // n for s in somma), (px, py))
    return img


def imposta_icona(root: tk.Tk) -> None:
    """Sostituisce l'icona predefinita di tkinter (la piuma) con la pizza."""
    icone = [disegna_pizza(lato) for lato in (16, 32, 64)]
    root.iconphoto(True, *icone)
    root._icone = icone  # type: ignore[attr-defined]  # tiene i riferimenti: altrimenti vengono rimosse

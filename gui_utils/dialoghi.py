"""Finestre di dialogo aperte dai menu."""

import tkinter as tk
from tkinter import ttk

from gui_utils.campi import Campi


def finestra_limiti(parent: tk.Widget, campi: Campi, ora_min: float, ora_max: float) -> None:
    """Limiti dell'ora dell'impasto (fuori finestra il calcolo segnala un errore).
    I campi sono legati alle variabili di `campi`: le modifiche valgono dal calcolo successivo."""
    w = tk.Toplevel(parent)
    w.title("Limiti orari")
    w.transient(parent.winfo_toplevel())
    w.resizable(False, False)
    f = ttk.Frame(w, padding=12)
    f.pack()
    ttk.Label(f, text="L'ora dell'impasto deve restare in questa finestra.").grid(
        row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
    r = campi.ora(f, 1, "ora_min", "Ora impasto min", ora_min)
    campi.ora(f, r, "ora_max", "Ora impasto max", ora_max)
    ttk.Button(f, text="Chiudi", command=w.destroy).grid(
        row=r + 1, column=0, columnspan=2, sticky="e", pady=(10, 0))

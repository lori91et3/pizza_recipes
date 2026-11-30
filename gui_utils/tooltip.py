"""Suggerimento (tooltip) che compare dopo una breve pausa del mouse su un widget."""

import tkinter as tk


class Tooltip:
    def __init__(self, widget: tk.Widget, testo: str) -> None:
        self.widget, self.testo = widget, testo
        self.finestra: tk.Toplevel | None = None
        self.atteso: str | None = None
        widget.bind("<Enter>", self._programma, add="+")
        widget.bind("<Leave>", self._nascondi, add="+")
        widget.bind("<ButtonPress>", self._nascondi, add="+")

    def _programma(self, _e: tk.Event) -> None:
        self._nascondi()
        self.atteso = self.widget.after(500, self._mostra)

    def _mostra(self) -> None:
        self.atteso = None
        self.finestra = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{self.widget.winfo_rootx() + 16}"
                       f"+{self.widget.winfo_rooty() + self.widget.winfo_height() + 4}")
        tk.Label(tw, text=self.testo, justify="left", wraplength=320, background="#ffffe0",
                 foreground="#000000", relief="solid", borderwidth=1, padx=6, pady=4).pack()

    def _nascondi(self, _e: tk.Event | None = None) -> None:
        if self.atteso is not None:
            self.widget.after_cancel(self.atteso)
            self.atteso = None
        if self.finestra is not None:
            self.finestra.destroy()
            self.finestra = None

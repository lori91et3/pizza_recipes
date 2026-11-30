r"""Salvataggio e ripristino dello stato dei campi in %APPDATA%\pizza_recipes\stato.json."""

import json
import os
import tkinter as tk
from pathlib import Path

# Valori ammessi per i campi a scelta: un valore salvato diverso viene ignorato.
AMMESSI: dict[str, tuple[str, ...]] = {
    "tipo_ricetta": ("diretto", "biga"),
    "tipo_lievito": ("fresco", "secco"),
}


def percorso_stato() -> Path:
    base = os.environ.get("APPDATA")
    return (Path(base) if base else Path.home() / ".config") / "pizza_recipes" / "stato.json"


def salva_stato(variabili: dict[str, tk.Variable]) -> None:
    """Scrive tutti i valori. Un errore di scrittura non blocca l'app."""
    try:
        p = percorso_stato()
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps({k: v.get() for k, v in variabili.items()},
                                  ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(p)
    except (OSError, tk.TclError):
        pass


def carica_stato(variabili: dict[str, tk.Variable]) -> None:
    """Ripristina i valori salvati; file mancante, rovinato o con chiavi ignote: ignorati."""
    try:
        dati = json.loads(percorso_stato().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if not isinstance(dati, dict):
        return
    for chiave, valore in dati.items():
        var = variabili.get(chiave)
        if var is None or (chiave in AMMESSI and valore not in AMMESSI[chiave]):
            continue
        try:
            var.set(valore)
        except (tk.TclError, ValueError):
            continue

r"""
Archivio in %APPDATA%\pizza_recipes.

Ogni prova (un giorno di lavoro) è un file prove\<id>.json con ricetta e parametri
(tutti i campi del modulo), misure di temperatura e una nota. stato.json contiene
solo il puntatore alla prova corrente. Una prova si salva a ogni calcolo e alla
chiusura, quindi "Nuova prova" non perde nulla: la precedente resta nello storico.
"""

import json
import os
import re
import tkinter as tk
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path

# Valori ammessi per i campi a scelta: un valore salvato diverso viene ignorato.
AMMESSI: dict[str, tuple[str, ...]] = {
    "tipo_ricetta": ("diretto", "biga"),
    "tipo_lievito": ("fresco", "secco"),
}
_ID_VALIDO = re.compile(r"^[0-9A-Za-z_-]+$")


def cartella() -> Path:
    """Cartella dati dell'app: %APPDATA%/pizza_recipes (~/.config/pizza_recipes se manca)."""
    base = os.environ.get("APPDATA")
    return (Path(base) if base else Path.home() / ".config") / "pizza_recipes"


def _cartella_prove() -> Path:
    """Cartella con un file JSON per ogni prova."""
    return cartella() / "prove"


def _scrivi_json(percorso: Path, dati: object) -> None:
    """Scrive `dati` in JSON su `percorso` in modo atomico (file temporaneo e rinomina)."""
    percorso.parent.mkdir(parents=True, exist_ok=True)
    tmp = percorso.with_suffix(".tmp")
    tmp.write_text(json.dumps(dati, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(percorso)


@dataclass
class Prova:
    """Un giorno di lavoro: campi del modulo, misure di temperatura e volume, nota."""

    id: str
    creata: str                                    # ISO, data e ora di creazione
    nota: str = ""
    vars: dict = field(default_factory=dict)       # campi del modulo
    misure: dict = field(default_factory=dict)     # vedi utils/misure.py
    versione: str = ""                             # versione del programma che l'ha salvata

    @property
    def data(self) -> date:
        """Data del giorno 1 della prova (la data di creazione)."""
        try:
            return datetime.fromisoformat(self.creata).date()
        except ValueError:
            return date.today()

    def etichetta(self, con_nota: bool = True) -> str:
        """Testo per gli elenchi: data e ora di creazione, più la nota se `con_nota`."""
        try:
            testo = f"{datetime.fromisoformat(self.creata):%d/%m/%Y %H:%M}"
        except ValueError:
            testo = self.id
        return f"{testo}  {self.nota}".rstrip() if con_nota else testo


def nuova_prova(vars_iniziali: dict | None = None) -> Prova:
    """Prova vuota di misure, con i campi copiati da `vars_iniziali` (se dati)."""
    ora = datetime.now()
    base = ora.strftime("%Y%m%d_%H%M%S")
    id_, n = base, 1
    while (_cartella_prove() / f"{id_}.json").exists():
        n += 1
        id_ = f"{base}_{n}"
    return Prova(id=id_, creata=ora.isoformat(timespec="seconds"), vars=dict(vars_iniziali or {}))


def salva_prova(p: Prova) -> None:
    """Un errore di scrittura non blocca l'app."""
    try:
        _scrivi_json(_cartella_prove() / f"{p.id}.json", asdict(p))
        _scrivi_json(cartella() / "stato.json", {"corrente": p.id})
    except OSError:
        pass


def carica_prova(id_: str) -> Prova | None:
    """Legge la prova `id_`; None se manca, è rovinata o l'id non è valido."""
    if not _ID_VALIDO.match(id_):
        return None
    try:
        d = json.loads((_cartella_prove() / f"{id_}.json").read_text(encoding="utf-8"))
        return Prova(id=str(d["id"]), creata=str(d["creata"]), nota=str(d.get("nota", "")),
                     vars=dict(d.get("vars", {})), misure=dict(d.get("misure", {})),
                     versione=str(d.get("versione", "")))
    except (OSError, ValueError, KeyError, TypeError):
        return None


def elenca_prove() -> list[Prova]:
    """Tutte le prove, dalla più recente."""
    try:
        file = list(_cartella_prove().glob("*.json"))
    except OSError:
        return []
    prove = [p for f in file if (p := carica_prova(f.stem)) is not None]
    return sorted(prove, key=lambda p: p.creata, reverse=True)


def elimina_prova(id_: str) -> None:
    """Elimina il file della prova `id_` (gli errori sono ignorati)."""
    if _ID_VALIDO.match(id_):
        try:
            (_cartella_prove() / f"{id_}.json").unlink()
        except OSError:
            pass


def avvia() -> Prova:
    """Prova corrente salvata; altrimenti una nuova (riusando i campi del vecchio stato.json)."""
    try:
        dati = json.loads((cartella() / "stato.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return nuova_prova()
    if not isinstance(dati, dict):
        return nuova_prova()
    if "corrente" in dati:
        p = carica_prova(str(dati["corrente"]))
        return p if p is not None else nuova_prova()
    return nuova_prova(dati)    # formato precedente: stato.json conteneva i campi


# ------------------------------------------------------------- campi del modulo
def valori(variabili: dict[str, tk.Variable]) -> dict:
    """Valori correnti dei campi del modulo, come dizionario."""
    try:
        return {k: v.get() for k, v in variabili.items()}
    except tk.TclError:
        return {}


def applica(dati: dict, variabili: dict[str, tk.Variable]) -> None:
    """Imposta i campi dai valori salvati; chiavi ignote o valori non ammessi sono ignorati."""
    for chiave, valore in dati.items():
        var = variabili.get(chiave)
        if var is None or (chiave in AMMESSI and valore not in AMMESSI[chiave]):
            continue
        try:
            var.set(valore)
        except (tk.TclError, ValueError):
            continue

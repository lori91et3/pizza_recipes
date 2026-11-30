"""
Calcoli temporali per la pianificazione della fermentazione.

Gestisce conversioni tra giorni/ore, formatazione del calendario,
e calcoli delle varie fasi di fermentazione.
"""

import math
from typing import TypedDict


class FasiTempo(TypedDict):
    """Momenti chiave del processo (ore dalla mezzanotte di G1) e ore di frigo."""

    impasto: float
    frigo_start: float
    appretto: float
    stesura: float
    ore_frigo: float


def fmt(t: float, upper: bool = False) -> str:
    """
    Formatta ore-dalla-mezzanotte-G1 come 'Gx HH:MM' (arrotonda a 5 min).

    Args:
        t: ore dalla mezzanotte di G1
        upper: se True, usa formato maiuscolo (per output)

    Returns:
        Stringa formattata "Gx HH:MM"
    """
    t_min = math.ceil(t * 60 / 5) * 5
    giorno_idx = int(t_min // (24 * 60))
    nome = f"G{giorno_idx + 1}"
    h = int((t_min % (24 * 60)) // 60)
    m = int(t_min % 60)
    if upper:
        return f"{nome} {h:02d}:{m:02d}"
    return f"{nome:<4} {h:02d}:{m:02d}"


def calcola_fasi_tempo(impasto_ora: float, stesura_ora: float, giorni_totali: int,
                       ore_punt: float, ore_appr: float) -> FasiTempo:
    """
    Calcola i momenti chiave del processo di fermentazione.

    Args:
        impasto_ora: ora del Giorno 1 in cui fare l'impasto (0-24)
        stesura_ora: ora della stesura relativa al giorno (0-24)
        giorni_totali: quanti giorni calendario copre il processo
        ore_punt: durata puntata in ore reali (a temperatura ambiente)
        ore_appr: durata appretto in ore reali (a temperatura ambiente)

    Returns:
        dict con chiavi: impasto, frigo_start, appretto, stesura, ore_frigo
    """
    t_impasto = float(impasto_ora)
    t_stesura = (giorni_totali - 1) * 24.0 + stesura_ora
    t_frigo_start = t_impasto + ore_punt
    t_appretto = t_stesura - ore_appr
    ore_frigo = t_appretto - t_frigo_start

    return {
        'impasto': t_impasto,
        'frigo_start': t_frigo_start,
        'appretto': t_appretto,
        'stesura': t_stesura,
        'ore_frigo': ore_frigo
    }


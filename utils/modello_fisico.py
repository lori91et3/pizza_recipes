"""
Modello fisico della fermentazione della pizza basato su Q10.

Parametri fisici e funzioni per calcolare lievitazione e maturazione
in base alla temperatura, usando il coefficiente Q10 dalla letteratura.
"""

# =============================================================================
# PARAMETRI FISICI DEL MODELLO Q10
# =============================================================================
# Ogni fase (T °C, durata h) equivale a: ore * Q10^((T - REF_TEMP)/10) "ore-equivalenti".
# Lievitazione e maturazione hanno Q10 diversi: il frigo rallenta molto più la
# lievitazione che la maturazione, ed è per questo che matura senza esplodere.
# Q10_LIEV e Q10_MATUR sono valori misurati su lievito ed enzimi in laboratorio:
# non dipendono dalla tua cucina o farina, non richiedono calibrazione personale.

REF_TEMP: float  = 20.0  # °C  temperatura di riferimento per le ore-equivalenti
Q10_LIEV: float  =  2.2  #     accelerazione LIEVITAZIONE ogni +10 °C  (letteratura: 2.0-2.5)
Q10_MATUR: float =  1.5  #     accelerazione MATURAZIONE ogni +10 °C   (letteratura: 1.3-1.7)

# --- Obiettivi biologici (ore-equivalenti a REF_TEMP) ---
# NON richiedono calibrazione personale: vengono dalle buone pratiche standard.
# Sono "lavoro biologico" target, non ore reali: le ore reali vengono calcolate
# in base alla temperatura ambiente (a 20°C coincidono; a 29°C sono circa la metà).
PUNTATA_TARGET: float  = 2.0  # h-eq  riposo + pieghe dopo l'impasto
APPRETTO_TARGET: float = 4.0  # h-eq  riposo palline a temperatura ambiente prima della stesura

# (W massimo escluso, (min, max) h-eq di maturazione); oltre l'ultima soglia: (72, 96)
SOGLIE_W: list[tuple[float, tuple[int, int]]] = [
    (240, (6, 12)), (280, (12, 24)), (320, (24, 48)), (360, (48, 72)),
]


# =============================================================================
# FUNZIONI Q10
# =============================================================================
def f_liev(temp: float) -> float:
    """Accelerazione della lievitazione a temperatura T rispetto a REF_TEMP."""
    return Q10_LIEV ** ((temp - REF_TEMP) / 10.0)


def f_matur(temp: float) -> float:
    """Accelerazione della maturazione a temperatura T rispetto a REF_TEMP."""
    return Q10_MATUR ** ((temp - REF_TEMP) / 10.0)


def ore_reali(puntata_notapretto: bool, temp: float) -> float:
    """Converte ore-equivalenti a REF_TEMP in ore reali a temperatura T."""
    if puntata_notapretto is True:
        target_heq = PUNTATA_TARGET
    elif puntata_notapretto is False:
        target_heq = APPRETTO_TARGET
    else:
        raise ValueError("puntata_notapretto deve essere True (puntata) o False (appretto)")
    return target_heq / f_liev(temp)


def calcola_maturazione(ore_punt: float, ore_appr: float, ore_frigo: float,
                        temp_amb: float, temp_frigo: float) -> float:
    """
    Calcola la maturazione totale in ore-equivalenti a REF_TEMP.

    Args:
        ore_punt: durata puntata in ore reali
        ore_appr: durata appretto in ore reali
        ore_frigo: durata frigo in ore reali
        temp_amb: temperatura ambiente (°C)
        temp_frigo: temperatura frigo (°C)
    """
    punt_matur = ore_punt * f_matur(temp_amb)
    frigo_matur = max(ore_frigo, 0.0) * f_matur(temp_frigo)
    appr_matur = ore_appr * f_matur(temp_amb)
    return punt_matur + frigo_matur + appr_matur


def ore_maturazione_range(w: float | tuple[float, float]) -> tuple[int, int]:
    """
    Range di ore-equivalenti di maturazione in base alla forza della farina W.

    Basato su standard internazionali di panificazione.
    W debole <240, media 240-320, forte >320
    Con un range di W (min, max) calcola il target a entrambi gli estremi e
    restituisce l'intervallo che copre tutti i W possibili (i target crescono
    con W, quindi per W intermedi il target sta sempre dentro).
    """
    estremi = w if isinstance(w, tuple) else (w, w)
    ranges = [next((r for soglia, r in SOGLIE_W if x < soglia), (72, 96)) for x in estremi]
    return min(r[0] for r in ranges), max(r[1] for r in ranges)

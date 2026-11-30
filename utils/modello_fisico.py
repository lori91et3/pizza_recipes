"""
Modello fisico della fermentazione della pizza basato su Q10.

Parametri fisici e funzioni per calcolare lievitazione e maturazione
in base alla temperatura, usando il coefficiente Q10 dalla letteratura.
"""

import math
from typing import TypedDict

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

# --- Lievito ---
# Y_RIF: dose di lievito FRESCO sulla farina per cui valgono PUNTATA_TARGET e APPRETTO_TARGET.
# E' una CONVENZIONE, non una misura né un valore di letteratura: fissa a quale dose
# corrispondono 2 e 4 h-eq. Il valore è arbitrario (coincide con la dose della ricetta
# di partenza solo per continuità): cambiarlo sposta tutte le durate di puntata e appretto.
# Con più lievito le ore si accorciano in proporzione alla dose.
Y_RIF: float = 0.0021
# Grammi di lievito fresco equivalenti a 1 g del tipo indicato (secco: indicativo, 2.5-3)
FATTORE_FRESCO_EQ: dict[str, float] = {"fresco": 1.0, "secco": 3.0}

DT_H: float    = 1 / 60  # h  passo di integrazione (1 minuto)
MAX_ORE: float = 500.0   # h  limite di sicurezza della simulazione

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


class Processo(TypedDict):
    """Risultato di `simula_processo`: durate, lievitazione, maturazione e andamento."""

    ore_punt: float     # h reali di puntata
    ore_frigo: float    # h reali di frigo (negativo = non realizzabile)
    ore_appr: float     # h reali di appretto
    liev_punt: float    # h-eq di lievitazione in puntata
    liev_frigo: float   # h-eq di lievitazione in frigo
    liev_appr: float    # h-eq di lievitazione in appretto
    matur: float        # h-eq di maturazione totale (puntata + frigo + appretto)
    # Andamento: (h dall'impasto, T impasto °C, lievitazione cumulata h-eq, maturazione cumulata h-eq)
    # a passi di DT_H. Vuoto se il processo non è realizzabile (frigo negativo).
    serie: list[tuple[float, float, float, float]]


def _integra(t_iniz: float, t_env: float, tau: float, lievito_rel: float,
             durata: float | None = None, target_liev: float | None = None,
             traccia: list[tuple[float, float, float, float]] | None = None,
             ) -> tuple[float, float, float, float]:
    """
    Fa evolvere un impasto a passi di DT_H in un ambiente a temperatura t_env.

    La temperatura dell'impasto tende a t_env con costante di tempo tau
    (tau = 0: cambio istantaneo). Si ferma dopo `durata` ore oppure quando la
    lievitazione raggiunge `target_liev`. Se data, `traccia` riceve a ogni passo
    (ore, temperatura, lievitazione, maturazione) della fase.

    Returns:
        (ore effettive, temperatura finale dell'impasto, lievitazione, maturazione)
    """
    t, ore, liev, matur = t_iniz, 0.0, 0.0, 0.0
    while ore < MAX_ORE:
        dt = DT_H if durata is None else min(DT_H, durata - ore)
        if dt <= 0:
            break
        t_new = t_env + (t - t_env) * (math.exp(-dt / tau) if tau > 0 else 0.0)
        t_med = t_new if tau <= 0 else (t + t_new) / 2
        dl = lievito_rel * f_liev(t_med) * dt
        dm = f_matur(t_med) * dt
        if target_liev is not None and liev + dl >= target_liev:
            frac = (target_liev - liev) / dl
            dt, dl, dm = dt * frac, dl * frac, dm * frac
            t_new = t_env + (t - t_env) * (math.exp(-dt / tau) if tau > 0 else 0.0)
            ore, liev, matur, t = ore + dt, liev + dl, matur + dm, t_new
            if traccia is not None:
                traccia.append((ore, t, liev, matur))
            break
        ore, liev, matur, t = ore + dt, liev + dl, matur + dm, t_new
        if traccia is not None:
            traccia.append((ore, t, liev, matur))
    else:
        raise ValueError("lievitazione obiettivo non raggiunta")
    return ore, t, liev, matur


def _serie(fasi: list[tuple[float | None, float, float, float]], t_iniziale: float,
          lievito_rel: float) -> list[tuple[float, float, float, float]]:
    """
    Andamento nel tempo concatenando le fasi (T di partenza, T ambiente, tau, durata).
    T di partenza None = la temperatura raggiunta alla fine della fase precedente.
    """
    serie = [(0.0, t_iniziale, 0.0, 0.0)]
    t_cur, ore0, liev0, matur0 = t_iniziale, 0.0, 0.0, 0.0
    for t_start, t_env, tau, durata in fasi:
        if durata <= 0:
            continue
        traccia: list[tuple[float, float, float, float]] = []
        _integra(t_cur if t_start is None else t_start, t_env, tau, lievito_rel,
                 durata=durata, traccia=traccia)
        serie += [(ore0 + o, t, liev0 + lv, matur0 + m) for o, t, lv, m in traccia]
        ore0 += durata
        t_cur, liev0, matur0 = traccia[-1][1], liev0 + traccia[-1][2], matur0 + traccia[-1][3]
    return serie


def simula_processo(durata_totale: float, temp_amb: float, temp_frigo: float,
                    temp_iniziale: float, lievito_rel: float, tau_blocco: float,
                    tau_palline: float, staglio_prima_frigo: bool,
                    temp_ingresso_frigo: float | None = None) -> Processo:
    """
    Simula puntata, frigo e appretto tra l'impasto e la stesura.

    La puntata dura finché la lievitazione raggiunge PUNTATA_TARGET, l'appretto
    finché raggiunge APPRETTO_TARGET (con l'impasto che parte freddo di frigo e
    si scalda), il frigo riempie il resto di `durata_totale`.

    Args:
        durata_totale: ore tra impasto e stesura
        temp_amb: temperatura ambiente (°C)
        temp_frigo: temperatura del frigo (°C)
        temp_iniziale: temperatura dell'impasto a fine impastatura (°C)
        lievito_rel: lievito (fresco equivalente) diviso Y_RIF
        tau_blocco: costante di tempo dell'impasto in blocco unico (h; 0 = istantaneo)
        tau_palline: costante di tempo delle palline (h; 0 = istantaneo)
        staglio_prima_frigo: True = palline già formate in frigo
        temp_ingresso_frigo: temperatura misurata all'ingresso in frigo (°C); se
            data sostituisce quella prevista dalla simulazione della puntata
    """
    if temp_amb >= 35.0:   # troppo caldo: in frigo subito
        ore_punt, t_in, liev_punt, matur_punt = 0.0, temp_iniziale, 0.0, 0.0
    else:
        ore_punt, t_in, liev_punt, matur_punt = _integra(
            temp_iniziale, temp_amb, tau_blocco, lievito_rel, target_liev=PUNTATA_TARGET)
    if temp_ingresso_frigo is not None:
        t_in = temp_ingresso_frigo
    tau_frigo = tau_palline if staglio_prima_frigo else tau_blocco

    def frigo_e_appretto(ore_appr: float) -> tuple[float, float, float]:
        """(liev frigo, liev appretto, matur frigo + appretto) se l'appretto dura ore_appr."""
        _, t_out, liev_f, matur_f = _integra(t_in, temp_frigo, tau_frigo, lievito_rel,
                                             durata=durata_totale - ore_punt - ore_appr)
        _, _, liev_a, matur_a = _integra(t_out, temp_amb, tau_palline, lievito_rel,
                                         durata=ore_appr)
        return liev_f, liev_a, matur_f + matur_a

    d_max = max(durata_totale - ore_punt, 0.0)
    if frigo_e_appretto(d_max)[1] < APPRETTO_TARGET:
        # Non realizzabile: stima delle ore di appretto mancanti a temperatura ambiente
        mancano = (APPRETTO_TARGET - frigo_e_appretto(d_max)[1]) / (lievito_rel * f_liev(temp_amb))
        ore_appr = d_max + mancano
    else:
        lo, hi = 0.0, d_max
        for _ in range(40):
            mid = (lo + hi) / 2
            if frigo_e_appretto(mid)[1] < APPRETTO_TARGET:
                lo = mid
            else:
                hi = mid
        ore_appr = hi
    liev_frigo, liev_appr, matur_fa = frigo_e_appretto(min(ore_appr, d_max))
    serie = []
    if durata_totale - ore_punt - ore_appr >= 0:
        serie = _serie([(temp_iniziale, temp_amb, tau_blocco, ore_punt),
                        (t_in, temp_frigo, tau_frigo, durata_totale - ore_punt - ore_appr),
                        (None, temp_amb, tau_palline, ore_appr)], temp_iniziale, lievito_rel)
    return {
        'ore_punt': ore_punt,
        'ore_frigo': durata_totale - ore_punt - ore_appr,
        'ore_appr': ore_appr,
        'liev_punt': liev_punt,
        'liev_frigo': liev_frigo,
        'liev_appr': liev_appr,
        'matur': matur_punt + matur_fa,
        'serie': serie,
    }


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

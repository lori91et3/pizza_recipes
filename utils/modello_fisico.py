"""
Modello fisico della fermentazione della pizza basato su Q10.

Parametri e funzioni per calcolare lievitazione e maturazione in base alla
temperatura dell'impasto, con il coefficiente Q10 (accelerazione ogni +10 °C).
"""

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import TypedDict

# =============================================================================
# PARAMETRI DEL MODELLO Q10
# =============================================================================
# Ogni fase (T °C, durata h) equivale a: ore * Q10^((T - REF_TEMP)/10) "ore-equivalenti".
# Lievitazione e maturazione hanno Q10 diversi: il frigo rallenta più la lievitazione
# che la maturazione, ed è per questo che matura senza esplodere.
# ATTENZIONE: i valori di Q10 sono stime con un intervallo di incertezza, NON dati
# misurati nella tua cucina né verificati qui: il log mostra il risultato agli estremi
# dell'intervallo (vedi utils/pianificazione.py, `sensibilita`). Q10 tipici di reazioni
# enzimatiche sono spesso attorno a 2; la maturazione è la somma di più processi.

REF_TEMP: float  = 20.0  # °C  temperatura di riferimento per le ore-equivalenti
Q10_LIEV: float  =  2.2  #     accelerazione LIEVITAZIONE ogni +10 °C  (stima; intervallo usato 2.0-2.5)
Q10_MATUR: float =  1.5  #     accelerazione MATURAZIONE ogni +10 °C   (stima; intervallo usato 1.3-2.2)

# --- Obiettivi (ore-equivalenti a REF_TEMP) ---
# Sono CONVENZIONI, non misure: dicono quanto "lavoro di lievitazione" deve compiere
# l'impasto in puntata e in appretto. Le ore reali si ricavano dalla temperatura
# (a 20 °C coincidono con le h-eq alla dose di riferimento; a 29 °C sono circa la metà).
PUNTATA_TARGET: float  = 2.0  # h-eq  riposo + pieghe dopo l'impasto
APPRETTO_TARGET: float = 4.0  # h-eq  riposo palline a temperatura ambiente prima della stesura

# --- Lievito ---
# Y_RIF: dose di lievito FRESCO sulla farina a cui 1 h-eq equivale a 1 ora reale a 20 °C.
# E' una CONVENZIONE, non una misura né un valore di letteratura (coincide con la dose
# della ricetta di partenza solo per continuità). Le durate di puntata e appretto
# dipendono solo dai prodotti (obiettivo × Y_RIF) / dose: cambiare Y_RIF equivale a
# cambiare gli obiettivi. Con più lievito le ore si accorciano in proporzione alla dose.
Y_RIF: float = 0.0021
# Grammi di lievito fresco equivalenti a 1 g del tipo indicato (secco: indicativo, 2.5-3)
FATTORE_FRESCO_EQ: dict[str, float] = {"fresco": 1.0, "secco": 3.0}

DT_H: float    = 1 / 60  # h  passo di integrazione (1 minuto)
MAX_ORE: float = 500.0   # h  limite di sicurezza della simulazione

# (W massimo escluso, (min, max) h-eq di maturazione); oltre l'ultima soglia: (72, 96)
SOGLIE_W: list[tuple[float, tuple[int, int]]] = [
    (240, (6, 12)), (280, (12, 24)), (320, (24, 48)), (360, (48, 72)),
]

# Temperatura dell'aria nel tempo: ora assoluta (h dalla mezzanotte di G1) -> °C
Profilo = Callable[[float], float]


@dataclass(frozen=True)
class Costanti:
    """Costanti del modello usate in un calcolo (i valori predefiniti sono quelli sopra)."""

    q10_liev: float = Q10_LIEV
    q10_matur: float = Q10_MATUR
    puntata_target: float = PUNTATA_TARGET
    appretto_target: float = APPRETTO_TARGET
    y_rif: float = Y_RIF


COSTANTI = Costanti()


@dataclass(frozen=True)
class ProfiliAmbiente:
    """Temperatura dell'aria misurata nel tempo, per fase; None = temperatura costante."""

    puntata: Profilo | None = None
    frigo: Profilo | None = None
    appretto: Profilo | None = None


# =============================================================================
# FUNZIONI Q10
# =============================================================================
def f_liev(temp: float, q10: float = Q10_LIEV) -> float:
    """Accelerazione della lievitazione a temperatura T rispetto a REF_TEMP."""
    return q10 ** ((temp - REF_TEMP) / 10.0)


def f_matur(temp: float, q10: float = Q10_MATUR) -> float:
    """Accelerazione della maturazione a temperatura T rispetto a REF_TEMP."""
    return q10 ** ((temp - REF_TEMP) / 10.0)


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
             k: Costanti = COSTANTI, profilo: Profilo | None = None,
             t_abs: float = 0.0) -> tuple[float, float, float, float]:
    """
    Fa evolvere un impasto a passi di DT_H in un ambiente a temperatura t_env.

    La temperatura dell'impasto tende a quella dell'aria con costante di tempo tau
    (tau = 0: cambio istantaneo). L'aria è `t_env`, oppure `profilo(ora assoluta)` se dato
    (`t_abs` = ora assoluta d'inizio della fase). Si ferma dopo `durata` ore oppure quando
    la lievitazione raggiunge `target_liev`. Se data, `traccia` riceve a ogni passo
    (ore, temperatura, lievitazione, maturazione) della fase.

    Returns:
        (ore effettive, temperatura finale dell'impasto, lievitazione, maturazione)
    """
    t, ore, liev, matur = t_iniz, 0.0, 0.0, 0.0
    while ore < MAX_ORE:
        dt = DT_H if durata is None else min(DT_H, durata - ore)
        if dt <= 0:
            break
        aria = t_env if profilo is None else profilo(t_abs + ore + dt / 2)
        t_new = aria + (t - aria) * (math.exp(-dt / tau) if tau > 0 else 0.0)
        t_med = t_new if tau <= 0 else (t + t_new) / 2
        dl = lievito_rel * f_liev(t_med, k.q10_liev) * dt
        dm = f_matur(t_med, k.q10_matur) * dt
        if target_liev is not None and liev + dl >= target_liev:
            frac = (target_liev - liev) / dl
            dt, dl, dm = dt * frac, dl * frac, dm * frac
            t_new = aria + (t - aria) * (math.exp(-dt / tau) if tau > 0 else 0.0)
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


def _serie(fasi: list[tuple[float | None, float, float, float, Profilo | None, float]],
           t_iniziale: float, lievito_rel: float,
           k: Costanti) -> list[tuple[float, float, float, float]]:
    """
    Andamento nel tempo concatenando le fasi
    (T di partenza, T aria, tau, durata, profilo dell'aria, ora assoluta d'inizio).
    T di partenza None = la temperatura raggiunta alla fine della fase precedente.
    """
    serie = [(0.0, t_iniziale, 0.0, 0.0)]
    t_cur, ore0, liev0, matur0 = t_iniziale, 0.0, 0.0, 0.0
    for t_start, t_env, tau, durata, profilo, t_abs in fasi:
        if durata <= 0:
            continue
        traccia: list[tuple[float, float, float, float]] = []
        _integra(t_cur if t_start is None else t_start, t_env, tau, lievito_rel,
                 durata=durata, traccia=traccia, k=k, profilo=profilo, t_abs=t_abs)
        serie += [(ore0 + o, t, liev0 + lv, matur0 + m) for o, t, lv, m in traccia]
        ore0 += durata
        t_cur, liev0, matur0 = traccia[-1][1], liev0 + traccia[-1][2], matur0 + traccia[-1][3]
    return serie


def simula_processo(durata_totale: float, temp_amb: float, temp_frigo: float,
                    temp_iniziale: float, lievito_rel: float, tau_blocco: float,
                    tau_palline: float, staglio_prima_frigo: bool,
                    temp_ingresso_frigo: float | None = None,
                    k: Costanti = COSTANTI, profili: ProfiliAmbiente | None = None,
                    t_impasto: float = 0.0) -> Processo:
    """
    Simula puntata, frigo e appretto tra l'impasto e la stesura.

    La puntata dura finché la lievitazione raggiunge `k.puntata_target`, l'appretto
    finché raggiunge `k.appretto_target` (con l'impasto che parte freddo di frigo e
    si scalda), il frigo riempie il resto di `durata_totale`.

    Args:
        durata_totale: ore tra impasto e stesura
        temp_amb: temperatura ambiente (°C), usata dove non c'è un profilo misurato
        temp_frigo: temperatura del frigo (°C), usata dove non c'è un profilo misurato
        temp_iniziale: temperatura dell'impasto a fine impastatura (°C)
        lievito_rel: lievito (fresco equivalente) diviso `k.y_rif`
        tau_blocco: costante di tempo dell'impasto in blocco unico (h; 0 = istantaneo)
        tau_palline: costante di tempo delle palline (h; 0 = istantaneo)
        staglio_prima_frigo: True = palline già formate in frigo
        temp_ingresso_frigo: temperatura misurata all'ingresso in frigo (°C); se
            data sostituisce quella prevista dalla simulazione della puntata
        k: costanti del modello (Q10, obiettivi, lievito di riferimento)
        profili: temperatura dell'aria misurata nel tempo, per fase (None = costante)
        t_impasto: ora assoluta dell'impasto (h dalla mezzanotte di G1), per i profili
    """
    pf = profili or ProfiliAmbiente()
    amb0 = pf.puntata(t_impasto) if pf.puntata else temp_amb
    if amb0 >= 35.0:   # troppo caldo: in frigo subito
        ore_punt, t_in, liev_punt, matur_punt = 0.0, temp_iniziale, 0.0, 0.0
    else:
        ore_punt, t_in, liev_punt, matur_punt = _integra(
            temp_iniziale, temp_amb, tau_blocco, lievito_rel, target_liev=k.puntata_target,
            k=k, profilo=pf.puntata, t_abs=t_impasto)
    if temp_ingresso_frigo is not None:
        t_in = temp_ingresso_frigo
    tau_frigo = tau_palline if staglio_prima_frigo else tau_blocco

    def frigo_e_appretto(ore_appr: float) -> tuple[float, float, float]:
        """(liev frigo, liev appretto, matur frigo + appretto) se l'appretto dura ore_appr."""
        ore_frigo = durata_totale - ore_punt - ore_appr
        _, t_out, liev_f, matur_f = _integra(
            t_in, temp_frigo, tau_frigo, lievito_rel, durata=ore_frigo, k=k,
            profilo=pf.frigo, t_abs=t_impasto + ore_punt)
        _, _, liev_a, matur_a = _integra(
            t_out, temp_amb, tau_palline, lievito_rel, durata=ore_appr, k=k,
            profilo=pf.appretto, t_abs=t_impasto + ore_punt + ore_frigo)
        return liev_f, liev_a, matur_f + matur_a

    d_max = max(durata_totale - ore_punt, 0.0)
    if frigo_e_appretto(d_max)[1] < k.appretto_target:
        # Non realizzabile: stima delle ore di appretto mancanti a temperatura ambiente
        mancano = ((k.appretto_target - frigo_e_appretto(d_max)[1])
                   / (lievito_rel * f_liev(temp_amb, k.q10_liev)))
        ore_appr = d_max + mancano
    else:
        lo, hi = 0.0, d_max
        for _ in range(40):
            mid = (lo + hi) / 2
            if frigo_e_appretto(mid)[1] < k.appretto_target:
                lo = mid
            else:
                hi = mid
        ore_appr = hi
    liev_frigo, liev_appr, matur_fa = frigo_e_appretto(min(ore_appr, d_max))
    serie = []
    ore_frigo = durata_totale - ore_punt - ore_appr
    if ore_frigo >= 0:
        serie = _serie([(temp_iniziale, temp_amb, tau_blocco, ore_punt, pf.puntata, t_impasto),
                        (t_in, temp_frigo, tau_frigo, ore_frigo, pf.frigo,
                         t_impasto + ore_punt),
                        (None, temp_amb, tau_palline, ore_appr, pf.appretto,
                         t_impasto + ore_punt + ore_frigo)],
                       temp_iniziale, lievito_rel, k)
    return {
        'ore_punt': ore_punt,
        'ore_frigo': ore_frigo,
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

    Regola pratica (non validata su dati) ripresa dalle buone pratiche di panificazione.
    W debole <240, media 240-320, forte >320
    Con un range di W (min, max) calcola il target a entrambi gli estremi e
    restituisce l'intervallo che copre tutti i W possibili (i target crescono
    con W, quindi per W intermedi il target sta sempre dentro).
    """
    estremi = w if isinstance(w, tuple) else (w, w)
    ranges = [next((r for soglia, r in SOGLIE_W if x < soglia), (72, 96)) for x in estremi]
    return min(r[0] for r in ranges), max(r[1] for r in ranges)

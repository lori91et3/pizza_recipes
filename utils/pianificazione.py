"""
Parte 2: dagli ingredienti e dai fattori ambientali alle tempistiche.

Riceve gli `Ingredienti` della parte 1 e i `Parametri` del processo, simula
puntata, frigo e appretto (modello_fisico) e costruisce il calendario
(calcoli_tempo). Non stampa e non termina il programma: restituisce un `Piano`
e un report testuale, usati sia da `pizza.py` sia dalla GUI.
"""

from dataclasses import dataclass, field

from utils.ingredienti import Ingredienti
from utils.modello_fisico import (
    FATTORE_FRESCO_EQ, Y_RIF, Processo, ore_maturazione_range, simula_processo,
)
from utils.calcoli_tempo import FasiTempo, calcola_fasi_tempo, fmt


@dataclass(frozen=True)
class Parametri:
    """Ambiente, orari, misure e limiti del processo (valori predefiniti per la GUI)."""

    temp_amb: float = 19.5      # °C  temperatura ambiente
    temp_frigo: float = 4.0     # °C  temperatura del frigo
    # W della farina: valore singolo oppure range (min, max) del produttore
    flour_w: float | tuple[float, float] = (270, 290)
    impasto_ora: float = 16.20  # h   ora del G1 in cui si fa l'impasto
    stesura_ora: float = 18.5   # h   ora dell'ultimo giorno in cui si stende
    giorni_totali: int = 2      #     giorni calendario da impasto a cottura
    staglio_prima_frigo: bool = False  # True = palline formate prima del frigo
    # Misure (None / 0 = non misurato: la temperatura dell'impasto cambia di colpo)
    t_impasto_iniziale: float | None = None   # °C  a fine impastatura (None = temp_amb)
    t_impasto_pre_frigo: float | None = None  # °C  subito prima del frigo (None = prevista)
    tau_blocco_h: float = 0.0   # h   costante di tempo del blocco unico
    tau_palline_h: float = 0.0  # h   costante di tempo delle palline
    # Limiti
    ora_min: float = 8          # h   prima di questa ora dell'impasto: errore
    ora_max: float = 22         # h   dopo questa ora: errore


@dataclass
class Piano:
    """Risultato di `pianifica`: simulazione, calendario, maturazione, errori e note."""

    durata_totale: float
    processo: Processo
    tempi: FasiTempo
    matur_tot: float
    liev_tot: float
    mat_min: int
    mat_max: int
    w_ok: list[float]
    errori: list[str] = field(default_factory=list)
    note: list[str] = field(default_factory=list)


def _hm(ore: float) -> str:
    """Ore decimali -> 'H:MM'."""
    minuti = round(ore * 60)
    return f"{minuti // 60}:{minuti % 60:02d}"


def pianifica(ing: Ingredienti, p: Parametri) -> Piano:
    """Simula il processo e calcola calendario, maturazione, errori e note."""
    if ing.biga is not None:
        raise NotImplementedError("la pianificazione per la ricetta con biga non è ancora disponibile")
    durata_totale = (p.giorni_totali - 1) * 24.0 + p.stesura_ora - p.impasto_ora
    lievito_fresco_eq = ing.lievito / ing.farina * FATTORE_FRESCO_EQ[ing.tipo_lievito]
    processo = simula_processo(
        durata_totale, p.temp_amb, p.temp_frigo,
        p.temp_amb if p.t_impasto_iniziale is None else p.t_impasto_iniziale,
        lievito_fresco_eq / Y_RIF, p.tau_blocco_h, p.tau_palline_h,
        p.staglio_prima_frigo, p.t_impasto_pre_frigo)

    tempi = calcola_fasi_tempo(p.impasto_ora, p.stesura_ora, p.giorni_totali,
                               processo['ore_punt'], processo['ore_appr'])
    matur_tot = processo['matur']
    liev_tot = processo['liev_punt'] + processo['liev_frigo'] + processo['liev_appr']

    mat_min, mat_max = ore_maturazione_range(p.flour_w)
    w_min, w_max = p.flour_w if isinstance(p.flour_w, tuple) else (p.flour_w, p.flour_w)
    griglia = sorted({w_min, w_max, *(w for w in range(100, 505, 5) if w_min <= w <= w_max)})
    w_ok = [w for w in griglia
            if ore_maturazione_range(w)[0] <= matur_tot <= ore_maturazione_range(w)[1]]

    ore_frigo = tempi['ore_frigo']
    errori = []
    if not (p.ora_min <= p.impasto_ora <= p.ora_max):
        errori.append(f"Ora dell'impasto {_hm(p.impasto_ora)} fuori dalla finestra "
                      f"{_hm(p.ora_min)}-{_hm(p.ora_max)}.")
    if ore_frigo < 0:
        errori.append(f"Frigo negativo ({ore_frigo:.1f} h): puntata e appretto non stanno tra "
                      "impasto e stesura. Anticipa l'impasto, posticipa la stesura o aggiungi "
                      "un giorno.")

    note = []
    if p.tau_blocco_h == 0 or p.tau_palline_h == 0:
        note.append("costanti di tempo non misurate (0): la temperatura dell'impasto cambia di colpo")
    if ore_frigo < 12:
        note.append(f"frigo solo {ore_frigo:.1f} h: anticipa IMPASTO_ORA per allungarlo")
    if p.temp_amb >= 24:
        note.append(f"fa caldo ({p.temp_amb:.0f}°C): tieni d'occhio la puntata")

    return Piano(durata_totale, processo, tempi, matur_tot, liev_tot,
                 mat_min, mat_max, w_ok, errori, note)


def report_piano(p: Parametri, piano: Piano) -> str:
    """Testo del report (calendario, maturazione, lievitazione, note)."""
    pr, t = piano.processo, piano.tempi
    out = ["=" * 60,
           f"PIANIFICAZIONE  (T amb={p.temp_amb:.0f}°C, frigo={p.temp_frigo:.0f}°C)",
           "=" * 60]

    if piano.errori:
        out.append("\n!!!!!!  ERRORE: orari non realizzabili  !!!!!!")
        out += [f"  - {e}" for e in piano.errori]
        out.append("\n(Correggi i parametri e rilancia.)")
        return "\n".join(out)

    out += [
        "\nFASI A TEMPERATURA AMBIENTE:",
        f"  Puntata + pieghe (G1): {pr['ore_punt']:4.1f} h a {p.temp_amb:.0f}°C"
        + ("  (saltata: >35°C)" if pr['ore_punt'] == 0 else ""),
        f"  Appretto palline (G3): {pr['ore_appr']:4.1f} h a {p.temp_amb:.0f}°C",
        f"  Frigo che ne risulta : {t['ore_frigo']:4.1f} h a {p.temp_frigo:.0f}°C",
        "\nCALENDARIO:",
        f"  Impasto     {fmt(t['impasto'])}  (pieghe ogni 30 min)",
        f"  In frigo    {fmt(t['frigo_start'])}"
        + ("  (dopo staglio e palline)" if p.staglio_prima_frigo else "  (blocco unico)"),
        f"  Fuori frigo {fmt(t['appretto'])}"
        + ("  (appretto)" if p.staglio_prima_frigo else "  (staglio + palline + appretto)"),
        f"  Stesura     {fmt(t['stesura'])}",
        f"\nMATURAZIONE: {piano.matur_tot:.1f} h-eq   "
        f"(target W {p.flour_w}: {piano.mat_min}-{piano.mat_max} h-eq)",
    ]
    if piano.matur_tot < piano.mat_min:
        out.append(f"  -> poca: {piano.mat_min - piano.matur_tot:.1f} h-eq sotto il minimo "
                   f"({piano.mat_min}); anticipa IMPASTO_ORA o usa farina più debole")
    elif piano.matur_tot > piano.mat_max:
        out.append(f"  -> troppa: {piano.matur_tot - piano.mat_max:.1f} h-eq sopra il massimo "
                   f"({piano.mat_max}); posticipa IMPASTO_ORA o usa farina più forte")
    elif piano.w_ok:
        out.append(f"  -> maturazione nel range per questa farina fino al W {piano.w_ok[-1]:g}")
    else:
        out.append("  -> maturazione nel range")

    out.append(f"\nLIEVITAZIONE: {piano.liev_tot:.1f} h-eq   (puntata {pr['liev_punt']:.1f}"
               f" + frigo {pr['liev_frigo']:.1f} + appretto {pr['liev_appr']:.1f})")
    if piano.note:
        out.append("\nNOTE:")
        out += [f"  ! {n}" for n in piano.note]
    return "\n".join(out)

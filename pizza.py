" Pizza maturazione in frigo "
# spianata 0.70, 0.025, 0.0023 0.08
# pizza 21/02/2025 0.62 0.025 0.0023 0.0
# pizza 15/03/2025 0.65 0.025 0.0023 0.0 3x260(3x220 + Titti) difficile da gestire, calare lievito
# pizza 30/03/2025 0.65 0.025 0.0021 0.0 3x260(3x220 + Titti)
# spianata 10/04/2025 0.70 0.025 0.03 0.08 920 1 comunque poco alveolata, aumentare hydro a 80 e farina
# pizza 12/04/2025 0.68 0.025 0.0021 0.0 3x260(3x220 + Titti)
# pizza 06/09/2025 0.68 0.025 0.0021 0.0 3x260(3x220 + Titti) temperatura 26.4°C, tutto ok
# spianata 06/09/2025 0.80 0.025 0.03 0.08 1200 1; buona ma aumentare farina, la teglia è grande
# spianata 15/11/2025 0.80 0.025 0.03 0.08 1500 1; teglia riempita meglio
# pizza 11/04/2026 0.70 0.025 0.0021 0.0 4x250; provato con Molina Vigevano Vesuvio; panetti un po' giù, aggiungere sale
# pizza 09/05/2026 [0.70, 0.035, 0.0021, 0.0, 250, 4] buona, ma panetti un po' giù e non molto digeribile, provare più maturazione e fare lo staglio dopo
# spianata 09/05/2026 [0.80, 0.025, 0.03, 0.08, 1500, 1] buona
# pizza 26/05/2026 [0.70, 0.035, 0.0021, 0.0, 250, 4] fatto lo staglio 2 ore prima di toglierle da frigo dopo il frigo, pare venuta bene; panetti leggermente giù ma non troppo
import sys
from typing import Literal
from utils.modello_fisico import simula_processo, ore_maturazione_range, Y_RIF, FATTORE_FRESCO_EQ
from utils.calcoli_tempo import fmt, calcola_fasi_tempo

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

# =============================================================================
# 1) CONFIG INGREDIENTI  (tutte le percentuali sono sulla farina = baker's %)
#    Esempio: 0.70 = 70%, 0.025 = 2.5%
# =============================================================================
INGREDIENTS_LIST: list[float] = [0.70, 0.035, 0.0021, 0.0, 240, 4]

WATER_PERCENTAGE: float = INGREDIENTS_LIST[0]  # %  acqua sulla farina      (0.70 = 70%)
SALT_PERCENTAGE: float  = INGREDIENTS_LIST[1]  # %  sale sulla farina       (0.025 = 2.5%)
YEAST_PERCENTAGE: float = INGREDIENTS_LIST[2]  # %  lievito sulla farina
OIL_PERCENTAGE: float   = INGREDIENTS_LIST[3]  # %  olio sulla farina       (0 per pizza)

PANETTO_WEIGHT: float = INGREDIENTS_LIST[4]    # g  peso obiettivo di un panetto
PIZZA_NUMBER: int     = int(INGREDIENTS_LIST[5])  #    numero di panetti

# =============================================================================
# 2) CONFIG FERMENTAZIONE
# =============================================================================
TEMP_AMB: float   = 19.5  # °C  temperatura ambiente di casa  <-- parametro principale da cambiare
TEMP_FRIGO: float =  4.0  # °C  temperatura del frigo
FLOUR_W: float | tuple[float, float] = (270, 290)  #  forza della farina (W): debole <240, media 240-320, forte >320; oppure range (min, max) del produttore
# IMPASTO_ORA è un INPUT dell'utente: tu scegli a che ora vuoi fare l'impasto il G1.
# Lo script calcola puntata e appretto dalla temperatura, e il frigo riempie il resto.
IMPASTO_ORA: float = 16.20   # h  ora del Giorno 1 in cui fai l'impasto  [ORA_MIN..ORA_MAX]
STESURA_ORA: float = 18.5   # h  ora (dell'ultimo giorno) in cui stendi
STAGLIO_PRIMA_FRIGO: bool = False  # True = palline fatte a fine puntata, poi in frigo; False = blocco unico in frigo, staglio dopo
TIPO_LIEVITO: Literal["fresco", "secco"] = "fresco"  # tipo di lievito a cui si riferisce YEAST_PERCENTAGE

# --- Misure (None / 0 = non misurato: il modello ignora la dinamica della temperatura) ---
T_IMPASTO_INIZIALE: float | None = None  # °C  temperatura al cuore a fine impastatura, all'inizio della puntata (None = TEMP_AMB)
T_IMPASTO_PRE_FRIGO: float | None = None  # °C  temperatura al cuore subito prima di metterlo in frigo (None = prevista dal modello)
TAU_BLOCCO_H: float  = 0.0  # h  costante di tempo dell'impasto in blocco unico (0 = cambio di temperatura istantaneo)
TAU_PALLINE_H: float = 0.0  # h  costante di tempo delle palline: appretto, e frigo se STAGLIO_PRIMA_FRIGO

# ========================== Limiti ================================
ORA_MIN: float     =  8   # h  prima di questa ora da errore
ORA_MAX: float     = 22   # h  dopo questa ora da errore
GIORNI_TOTALI: int = 2  #    quanti giorni calendario coprono il processo (impasto→cottura)
# ==================================================================

# =============================================================================
# 3) CALCOLO INGREDIENTI
# =============================================================================
DOUGH_WEIGHT = PANETTO_WEIGHT * PIZZA_NUMBER

# farina * (1 + acqua% + sale% + olio% + lievito%) = peso impasto
FLOUR = DOUGH_WEIGHT / (1 + WATER_PERCENTAGE + SALT_PERCENTAGE
                        + OIL_PERCENTAGE + YEAST_PERCENTAGE)
WATER = FLOUR * WATER_PERCENTAGE
SALT  = FLOUR * SALT_PERCENTAGE
OIL   = FLOUR * OIL_PERCENTAGE
YEAST = FLOUR * YEAST_PERCENTAGE
print(f"Dough weight = {DOUGH_WEIGHT:.0f} g")
print(f"Flour  = {FLOUR:.0f} g")
print(f"Water  = {WATER:.0f} g")
print(f"Salt   = {SALT:.1f} g")
print(f"Oil    = {OIL:.1f} g")
print(f"Yeast  = {YEAST:.2f} g ({TIPO_LIEVITO})\n")

# =============================================================================
# 4) CALENDARIO (ore dalla mezzanotte di G1) — importa funzioni da modello_fisico.py
#    G1 = 0..24, G2 = 24..48, G3 = 48..72
# =============================================================================

durata_totale: float = (GIORNI_TOTALI - 1) * 24.0 + STESURA_ORA - IMPASTO_ORA
lievito_fresco_eq: float = YEAST_PERCENTAGE * FATTORE_FRESCO_EQ[TIPO_LIEVITO]
processo = simula_processo(durata_totale, TEMP_AMB, TEMP_FRIGO,
                           TEMP_AMB if T_IMPASTO_INIZIALE is None else T_IMPASTO_INIZIALE,
                           lievito_fresco_eq / Y_RIF, TAU_BLOCCO_H, TAU_PALLINE_H,
                           STAGLIO_PRIMA_FRIGO, T_IMPASTO_PRE_FRIGO)
ore_punt = processo['ore_punt']
ore_appr = processo['ore_appr']
matur_tot = processo['matur']
liev_tot = processo['liev_punt'] + processo['liev_frigo'] + processo['liev_appr']

# Calendario a partire dalle durate simulate (calcoli_tempo)
timeline = calcola_fasi_tempo(IMPASTO_ORA, STESURA_ORA, GIORNI_TOTALI, ore_punt, ore_appr)
t_impasto = timeline['impasto']
t_frigo_start = timeline['frigo_start']
t_appretto = timeline['appretto']
t_stesura = timeline['stesura']
ore_frigo = timeline['ore_frigo']

mat_min, mat_max = ore_maturazione_range(FLOUR_W)
w_min, w_max = FLOUR_W if isinstance(FLOUR_W, tuple) else (FLOUR_W, FLOUR_W)
griglia: list[float] = sorted({w_min, w_max, *(w for w in range(100, 505, 5) if w_min <= w <= w_max)})
w_ok: list[float] = [w for w in griglia
                     if ore_maturazione_range(w)[0] <= matur_tot <= ore_maturazione_range(w)[1]]

# =============================================================================
# 5) REPORT
# =============================================================================
errori = []
if not (ORA_MIN <= IMPASTO_ORA <= ORA_MAX):
    errori.append(f"IMPASTO_ORA={IMPASTO_ORA} fuori finestra {ORA_MIN}-{ORA_MAX}.")
if ore_frigo < 0:
    errori.append(f"Frigo negativo ({ore_frigo:.1f} h): puntata + appretto non stanno "
                  "nello span. Riduci PUNTATA_TARGET o APPRETTO_TARGET.")

print("=" * 60)
print(f"PIANIFICAZIONE  (T amb={TEMP_AMB:.0f}°C, frigo={TEMP_FRIGO:.0f}°C)")
print("=" * 60)

if errori:
    print("\n!!!!!!  ERRORE: orari non realizzabili  !!!!!!")
    for e in errori:
        print(f"  - {e}")
    print("\n(Correggi i parametri in cima e rilancia.)")
    sys.exit(1)

print(f"\nFASI A TEMPERATURA AMBIENTE:")
print(f"  Puntata + pieghe (G1): {ore_punt:4.1f} h a {TEMP_AMB:.0f}°C"
      + ("  (saltata: >35°C)" if ore_punt == 0 else ""))
print(f"  Appretto palline (G3): {ore_appr:4.1f} h a {TEMP_AMB:.0f}°C")
print(f"  Frigo che ne risulta : {ore_frigo:4.1f} h a {TEMP_FRIGO:.0f}°C")

print("\nCALENDARIO:")
print(f"  Impasto     {fmt(t_impasto)}  (pieghe ogni 30 min)")
print(f"  In frigo    {fmt(t_frigo_start)}"
      + ("  (dopo staglio e palline)" if STAGLIO_PRIMA_FRIGO else "  (blocco unico)"))
print(f"  Fuori frigo {fmt(t_appretto)}"
      + ("  (appretto)" if STAGLIO_PRIMA_FRIGO else "  (staglio + palline + appretto)"))
print(f"  Stesura     {fmt(t_stesura)}")

print(f"\nMATURAZIONE: {matur_tot:.1f} h-eq   (target W {FLOUR_W}: {mat_min}-{mat_max} h-eq)")
if matur_tot < mat_min:
    print(f"  -> poca: {mat_min - matur_tot:.1f} h-eq sotto il minimo ({mat_min}); "
          "anticipa IMPASTO_ORA o usa farina più debole")
elif matur_tot > mat_max:
    print(f"  -> troppa: {matur_tot - mat_max:.1f} h-eq sopra il massimo ({mat_max}); "
          "posticipa IMPASTO_ORA o usa farina più forte")
else:
    print(f"  -> maturazione nel range per questa farina fino al W {w_ok[-1]:g}")

print(f"\nLIEVITAZIONE: {liev_tot:.1f} h-eq   (puntata {processo['liev_punt']:.1f}"
      f" + frigo {processo['liev_frigo']:.1f} + appretto {processo['liev_appr']:.1f})")
note = []
if TAU_BLOCCO_H == 0 or TAU_PALLINE_H == 0:
    note.append("costanti di tempo non misurate (0): la temperatura dell'impasto cambia di colpo")
if ore_frigo < 12:
    note.append(f"frigo solo {ore_frigo:.1f} h: anticipa IMPASTO_ORA per allungarlo")
if TEMP_AMB >= 24:
    note.append(f"fa caldo ({TEMP_AMB:.0f}°C): tieni d'occhio la puntata")
if note:
    print("\nNOTE:")
    for n in note:
        print(f"  ! {n}")

# =============================================================================
# 6) PROCEDURA
# =============================================================================

#print("\n" + "=" * 60)
#print("PROCEDURA")
#print("=" * 60)
#print(f"{fmt(t_impasto, upper=True)} — IMPASTO: sciogli lievito in acqua, aggiungi farina, "
#      "impasta. Aggiungi sale a metà incordatura, olio alla fine.")
#if ore_punt > 0:
#    print(f"   Puntata {ore_punt:.1f} h a tamb con pieghe ogni 30 min, poi in frigo.")
#else:
#    print("   In frigo subito (fa troppo caldo).")
#print(f"   FRIGO {ore_frigo:.0f} h.")
#print(f"{fmt(t_appretto, upper=True)} — fuori dal frigo: staglio, palline, "
#      f"appretto {ore_appr:.1f} h a tamb.")
#print(f"{fmt(t_stesura, upper=True)} — STESURA.")



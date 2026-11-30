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
#
# Versione da riga di comando. Stessa logica della GUI (gui.py):
#   parte 1: utils/ingredienti.py    percentuali -> grammi
#   parte 2: utils/pianificazione.py ingredienti + fattori -> tempistiche
import sys
from typing import Literal
from utils.versione import VERSIONE
from utils.ingredienti import Ricetta, calcola_ingredienti, report_ingredienti
from utils.pianificazione import Parametri, pianifica, report_piano

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

if "--version" in sys.argv:
    print(f"Pizza {VERSIONE}")
    sys.exit(0)

# =============================================================================
# 1) CONFIG INGREDIENTI  (tutte le percentuali sono sulla farina = baker's %)
#    Esempio: 0.70 = 70%, 0.025 = 2.5%
# =============================================================================
INGREDIENTS_LIST: list[float] = [0.70, 0.035, 0.0021, 0.0, 240, 4]
# [acqua, sale, lievito, olio, peso panetto (g), numero di panetti]
TIPO_LIEVITO: Literal["fresco", "secco"] = "fresco"  # tipo di lievito a cui si riferisce il lievito sopra

TIPO_RICETTA: Literal["diretto", "biga"] = "diretto"
# Solo per "biga": [quota di farina in biga, idratazione della biga, lievito sulla farina di biga]
BIGA_LIST: list[float] = [0.40, 0.44, 0.01]

ricetta = Ricetta(acqua=INGREDIENTS_LIST[0], sale=INGREDIENTS_LIST[1],
                  lievito=INGREDIENTS_LIST[2], olio=INGREDIENTS_LIST[3],
                  peso_panetto=INGREDIENTS_LIST[4], n_panetti=int(INGREDIENTS_LIST[5]),
                  tipo_lievito=TIPO_LIEVITO, tipo=TIPO_RICETTA,
                  biga_farina=BIGA_LIST[0], biga_acqua=BIGA_LIST[1], biga_lievito=BIGA_LIST[2])

# =============================================================================
# 2) CONFIG FERMENTAZIONE
# =============================================================================
parametri = Parametri(
    temp_amb=19.5,    # °C  temperatura ambiente di casa  <-- parametro principale da cambiare
    temp_frigo=4.0,   # °C  temperatura del frigo
    flour_w=(270, 290),  #  forza della farina (W): debole <240, media 240-320, forte >320; oppure range (min, max) del produttore
    # impasto_ora è un INPUT dell'utente: tu scegli a che ora vuoi fare l'impasto il G1.
    # Lo script calcola puntata e appretto dalla temperatura, e il frigo riempie il resto.
    impasto_ora=16.20,  # h  ora del Giorno 1 in cui fai l'impasto  [ora_min..ora_max]
    stesura_ora=18.5,   # h  ora (dell'ultimo giorno) in cui stendi
    staglio_prima_frigo=False,  # True = palline fatte a fine puntata, poi in frigo; False = blocco unico in frigo, staglio dopo
    # --- Misure (None / 0 = non misurato: il modello ignora la dinamica della temperatura) ---
    t_impasto_iniziale=None,   # °C  temperatura al cuore a fine impastatura (None = temp_amb)
    t_impasto_pre_frigo=None,  # °C  temperatura al cuore subito prima del frigo (None = prevista dal modello)
    tau_blocco_h=0.0,   # h  costante di tempo dell'impasto in blocco unico (0 = cambio di temperatura istantaneo)
    tau_palline_h=0.0,  # h  costante di tempo delle palline: appretto, e frigo se staglio_prima_frigo
    # --- Limiti ---
    ora_min=8,          # h  prima di questa ora da errore
    ora_max=22,         # h  dopo questa ora da errore
    giorni_totali=2,    #    quanti giorni calendario coprono il processo (impasto→cottura)
)

# =============================================================================
# 3) PARTE 1: INGREDIENTI
# =============================================================================
ingredienti = calcola_ingredienti(ricetta)
print(report_ingredienti(ingredienti) + "\n")
if ingredienti.biga is not None:
    print("Pianificazione per la ricetta con biga non ancora disponibile "
          "(per ora usa pizza-biga.py).")
    sys.exit(0)

# =============================================================================
# 4) PARTE 2: TEMPISTICHE
# =============================================================================
piano = pianifica(ingredienti, parametri)
print(report_piano(parametri, piano))
if piano.errori:
    sys.exit(1)

# =============================================================================
# 5) PROCEDURA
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

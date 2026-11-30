"""Finestre di dialogo aperte dai menu: limiti orari, costanti del modello, esito della prova."""

import tkinter as tk
from tkinter import ttk

from gui_utils.campi import Campi
from utils.modello_fisico import APPRETTO_TARGET, PUNTATA_TARGET, Q10_LIEV, Q10_MATUR, Y_RIF

LARGHEZZA_TESTO = 520

# (chiave, etichetta, valore predefinito) dei campi delle costanti del modello
OBIETTIVI = [("obiettivo_puntata", "Obiettivo puntata (h-eq)", PUNTATA_TARGET),
             ("obiettivo_appretto", "Obiettivo appretto (h-eq)", APPRETTO_TARGET),
             ("y_rif", "Lievito di riferimento (% fresco)", Y_RIF * 100)]
Q10 = [("q10_liev", "Q10 lievitazione (usato)", Q10_LIEV),
       ("q10_liev_min", "   intervallo di incertezza: min", 2.0),
       ("q10_liev_max", "   intervallo di incertezza: max", 2.5),
       ("q10_matur", "Q10 maturazione (usato)", Q10_MATUR),
       ("q10_matur_min", "   intervallo di incertezza: min", 1.3),
       ("q10_matur_max", "   intervallo di incertezza: max", 2.2)]
ESITO = [("esito_peso_crudo", "Pezzo di prova: peso crudo (g)"),
         ("esito_peso", "Pezzo di prova: peso cotto (g)"),
         ("esito_volume", "Pezzo di prova: volume cotto (mL)"),
         ("esito_alveolatura", "Alveolatura (1-9)"), ("esito_consistenza", "Consistenza (1-9)"),
         ("esito_sapore", "Sapore (1-9)"), ("esito_digeribilita", "Digeribilità (1-9)")]

CHIAVI_COSTANTI = tuple(chiave for chiave, _etichetta, _valore in OBIETTIVI + Q10)
CHIAVI_ESITO = tuple(chiave for chiave, _etichetta in ESITO) + ("esito_collasso",)

TESTO_OBIETTIVI = (
    "Servono a stabilire quanto durano puntata e appretto. Sono convenzioni, non misure.\n"
    "1 h-eq (ora-equivalente) è il lavoro di lievitazione che un impasto con il lievito di "
    "riferimento compie in 1 ora a 20 °C. Con più caldo o più lievito lo stesso lavoro richiede "
    "meno ore reali, con più freddo o meno lievito ne richiede di più.\n"
    "• Puntata: quanto lievitare prima del frigo (predefinito 2 h-eq).\n"
    "• Appretto: quanto lievitare dopo il frigo, prima di stendere (predefinito 4 h-eq).\n"
    "• Lievito di riferimento: dose di lievito fresco (% sulla farina) a cui 1 h-eq vale 1 ora "
    "reale a 20 °C.\n"
    "Contano solo i prodotti obiettivo × lievito di riferimento: raddoppiare uno dei due "
    "equivale a raddoppiare l'altro. Se hai misurato i volumi, il log traduce gli obiettivi in "
    "litri attesi secondo la tua curva.")
TESTO_Q10 = (
    "Ogni +10 °C la velocità si moltiplica per il Q10; sotto i 20 °C si divide. Sono stime, non "
    "dati misurati qui. Il valore usato è quello del calcolo principale; l'intervallo serve "
    "all'analisi di incertezza nel log, che mostra i risultati agli estremi.")
TESTO_ESITO = (
    "La pizza condita non si pesa: le misure oggettive si fanno su un PEZZO DI PROVA SENZA "
    "CONDIMENTO. Il modo più semplice è una pallina piccola (30-50 g) dello stesso impasto, "
    "tirata a disco e infornata insieme alla pizza, nello stesso punto del forno. In alternativa "
    "un pezzo di cornicione pulito, tagliato dopo la cottura.\n"
    "• Peso crudo e peso cotto (dopo il raffreddamento): danno la perdita di cottura.\n"
    "• Volume cotto, per spostamento: il pezzo in un contenitore graduato pieno di semi o riso "
    "(il volume è la differenza di livello), sempre con lo stesso metodo. Con il peso dà il "
    "volume specifico (mL/g), una misura standard della leggerezza.\n"
    "I confronti tra prove valgono solo a parità di forno e di cottura: altrimenti si misura "
    "il forno, non l'impasto. Le misure più utili restano quelle sull'impasto prima di "
    "infornare (volumi e temperature nel tempo).\n"
    "I punteggi da 1 a 9 sono soggettivi: servono per confrontare le prove, non per misurare. "
    "Per confronti affidabili assaggia alla cieca, a parità di condizioni, e ripeti. La "
    "digeribilità a casa non si misura: tienila come annotazione.")


def definisci_costanti(campi: Campi) -> None:
    """Crea le variabili delle costanti del modello (con i valori predefiniti)."""
    for chiave, _etichetta, valore in OBIETTIVI + Q10:
        campi.definisci_num(chiave, valore)


def definisci_esito(campi: Campi) -> None:
    """Crea le variabili dei campi dell'esito (vuote)."""
    for chiave, _etichetta in ESITO:
        campi.definisci_num(chiave, None)
    campi.definisci_spunta("esito_collasso", False)


def _finestra(parent: tk.Widget, titolo: str) -> ttk.Frame:
    """Crea una finestra non modale con titolo e restituisce il riquadro del contenuto."""
    w = tk.Toplevel(parent)
    w.title(titolo)
    w.transient(parent.winfo_toplevel())
    w.resizable(False, False)
    f = ttk.Frame(w, padding=12)
    f.pack()
    return f


def _spiegazione(parent: tk.Widget, testo: str) -> None:
    """Paragrafo di spiegazione a capo automatico."""
    ttk.Label(parent, text=testo, wraplength=LARGHEZZA_TESTO, justify="left"
              ).pack(anchor="w", pady=(0, 8))


def _gruppo(parent: tk.Widget, titolo: str) -> ttk.LabelFrame:
    """Riquadro con titolo."""
    g = ttk.LabelFrame(parent, text=titolo, padding=8)
    g.pack(fill="x", pady=(0, 8))
    return g


def finestra_limiti(parent: tk.Widget, campi: Campi, ora_min: float, ora_max: float) -> None:
    """Limiti dell'ora dell'impasto (fuori finestra il calcolo segnala un errore).
    I campi sono legati alle variabili di `campi`: le modifiche valgono dal calcolo successivo."""
    f = _finestra(parent, "Limiti orari")
    ttk.Label(f, text="L'ora dell'impasto deve restare in questa finestra."
              ).pack(anchor="w", pady=(0, 8))
    g = ttk.Frame(f)
    g.pack(anchor="w")
    r = campi.ora(g, 0, "ora_min", "Ora impasto min", ora_min)
    campi.ora(g, r, "ora_max", "Ora impasto max", ora_max)
    ttk.Button(f, text="Chiudi", command=f.winfo_toplevel().destroy).pack(anchor="e", pady=(10, 0))


def finestra_costanti(parent: tk.Widget, campi: Campi) -> None:
    """Costanti del modello: obiettivi di lievitazione, lievito di riferimento, Q10 e relativi
    intervalli di incertezza, con la spiegazione di ciascun gruppo. Valgono dal calcolo successivo."""
    f = _finestra(parent, "Costanti del modello")
    g = _gruppo(f, "Obiettivi di lievitazione (convenzioni)")
    _spiegazione(g, TESTO_OBIETTIVI)
    t = ttk.Frame(g)
    t.pack(anchor="w")
    for riga, (chiave, etichetta, valore) in enumerate(OBIETTIVI):
        campi.num(t, riga, chiave, etichetta, valore)
    g = _gruppo(f, "Q10 (accelerazione ogni +10 °C) e incertezza")
    _spiegazione(g, TESTO_Q10)
    t = ttk.Frame(g)
    t.pack(anchor="w")
    for riga, (chiave, etichetta, valore) in enumerate(Q10):
        campi.num(t, riga, chiave, etichetta, valore)
    ttk.Button(f, text="Chiudi", command=f.winfo_toplevel().destroy).pack(anchor="e")


def finestra_esito(parent: tk.Widget, campi: Campi) -> None:
    """Esito della prova: peso e volume del pezzo cotto, punteggi 1-9 e collasso osservato."""
    f = _finestra(parent, "Esito della prova")
    _spiegazione(f, TESTO_ESITO)
    g = _gruppo(f, "Esito")
    t = ttk.Frame(g)
    t.pack(anchor="w")
    for riga, (chiave, etichetta) in enumerate(ESITO):
        campi.num(t, riga, chiave, etichetta, None)
    campi.spunta(g, "esito_collasso", "Collasso osservato (l'impasto è ceduto)", False
                 ).pack(anchor="w", pady=(6, 0))
    ttk.Button(f, text="Chiudi", command=f.winfo_toplevel().destroy).pack(anchor="e")

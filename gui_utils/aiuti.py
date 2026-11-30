"""Testi dei suggerimenti che compaiono passando il mouse su etichetta o campo."""

AIUTI: dict[str, str] = {
    "tipo_ricetta": "Diretto: un solo impasto. Biga: una parte della farina fermenta prima "
                    "(biga) e il resto è il rinfresco. Per la biga, per ora si calcolano "
                    "solo gli ingredienti, non le tempistiche.",
    "bloccato": "Blocca tutti i campi della ricetta (e della biga) per non cambiarli per "
                "sbaglio mentre provi altri orari e temperature. I calcoli continuano a usarli.",
    "acqua": "Acqua totale in % sul peso della farina (idratazione). 70 = 700 g di acqua per "
             "ogni kg di farina. Con la biga comprende anche l'acqua della biga.",
    "sale": "Sale in % sulla farina. 2,5 = 25 g per kg di farina.",
    "lievito": "Lievito totale in % sulla farina, del tipo scelto sotto. Con la biga comprende "
               "anche il lievito della biga. Il modello lo converte in lievito fresco "
               "equivalente per calcolare la velocità di lievitazione.",
    "olio": "Olio in % sulla farina. 0 per la pizza.",
    "malto": "Malto in % sulla farina. 0 se non lo usi. Per ora il modello dei tempi lo ignora.",
    "peso_panetto": "Peso obiettivo di ogni panetto, in grammi.",
    "n_panetti": "Numero di panetti. Peso impasto = peso panetto × numero di panetti.",
    "tipo_lievito": "Tipo di lievito a cui si riferisce la percentuale. Il secco è circa 3 volte "
                    "più concentrato del fresco (valore indicativo tra 2,5 e 3): cambiando "
                    "tipo va cambiata anche la percentuale.",
    "biga_farina": "Quota della farina totale che va in biga. 40 = il 40% della farina è nella "
                   "biga, il resto nel rinfresco.",
    "biga_acqua": "Idratazione della biga: acqua in % sulla farina di biga. La biga classica "
                  "è circa 44%.",
    "biga_lievito": "Lievito in % sulla farina di biga (classica circa 1%). Il lievito del "
                    "rinfresco è il totale meno questo.",
    "temp_amb": "Temperatura della stanza in cui fai puntata e appretto, in °C. È il parametro "
                "che più influenza le durate.",
    "temp_frigo": "Temperatura del frigo, in °C.",
    "w_min": "Forza della farina (W) dalla scheda del produttore: debole <240, media 240-320, "
             "forte >320. Se il produttore dà un range, qui va il minimo. Determina la "
             "maturazione consigliata.",
    "w_max": "Massimo del range di W del produttore. Lascia vuoto se hai un solo valore.",
    "impasto_ora": "Ora (ore:minuti) del primo giorno in cui fai l'impasto. È un dato che scegli "
                   "tu: puntata e appretto sono calcolati e il frigo riempie il resto.",
    "stesura_ora": "Ora (ore:minuti) dell'ultimo giorno in cui stendi la pizza.",
    "giorni_totali": "Quanti giorni di calendario coprono il processo, dall'impasto alla "
                     "cottura. 2 = impasto un giorno, stesura il giorno dopo.",
    "staglio": "Se spuntato, le palline si formano a fine puntata e vanno in frigo già "
               "separate. Altrimenti l'impasto sta in frigo in blocco unico e lo staglio si "
               "fa dopo il frigo. Il blocco si raffredda più lentamente delle palline.",
    "t_impasto_iniziale": "Temperatura al cuore dell'impasto appena finito di impastare, in °C. "
                          "Vuoto = si assume la temperatura ambiente.",
    "t_impasto_pre_frigo": "Temperatura al cuore subito prima di metterlo in frigo, in °C. "
                           "Se la dai sostituisce quella prevista dal modello. Vuoto = prevista.",
    "tau_blocco_h": "Costante di tempo del blocco unico in frigo, in ore: dopo questo tempo "
                    "l'impasto ha percorso circa il 63% della distanza dalla temperatura del "
                    "frigo. Si ricava da due misure al cuore in frigo. 0 = cambio istantaneo.",
    "tau_palline_h": "Come sopra, per le palline. Serve anche per il riscaldamento durante "
                     "l'appretto. 0 = cambio istantaneo.",
    "ora_min": "Prima di quest'ora l'ora dell'impasto è segnalata come errore.",
    "ora_max": "Dopo quest'ora l'ora dell'impasto è segnalata come errore.",
}

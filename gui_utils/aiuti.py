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
    "impasto_ora": "Data e ora in cui fai l'impasto. Clicca la data per aprire il calendario; "
                   "l'ora si scrive in ore e minuti. È un dato che scegli tu: puntata e "
                   "appretto sono calcolati e il frigo riempie il resto. Cambiando il giorno "
                   "dell'impasto la stesura si sposta dello stesso numero di giorni.",
    "stesura_ora": "Data e ora in cui stendi la pizza (clicca la data per il calendario). "
                   "I giorni del processo si ricavano dalle due date: non vanno inseriti.",
    "staglio": "Se spuntato, le palline si formano a fine puntata e vanno in frigo già "
               "separate. Altrimenti l'impasto sta in frigo in blocco unico e lo staglio si "
               "fa dopo il frigo. Il blocco si raffredda più lentamente delle palline.",
    "misure_prima": "Punti misurati tra la fine dell'impastatura e l'ingresso in frigo. Premi + "
                    "per aggiungerne uno: propone giorno e ora attuali (G1 = giorno "
                    "dell'impasto). Di ogni punto si scrivono temperatura al cuore (°C) e volume "
                    "(litri), anche uno solo dei due. La prima temperatura è quella iniziale, "
                    "l'ultima quella all'ingresso in frigo. Misura sempre nello stesso punto.",
    "valore_temp": "Temperatura al cuore dell'impasto in °C, misurata con la sonda sempre "
                   "nello stesso punto. Lascia vuoto se non l'hai misurata.",
    "valore_aria": "Temperatura dell'aria attorno all'impasto in quel momento, in °C: della "
                   "stanza (prima e fuori dal frigo) o del frigo (in frigo). Se la scrivi, il "
                   "modello usa queste temperature al posto di quella fissa del modulo per "
                   "quella fase, interpolando tra un punto e l'altro. Lascia vuoto per usare "
                   "la temperatura fissa.",
    "valore_volume": "Volume dell'impasto in litri. Metodo pratico: contenitore trasparente a "
                     "pareti dritte, tarato una volta con l'acqua (segni ogni 100 mL con del "
                     "nastro), così si legge il livello direttamente. Per le palline in appretto "
                     "usa una pallina-spia piccola in un bicchiere graduato. "
                     "Lascia vuoto se non l'hai misurato. Non serve per τ: compare nel grafico "
                     "'Andamento' e nel confronto con la lievitazione prevista dal modello.",
    "ingresso_frigo": "Registra data e ora attuali come momento in cui metti l'impasto in "
                      "frigo. È l'inizio del raffreddamento: la temperatura all'ingresso è "
                      "l'ultima misura prima del frigo, fatta poco prima.",
    "ingresso_modifica": "Cambia giorno, ora e minuti dell'ingresso in frigo, oppure "
                         "rimuovi la registrazione.",
    "misure_frigo": "Punti misurati mentre l'impasto è in frigo (temperatura e volume). Più "
                    "punti, e più distanti nel tempo, danno una stima di τ migliore. Premi + "
                    "per aggiungerne uno con giorno e ora attuali.",
    "misure_dopo": "Punti misurati dopo il frigo, durante l'appretto (temperatura e volume). Le "
                   "temperature, se salgono dal freddo verso l'ambiente, danno il τ delle "
                   "palline per il riscaldamento. Premi + per aggiungerne uno.",
    "obiettivo_puntata": "Quanta lievitazione deve compiere l'impasto prima del frigo, in "
                         "ore-equivalenti (h-eq). 1 h-eq = il lavoro che un impasto con il lievito "
                         "di riferimento compie in 1 ora a 20 °C. È una convenzione, non una "
                         "misura. Predefinito 2.",
    "obiettivo_appretto": "Quanta lievitazione devono compiere le palline dopo il frigo, prima "
                          "di stendere, in h-eq. Convenzione, non misura. Predefinito 4.",
    "y_rif": "Dose di lievito fresco (% sulla farina) a cui 1 h-eq vale 1 ora reale a 20 °C. "
             "Convenzione: contano solo i prodotti obiettivo × lievito di riferimento, quindi "
             "raddoppiarlo equivale a raddoppiare gli obiettivi. Con più lievito le ore reali "
             "si accorciano in proporzione. Predefinito 0,21.",
    "q10_liev": "Fattore per cui si moltiplica la velocità di lievitazione ogni +10 °C. Stima, "
                "non un dato misurato qui. Valore usato nel calcolo principale (predefinito 2,2).",
    "q10_liev_min": "Estremo basso dell'intervallo di incertezza del Q10 della lievitazione "
                    "(predefinito 2,0). Serve solo all'analisi di incertezza nel log.",
    "q10_liev_max": "Estremo alto dell'intervallo di incertezza del Q10 della lievitazione "
                    "(predefinito 2,5).",
    "q10_matur": "Fattore per cui si moltiplica la velocità di maturazione ogni +10 °C. La "
                 "maturazione è la somma di più processi: stima grezza. Valore usato nel calcolo "
                 "principale (predefinito 1,5).",
    "q10_matur_min": "Estremo basso dell'intervallo di incertezza del Q10 della maturazione "
                     "(predefinito 1,3).",
    "q10_matur_max": "Estremo alto dell'intervallo di incertezza del Q10 della maturazione "
                     "(predefinito 2,2: i Q10 di reazioni enzimatiche sono spesso vicini a 2).",
    "esito_peso_crudo": "Peso in grammi del pezzo di prova prima di infornarlo: una pallina "
                        "piccola (30-50 g) dello stesso impasto, senza condimento, infornata con "
                        "la pizza. Mai la pizza condita. Può essere la stessa pallina-spia usata per il volume "
                        "in appretto: si pesa quando entra nel bicchiere.",
    "esito_peso": "Peso in grammi dello stesso pezzo di prova dopo la cottura e il "
                  "raffreddamento. Con il peso crudo dà la perdita di cottura; con il volume, il "
                  "volume specifico.",
    "esito_volume": "Volume in mL del pezzo di prova cotto, per spostamento: il pezzo in un "
                    "contenitore graduato pieno di semi o riso, il volume è la differenza di "
                    "livello. Sempre con lo stesso metodo e nello stesso forno.",
    "esito_alveolatura": "Punteggio da 1 a 9 (soggettivo) per l'alveolatura. Per confronti "
                         "affidabili assaggia alla cieca e un solo assaggio non basta.",
    "esito_consistenza": "Punteggio da 1 a 9 (soggettivo) per la consistenza.",
    "esito_sapore": "Punteggio da 1 a 9 (soggettivo) per il sapore.",
    "esito_digeribilita": "Punteggio da 1 a 9 (soggettivo) per la digeribilità. A casa non si "
                          "può misurare: tienilo solo come annotazione.",
    "esito_collasso": "Spunta se l'impasto è ceduto (si è sgonfiato). Il calo di volume dopo il "
                      "picco si vede anche dalle misure di volume.",
    "tau_stimato": "Costante di tempo τ stimata dalle misure: dopo τ ore l'impasto ha percorso "
                   "circa il 63% della distanza dalla temperatura del frigo. È calcolata, non "
                   "va inserita. Senza misure il modello assume 0 (cambio istantaneo). Se "
                   "'Staglio prima del frigo' è spuntato vale per le palline, altrimenti per il blocco.",
    "nota_prova": "Nota libera su questa prova (farina, ambiente, impressioni...). Compare "
                  "nello storico.",
    "calcola": "Ricalcola ingredienti e tempistiche con i valori attuali (scorciatoia: Invio). "
               "Il programma salva la prova a ogni calcolo.",
    "nuova_prova": "Chiude la prova corrente (resta salvata nello storico) e ne inizia una "
                   "nuova con le stesse impostazioni ma senza misure. Usala ogni nuovo giorno "
                   "di lavoro.",
    "ora_min": "Prima di quest'ora l'ora dell'impasto è segnalata come errore.",
    "ora_max": "Dopo quest'ora l'ora dell'impasto è segnalata come errore.",
}

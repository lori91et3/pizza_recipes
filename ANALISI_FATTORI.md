# Fattori che determinano tempi e qualità di lievitazione e maturazione

Analisi teorica per guidare l'evoluzione del modello (`SPECIFICHE_MODELLO.md`).

Metodo: si parte dai meccanismi fisici, chimici e biologici, non dai risultati delle infornate. Dove indico un'incertezza, la lascio dichiarata. Non compaiono coefficienti numerici nuovi: nessuno è verificabile senza misure. Le direzioni degli effetti (più/meno veloce) sono qualitative e di letteratura generale; le grandezze no.

## 1. Il quadro: due orologi e un vincolo

Una buona fermentazione lunga non è una sola grandezza. Sono tre cose diverse, governate da fattori diversi.

| Grandezza | Cos'è | Chi la guida |
|---|---|---|
| **Orologio del gas** (lievitazione) | CO₂ prodotta dal lievito | Lievito, temperatura, zuccheri disponibili, sale, acqua |
| **Orologio della maturazione** | Reazioni enzimatiche (amido, proteine, fibre) e acidificazione batterica | Tempo, temperatura, enzimi della farina, acqua, pH, sale |
| **Tenuta** (vincolo) | Quanto gas la rete glutinica riesce a trattenere prima di cedere | Proteine (W, P/L), idratazione, sale, impastatura e pieghe; peggiora con la maturazione (proteolisi, acidità) |

Conseguenze, tutte ricavate dalla teoria:

1. **Il lievito sposta l'orologio del gas, non (a primo ordine) quello della maturazione.** Più lievito = più gas nello stesso tempo, stessa maturazione. È la leva che permette di far arrivare i due orologi al loro obiettivo nello stesso momento, cioè alla stesura.
2. **La temperatura sposta entrambi gli orologi**, ma di quantità diverse se i Q10 sono diversi. Il modello usa 2,2 e 1,5; la differenza è piccola rispetto all'incertezza dei due valori (vedi 6).
3. **W non è un fattore di velocità.** È un indicatore della rete glutinica, quindi del vincolo di tenuta. Usarlo come obiettivo di maturazione (come fa il modello) significa dire che farine più forti sopportano più maturazione prima di perdere tenuta. Il modello è coerente con questa lettura, ma solo per il limite superiore: vedi 6.
4. **Un processo è buono quando alla stesura:** il gas totale prodotto è nella finestra utile, la maturazione è nella finestra voluta, la rete non ha ceduto, e l'impasto ha la temperatura giusta per essere steso. Le prime tre sono condizioni congiunte: non si risolvono regolando solo le ore.

## 2. Fattori dell'orologio del gas

Il gas prodotto in un istante è `velocità = (lievito attivo) × (attività per cellula a quella T) × (substrato disponibile) × (inibizioni)`.

| Fattore | Meccanismo | Direzione | Forma teorica | Nel modello |
|---|---|---|---|---|
| **Dose di lievito** | Più cellule producono più gas | più lievito → più veloce | Proporzionale solo se le cellule non crescono (vedi sotto) | Sì, lineare |
| **Crescita delle cellule** | Il lievito si moltiplica durante la fermentazione | tempi lunghi e dosi basse → effetto della dose più debole del lineare | `N(t) = N₀·e^{μt}`, gas cumulato `∝ N₀(e^{μt}−1)/μ` | No |
| **Temperatura** | L'attività enzimatica del lievito cresce con T fino a un massimo (circa 30-35 °C), poi cala | più caldo → più veloce, fino al massimo | Q10 o Arrhenius nel range d'uso; curva con massimo oltre | Q10 = 2,2 |
| **Temperatura reale dell'impasto** | Il blocco ha inerzia termica: non segue l'ambiente | impasto caldo in frigo → resta attivo ore | Newton con τ | Sì (passo B) |
| **Fase di latenza** | Dopo l'impasto o dopo un cambio di T le cellule si riadattano | allunga l'avvio | Ritardo iniziale; più lungo se freddo o se il lievito secco va reidratato | No |
| **Tipo e stato del lievito** | Fresco, secco attivo, istantaneo: attività per grammo e latenza diverse | — | Fattore di conversione + latenza | Solo conversione ×3 |
| **Sale** | Stress osmotico e ionico sulle cellule | più sale → più lento | Dipende dalla **concentrazione nell'acqua**, `sale% / acqua%`, non dal sale sulla farina | No |
| **Idratazione** | Più acqua = più mobilità di substrati, meno concentrazione di sale e zuccheri | più acqua → più veloce | Agisce sia direttamente sia diluendo il sale | No |
| **Zuccheri disponibili** | Gli zuccheri liberi della farina bastano per le prime ore; poi il lievito dipende dal maltosio prodotto dall'amilasi sull'amido danneggiato | tempi lunghi → il gas può dipendere dagli enzimi della farina | Velocità che a un certo punto cala | No |
| **Sostanze aggiunte** | Zucchero o miele in dosi alte inibiscono (osmosi); malto aggiunge enzimi e zuccheri | — | — | Fuori scopo (la ricetta non li usa) |
| **pH** | L'acidificazione sposta le condizioni | pH più basso → in generale altera attività di lievito ed enzimi | Non modellabile senza misura | No |

Nota sulla crescita delle cellule. Se la crescita è trascurabile, raddoppiare il lievito dimezza il tempo per lo stesso gas (modello attuale). Se non lo è, raddoppiare il lievito accorcia di circa `ln2 / μ` e non della metà. Il peso del termine cresce all'allungarsi del tempo e al diminuire della dose, cioè proprio in processi lunghi con poco lievito. `μ` dipende dalla temperatura e in frigo è molto piccolo: il termine conta soprattutto nelle fasi a temperatura ambiente.

Nota sul volume. Il volume dell'impasto non coincide con il gas prodotto: parte della CO₂ resta disciolta nell'acqua dell'impasto (la solubilità è maggiore al freddo) e viene rilasciata quando l'impasto si scalda. Il modello ragiona sul gas prodotto (`L`), non sul volume, ed è la grandezza giusta.

## 3. Fattori dell'orologio della maturazione

La maturazione è un insieme di processi con dipendenze diverse da T e dai fattori: amido → zuccheri (amilasi), proteine → peptidi e amminoacidi (proteasi), fibre (emicellulasi), acidificazione (batteri lattici della farina), degradazione di fruttani e fitati (lievito ed enzimi).

| Fattore | Meccanismo | Direzione | Nel modello |
|---|---|---|---|
| **Tempo** | Le reazioni procedono con continuità | più tempo → più maturazione | Sì |
| **Temperatura** | Le reazioni enzimatiche seguono Q10/Arrhenius | più caldo → più veloce | Q10 = 1,5 |
| **Enzimi della farina** | Attività amilasica e proteasica dipendono da cereale, annata, macinazione, estrazione, eventuale malto | più attività → più veloce | No (`a_farina` = 1) |
| **Amido danneggiato** | Substrato dell'amilasi: più amido danneggiato = più zuccheri in tempi lunghi | più danneggiato → più zuccheri | No |
| **Idratazione** | Più acqua = più accesso degli enzimi al substrato | più acqua → più veloce | No |
| **Sale** | Inibisce in parte gli enzimi e rafforza il glutine | più sale → più lento (effetto modesto) | No |
| **pH e acidità** | Le proteasi della farina sono più attive a pH più basso; l'acidità cambia gluten e sapore | pH più basso → più proteolisi | No |
| **Lievito** | Degrada fruttani. A dosi alte e tempi molto lunghi può indebolire la rete (rilascio di composti dalle cellule morte) | secondo ordine | No |

Il lievito non entra quindi come fattore principale della maturazione: l'indipendenza è un'approssimazione di primo ordine, valida finché non si è in condizioni estreme di dose e durata.

## 4. Fattori della tenuta

| Fattore | Effetto sulla tenuta |
|---|---|
| Proteine (W, P/L, quantità) | Più proteine e rete più elastica → più gas trattenuto |
| Idratazione | Più acqua → rete più estensibile, in generale meno stabile |
| Sale | Rafforza il glutine |
| Impastatura e pieghe | Sviluppano e riordinano la rete; le pieghe distribuiscono anche gas e temperatura |
| Maturazione | La proteolisi e l'acidità indeboliscono la rete nel tempo: **tenuta e maturazione sono accoppiate** |
| Gas già prodotto | Una rete tirata da più gas è più vicina al limite |

Il modello non ha oggi una variabile di tenuta. Il limite superiore dell'obiettivo di maturazione per W ne è un'approssimazione indiretta.

## 5. Cosa è già implementato

| Fattore | Stato |
|---|---|
| Temperatura ambiente e frigo | Fatto |
| Temperatura reale dell'impasto (inerzia termica, τ blocco e palline) | Fatto, richiede misure |
| Dose di lievito (lineare) e tipo fresco/secco | Fatto |
| W come obiettivo (limite) della maturazione | Fatto, a gradini |
| Staglio prima o dopo il frigo | Fatto |
| Q10 diversi per lievitazione e maturazione | Fatto |
| **Sale, idratazione, farina (enzimi), pH, crescita cellulare, latenza, tenuta, prefermento** | **Non fatti** |

## 6. Cosa non torna nel modello attuale (da teoria)

1. **Q10 della maturazione.** La narrazione "il frigo rallenta la lievitazione più della maturazione" poggia sulla differenza tra 2,2 e 1,5. Nel codice quei valori sono presentati come "misurati in laboratorio, senza calibrazione personale". Non ho una fonte che li confermi, e i Q10 di singole reazioni enzimatiche sono spesso attorno a 2. In più la "maturazione" è una somma di processi con Q10 diversi (amilasi, proteasi, acidificazione). Il valore 1,5 è quindi una stima grezza, non un dato. Il commento nel codice è troppo sicuro.
2. **Dose lineare.** Vedi crescita delle cellule (sezione 2): per tempi lunghi e dosi basse l'effetto della dose è più debole del lineare.
3. **W per entrambi i limiti.** Teoricamente W (tenuta) fissa il massimo di maturazione tollerabile. Il minimo (quanta maturazione si vuole) è una scelta di chi cucina o di digeribilità e sapore, non una proprietà della farina. Oggi il modello li lega entrambi a W.
4. **Nessun controllo di coerenza tra i due orologi.** Il report dà lievitazione e maturazione, ma non dice se il gas totale è compatibile con la maturazione raggiunta e con la tenuta.
5. **Formula della temperatura dell'acqua.** I pesi uguali (`3 × T_obiettivo − …`) sono una regola empirica con il fattore d'attrito che assorbe gli errori. Un bilancio termico (massa × calore specifico) darebbe all'acqua un peso che dipende dall'idratazione, cioè dalla ricetta.

## 7. Ha senso implementarli? Valutazione

Criteri: (a) l'effetto è teoricamente robusto, (b) il parametro si può misurare o ricavare senza esperimenti sul risultato, (c) cambia le decisioni dell'utente (orari, dose).

| Candidato | (a) Effetto | (b) Misurabile | (c) Cambia le decisioni | Verdetto |
|---|---|---|---|---|
| Sale come concentrazione nell'acqua | Robusto (direzione) | No: il coefficiente va misurato con prove | Sì, se si varia sale o idratazione | **Struttura sì, coefficiente no**: usarlo solo per sensibilità (vedi sotto) |
| Idratazione | Robusto (direzione) | No, come sopra | Sì | Come il sale; subito utile nel bilancio termico (punto 5 della sezione 6) |
| Crescita delle cellule (`μ`) | Robusto (matematica) | No: servono misure | Sì, in particolare per dosi basse | Struttura con `μ = 0` di default (identica al modello lineare) |
| Latenza | Robusto | No | Poco, tranne per il lievito secco non reidratato | Rimandare |
| Enzimi della farina | Robusto | Solo indirettamente (scheda tecnica: numero di caduta, amido danneggiato, estrazione) | Poco senza dati | Input facoltativo `a_farina = 1`; nessun valore inventato |
| pH e acidità | Robusto | Sì: un pHmetro lo misura | Non modellabile con poche costanti | Non modellare; eventualmente registrarlo nelle prove |
| Tenuta | Robusto | No (volume inaffidabile in una terrina) | Sì, ma senza soglia non c'è decisione | Solo come confronto relativo tra prove, non come soglia |
| Prefermento (biga) | Robusto | Sì: massa, T e durata sono note | Sì | Implementare: è deterministico e già in `pizza-biga.py` |
| Arrhenius al posto di Q10 | Robusto | Solo la T di riferimento | Poco nel range 4-30 °C | Bassa priorità |
| Dose a parità di gas e maturazione | Teorico, relativo | Non serve | Sì: collega le due leve | Implementare come funzione (vedi 8) |
| Intervallo di incertezza (Q10, W, T) | Robusto | Non serve | Sì: mostra quanto sono affidabili i numeri | **Implementare per primo** |

Sulla sensibilità. Dato che il coefficiente di sale e idratazione non è noto, ha senso un'**analisi di sensibilità**: "se la velocità di lievitazione fosse del ±10% (o ±20%) rispetto al modello, la durata di puntata e appretto cambierebbe di X minuti e il frigo di Y". Non inventa coefficienti: mostra quanto il risultato dipende dalle ipotesi, e quanto vale la pena misurarle.

## 8. Ordine proposto

1. **Intervallo di incertezza**: ripetere il calcolo agli estremi di `Q10_LIEV`, `Q10_MATUR`, `W` e temperature, e mostrare un intervallo. Evita che 2 o 3 cifre decimali sembrino precisione.
2. **Fattore di velocità generico** (per sale, idratazione, farina, latenza): un moltiplicatore sulle velocità, 1 di default, con analisi di sensibilità. Quando ci saranno dati si sostituisce con la funzione giusta.
3. **Prefermento**: lievito del prefermento nella dose totale, calendario e maturazione con il tempo che ha già accumulato.
4. **Dose a parità di gas e maturazione**: per un calendario assegnato, la dose di lievito che dà lo stesso `L_totale` di un processo di riferimento scelto dall'utente. Calcolo relativo, non richiede ancore assolute.
5. **Coerenza dei due orologi nel report**: mostrare gas e maturazione a ogni fase, così si vede quale dei due è fuori finestra.
6. **Separare i limiti di maturazione**: massimo legato a W, minimo scelto dall'utente (valore di default dalla tabella attuale).
7. **Bilancio termico** per la temperatura dell'acqua: lega l'idratazione al modello.
8. **Misure oggettive utili**, se si vuole ancorare qualcosa: pH (pHmetro), peso del contenitore chiuso con valvola (la perdita di massa segue la CO₂ che esce), temperatura al cuore. Sono grandezze fisiche; non servono per adattare i parametri ai risultati delle prove.

Non conviene implementare (per ora): coefficienti di sale, idratazione, farina o pH presi da letteratura generica o stimati dalle infornate. Sarebbero numeri non verificati con la stessa apparenza di quelli misurati.

# Idee da implementare

Raccolta delle idee buone emerse nel progetto e **non ancora realizzate**. Cosa esiste e come
funziona è nel [README](README.md). Ogni voce dice perché ha senso, da dove si parte e che cosa
serve: solo codice, oppure dati da raccogliere.

Regole di metodo, valide per tutte le voci:

1. Un fattore entra nel codice solo se si può **misurare o ricavare senza usare i risultati
   delle prove**. Se è teoricamente rilevante ma non misurabile, entra come moltiplicatore con
   valore neutro (1) e si valuta con l'analisi di sensibilità, non con un coefficiente inventato.
2. Si calibrano solo **grandezze fisiche misurabili** (temperature, τ, volumi). Gli esiti
   (alveolatura, sapore) servono a confrontare le prove, non ad adattare parametri.
3. Più parametri non significano più accuratezza: sono utili solo se misurati o calibrati. Un
   coefficiente preso da letteratura generica o stimato dalle infornate ha l'aspetto di un dato
   misurato senza esserlo: meglio dichiarare l'ignoranza.

## Ordine consigliato

1. **Verificare con i dati le assunzioni esistenti** (sezione 1): Q10 della lievitazione,
   proporzionalità con la dose, latenza iniziale. Sono il punto più debole del modello.
2. **Test automatici** (sezione 6): oggi i controlli sono script fuori dal repository.
3. **Biga** (sezione 5): è l'unica ricetta senza pianificazione dei tempi.
4. **Sale, idratazione, farina** (sezione 2), solo con prove controllate (una variabile per volta).
5. Il resto, a seconda di cosa mostrano i dati.

---

## 1. Verificare con i dati le assunzioni esistenti

### 1.1 Stima del Q10 della lievitazione dai volumi

Il Q10 della lievitazione (oggi 2,2) è l'unica costante della lievitazione misurabile
direttamente, ora che si registrano volume e temperatura nel tempo.

- **Metodo semplice**: lo stesso impasto, diviso in due, a due temperature note; si misura il
  tempo per raggiungere lo stesso aumento di volume (per esempio +30%). Il rapporto dei tempi è
  l'inverso del rapporto delle velocità: `Q10 = (t₁/t₂)^(10/ΔT)`. Non serve sapere come il volume
  dipende dal gas.
- **Metodo sulla singola prova**: cercare il Q10 per cui `V ≈ a + b·L(t; Q10)` aderisce meglio
  (R² massimo). Richiede una temperatura `T(t)` accurata: dipende dalla qualità di `τ`.
- **Cautele**: usare le prime fasi, prima che la rete cominci a cedere; confrontare solo prove
  con la stessa farina e idratazione; il volume è in ritardo sul gas (CO₂ disciolta al freddo).
- **Serve**: dati (volumi nel tempo a temperature diverse) e un piccolo strumento di calcolo.

### 1.2 Dose di lievito: proporzionalità, crescita delle cellule, saturazione

Il modello assume `L ∝ dose`. È vero solo se le cellule non crescono. Con crescita
`N(t) = N₀·e^{μt}` il gas cumulato è `∝ N₀(e^{μt}−1)/μ`: per tempi lunghi e dosi basse,
raddoppiare il lievito accorcia di circa `ln2/μ` e non della metà. `μ` dipende dalla temperatura
ed è molto piccolo in frigo, quindi il termine conta soprattutto nelle fasi a temperatura
ambiente. A dosi alte la risposta può anche saturare (substrato, CO₂).

- **Struttura**: esponente sulla dose o termine di crescita con `μ = 0` di default (identico al
  modello lineare). Valori solo da prove a dosi diverse, stessa temperatura e stessa farina.
- **Serve**: dati.

### 1.3 Latenza iniziale

Il modello parte subito a piena velocità. Dopo l'impasto, o dopo un cambio di temperatura, le
cellule si riadattano; la latenza è più lunga se l'impasto è freddo o se il lievito secco va
reidratato. I volumi misurati mostrano se esiste: se il volume parte in ritardo rispetto a
`L(t)`, serve un ritardo iniziale. Da valutare prima sui dati; poi un parametro con valore 0.

### 1.4 Obiettivi espressi in aumento di volume

Oggi gli obiettivi di puntata e appretto sono in h-eq (convenzioni) e il log li traduce in litri
attesi con la retta `V ≈ a + b·L`. Il passo successivo è l'inverso: scegliere l'obiettivo come
"+X% di volume" e ricavare le h-eq dalla retta della prova di riferimento. Così la convenzione
diventa una soglia osservabile. Rimane vero che il volume non è una misura assoluta del gas.

### 1.5 Incertezza completa

L'analisi di incertezza copre i Q10. Mancano:

- gli estremi di **W** (range del produttore) e delle **temperature** (±1-2 °C di ambiente e frigo);
- un **moltiplicatore generico** delle velocità (±10%, ±20%) per mostrare quanto il risultato
  dipende da fattori che il modello non ha (sale, idratazione, farina). Non inventa coefficienti:
  mostra quanto varrebbe la pena misurarli.

Serve solo codice.

---

## 2. Fattori fisici non ancora nel modello

Il gas prodotto in un istante è `(lievito attivo) × (attività per cellula a quella T) × (substrato) × (inibizioni)`.
La tabella riassume i fattori noti dalla teoria, la direzione dell'effetto (di letteratura
generale, qualitativa) e come entrerebbero. **Nessun coefficiente è noto con affidabilità per un
modello a poche costanti.**

| Fattore | Meccanismo e direzione | Forma teorica | Come misurarlo |
|---|---|---|---|
| **Sale** | Stress osmotico e ionico sul lievito; più sale, più lento. Rafforza il glutine; inibisce in parte gli enzimi | Dipende dalla **concentrazione nell'acqua** `sale% / acqua%`, non dal sale sulla farina | Prove a due dosi di sale; rapporto delle velocità a parità di T |
| **Idratazione** | Più acqua: più mobilità di substrati ed enzimi, meno concentrazione di sale e zuccheri; più veloce | Agisce direttamente e diluendo il sale | Come sopra |
| **Enzimi e amido danneggiato** | L'amilasi, sull'amido danneggiato, produce il maltosio di cui il lievito ha bisogno nei tempi lunghi: più attività, più gas e più maturazione | Fattore `a_farina` (1 di default) | Indizi sulla scheda tecnica: numero di caduta, amido danneggiato, estrazione; nessuna relazione verificata |
| **Zuccheri disponibili** | Gli zuccheri liberi bastano per le prime ore, poi il gas dipende dall'amilasi: la velocità può calare nel tempo | Limitazione di substrato | Dal confronto di curve di volume |
| **pH e acidità** | L'acidificazione (CO₂ disciolta, batteri lattici della farina) cambia l'attività di enzimi e glutine; le proteasi sono più attive a pH più basso | Non modellabile con poche costanti | pHmetro. Per un impasto con solo lievito il pH varia poco in 24-48 h (da verificare): osservabile debole, non vale l'acquisto per questo |
| **Tenuta della rete** | Proteine (W, P/L), idratazione, sale, pieghe; cala con la maturazione (proteolisi, acidità): **tenuta e maturazione sono accoppiate** | Vincolo, non velocità: un limite al gas totale prima del cedimento | Picco di volume e calo successivo (già nel log); soglia per farina in frazione di gas, da più prove |
| **Curva della temperatura** | Il Q10 vale solo tra circa 4 e 30 °C; oltre serve un massimo (30-35 °C) e un calo. In alternativa Arrhenius, con lo stesso numero di parametri | `g(T)` con massimo | Prove oltre i 28 °C |
| **Sostanze aggiunte** | Zucchero e miele in dosi alte inibiscono (osmosi); il malto aggiunge enzimi e zuccheri; l'olio ritarda | — | Il malto è già nella ricetta ma il modello dei tempi lo ignora |

**Moltiplicatori `f_altri_liev` e `f_altri_matur` (default 1)**: la struttura per accogliere
sale, idratazione, farina e latenza senza coefficienti inventati. Servono solo codice e analisi
di sensibilità (1.5). Le funzioni calibrate (`s_sale`, `f_idratazione`) arrivano solo con prove
controllate.

**Interdipendenze da ricordare.** Il lievito non è del tutto indipendente dalla maturazione:
degrada i fruttani e, a dosi alte e tempi molto lunghi, può indebolire la rete (rilascio di
composti dalle cellule morte). Sono effetti di secondo ordine.

---

## 3. Temperatura e processo

- **`τ` diversi per raffreddamento e riscaldamento**, per contenitore e per frigo ventilato o no.
  Oggi il modello usa un solo `τ` per oggetto (blocco, palline). Il raffreddamento reale non è
  un'esponenziale perfetta: il bordo si raffredda prima del cuore; ricavare `τ` dai punti dopo la
  prima ora.
- **Calore di fermentazione**: il metabolismo del lievito scalda l'impasto, soprattutto in masse
  grandi. La sonda lo mostra come scarto sopra l'esponenziale. Effetto di secondo ordine.
- **Profilo previsto della temperatura dell'aria**: oggi il profilo viene solo dai punti
  misurati. Manca un profilo per il futuro, quando non ci sono ancora misure (per esempio più
  fredda di notte), e il frigo che si scalda quando lo si apre.
- **Momento dello staglio come parametro continuo** (per esempio a un certo numero di ore dalla
  fine del frigo), al posto del solo "prima o dopo il frigo".
- **Bilancio termico per la temperatura dell'acqua**: oggi non c'è. La formula del "desired dough
  temperature" è `T_acqua = 3 × T_obiettivo − (T_farina + T_ambiente + T_attrito)`, con
  `T_attrito` ricavato da una misura di `T0`. I pesi uguali sono una regola empirica; un
  bilancio (massa × calore specifico) dà all'acqua un peso che dipende dall'idratazione.
  Funzione utile: la temperatura dell'acqua consigliata per una `T0` obiettivo.

---

## 4. Maturazione e obiettivi

- **Target continuo in W**, al posto dei gradini a 240, 280, 320 e 360.
- **Massimo e minimo con significati diversi**: il massimo dipende da W (tenuta della rete); il
  minimo è una scelta dell'utente (quanta maturazione si vuole). Oggi entrambi dipendono da W.
- **Coerenza dei due orologi nel report**: gas e maturazione a ogni fase, per vedere quale dei
  due è fuori finestra. Il gas totale deve essere compatibile con la maturazione raggiunta e con
  la tenuta.
- **Dose di lievito consigliata**: per un calendario assegnato, la dose che dà lo stesso `L`
  totale (e la stessa maturazione) di una prova di riferimento scelta dall'utente. Calcolo
  relativo, senza ancore assolute.
- **Maturazione e misure**: oggi nessuna misura la vede. Con più osservabili (vedi pH sopra)
  si potrebbe separare acidificazione, proteolisi e amido, che hanno Q10 diversi. Finché non ci
  sono, resta una stima dichiarata.

---

## 5. Biga (prefermento)

La parte 1 calcola già biga e rinfresco. Manca la pianificazione dei tempi, che oggi esiste solo
in `pizza-biga.py` con il modello semplice:

- la biga raggiunge una prontezza obiettivo (15 h-eq con l'1% di lievito) tra l'avvio e
  l'impasto, con un'ora di avvio e una di impasto date dall'utente; il tempo si divide tra
  ambiente e frigo in modo che sia pronta all'ora dell'impasto, e se non è possibile si
  suggerisce la dose di lievito;
- la farina della biga matura da subito, quella del rinfresco solo dall'impasto: maturazione
  pesata;
- integrare nel modello esteso: il lievito della biga e del rinfresco entrano nella dose
  totale, la temperatura dell'impasto e i `τ` valgono anche qui, e la biga ha il proprio
  calendario nella timeline.

Serve solo codice (massa, temperatura e durata della biga sono note).

---

## 6. Uso e qualità

- **Test automatici** in `tests/`. I controlli già scritti (script fuori dal repository) sono:
  equivalenza con il modello semplice a `τ = 0`; recupero di `τ` da dati sintetici con e senza
  rumore; regressione del volume (recupero di `a` e `b`); profilo dell'aria costante uguale
  alla temperatura costante; coerenza della serie con i totali per fase; migrazione delle prove
  salvate; calendario e giorni dedotti. Sono il modo di non rompere il modello cambiandolo.
- **Confronto tra prove**: `τ`, `T_in`, volumi ed esiti di più giorni sugli stessi grafici,
  senza adattare parametri. Oggi l'elenco mostra solo cosa contiene ogni prova.
- **Spinta in forno**: se la pallina-spia usata in appretto è anche il pezzo di prova, il volume
  cotto diviso per il volume a fine appretto è la spinta in forno, una misura oggettiva più
  significativa del solo volume cotto. Serve solo codice: il volume a fine appretto è già un
  punto misurato e il volume cotto è nell'esito.
- **Protocollo per gli esiti soggettivi**: assaggio alla cieca, a parità di condizioni e
  ripetuto; i punteggi da soli non bastano. La digeribilità a casa non si misura.
- **Misure fisiche aggiuntive**: peso del contenitore chiuso con valvola (la perdita di massa
  segue la CO₂ che esce; da verificare quanta ne resta disciolta); foto della sezione del cotto
  con una scala per stimare la porosità.
- **Procedura scritta**: riattivare la sezione PROCEDURA di `pizza.py` (ora commentata) con il
  testo che cambia con lo staglio prima o dopo il frigo.
- **Esportazione dei dati** delle prove (per esempio in CSV) per analizzarli fuori dal programma.

---

## 7. Cosa non conviene fare per ora

- Coefficienti di sale, idratazione, farina o pH presi da letteratura generica o stimati dalle
  infornate.
- pH, zuccheri, crescita delle cellule e latenza come parametri del modello senza dati che li
  giustifichino.
- Adattare parametri sui punteggi sensoriali.
- Un solo numero con molte cifre al posto di un intervallo: la precisione apparente non è
  accuratezza.

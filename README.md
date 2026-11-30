# Pizza: pianificazione di impasto e tempi

**Versione 1.0** (definita in `utils/versione.py`; si vede nel titolo della finestra, in Aiuto → Informazioni e con `python pizza.py --version`).

Programma per pianificare un impasto a lunga lievitazione: dalle percentuali calcola gli
ingredienti in grammi, e dagli ingredienti, dalla temperatura e dagli orari calcola quanto
devono durare puntata, frigo e appretto, con un calendario. Se si misurano temperature e volumi
durante la prova, il modello usa le misure per correggere i tempi e per controllare se stesso.

Le idee non ancora realizzate sono in [SPECIFICHE_MODELLO.md](SPECIFICHE_MODELLO.md).

## Indice

1. [Avvio](#1-avvio)
2. [Uso dell'interfaccia](#2-uso-dellinterfaccia)
3. [Come funziona il modello](#3-come-funziona-il-modello)
4. [Misure di temperatura, volume ed esito](#4-misure-di-temperatura-volume-ed-esito)
5. [Incertezza e costanti del modello](#5-incertezza-e-costanti-del-modello)
6. [Riga di comando e biga](#6-riga-di-comando-e-biga)
7. [Dati salvati](#7-dati-salvati)
8. [Struttura del codice](#8-struttura-del-codice)
9. [Affidabilità e limiti](#9-affidabilità-e-limiti)

## 1. Avvio

Serve Python 3.10 o successivo con tkinter (incluso nelle installazioni standard). Non ci sono
dipendenze da installare. Il codice è stato provato con Python 3.14 su Windows.

```
python gui.py      # interfaccia grafica
python pizza.py    # versione da riga di comando (configurazione in cima al file)
```

Si avviano dalla cartella del progetto: i moduli `utils` e `gui_utils` si importano da lì.

## 2. Uso dell'interfaccia

La finestra ha tre colonne: ricetta, ambiente e misure, risultati. Passando il mouse su
etichette e campi compare una spiegazione di ogni variabile.

**Barra in alto.** Data della prova, una nota libera, il pulsante **Nuova prova** e il pulsante
**Calcola** (scorciatoia: Invio). Il programma calcola e salva la prova a ogni "Calcola".

**Menu.**

| Menu | Voce | Cosa fa |
|---|---|---|
| Prova | Nuova prova (Ctrl+N) | Chiude la prova corrente (resta salvata) e ne inizia una: stesse impostazioni e costanti, nessuna misura né esito, impasto oggi e stesura dopo lo stesso numero di giorni |
| Prova | Esito della prova… | Peso e volume del pezzo cotto, punteggi 1-9, collasso osservato |
| Archivio | Storico (dettagli e grafici)… | Elenco delle prove con il dettaglio di quella scelta (ricetta, misure, τ, esito) e il grafico delle temperature; si può aprire come prova corrente o eliminare |
| Archivio | Elenco e pulizia delle prove… | Tabella di tutte le prove (data, nota, impasto → stesura, dati misurati, esito), ordinabile per colonna, con selezione multipla ed eliminazione. "Seleziona le prove vuote" sceglie quelle senza misure né esito. La prova corrente non si elimina |
| Impostazioni | Costanti del modello… | Obiettivi di puntata e appretto, lievito di riferimento, Q10 e relativi intervalli di incertezza, con la spiegazione di ciascuno |
| Impostazioni | Limiti orari impasto… | Finestra oraria in cui deve cadere l'impasto (predefinita 8:00-22:00) |
| Aiuto | Informazioni… | Versione del programma, scopo e cartella dei dati |

**1) Ricetta (percentuali sulla farina).** Tipo di ricetta (diretto o biga), acqua, sale, lievito,
olio, malto, peso e numero dei panetti, tipo di lievito (fresco o secco). Con la biga si
aggiungono quota di farina in biga, idratazione e lievito della biga. La spunta "Blocca
ingredienti" disabilita i campi della ricetta per non cambiarli per sbaglio. Le percentuali si
scrivono in %, con la virgola o il punto decimale.

**2) Ambiente e orari.** Temperatura di ambiente e frigo, W della farina (minimo e massimo
facoltativo), data e ora dell'impasto e della stesura, e la spunta "Staglio prima del frigo".
Le date si scelgono con un calendario a comparsa (clic sulla data o sul pulsante ▾). I giorni
totali non si inseriscono: si deducono dalle due date (da 1 a 7) e la stesura deve essere dopo
l'impasto. Spostando il giorno dell'impasto, la stesura si sposta dello stesso numero di giorni.

**3) Misure.** Tre liste di punti, ciascuna con il pulsante `+`:

- **Prima del frigo**: tra la fine dell'impastatura e l'ingresso in frigo;
- **In frigo**;
- **Fuori frigo (appretto)**.

Ogni punto ha giorno e ora (proposti dall'orologio), temperatura dell'impasto (°C), volume
(litri) e temperatura dell'aria (°C). Ciascun valore è facoltativo. Il pulsante **Ho messo in
frigo** registra data e ora dell'ingresso e scrive la data accanto al pulsante; **Modifica**
permette di correggerla o di rimuoverla. Sotto le liste compare il τ calcolato (vedi sezione 4).

**Risultati.** In alto una barra colorata con le quantità degli ingredienti (una barra per
impasto, biga e rinfresco). Sotto due schede: **Timeline**, con le fasi sull'asse del tempo e le
frecce su impasto, in frigo, fuori frigo e stesura; **Andamento**, con la temperatura
dell'impasto (curva del modello e punti misurati) e, sotto, il volume misurato con la
lievitazione e la maturazione previste. In fondo il log testuale, che va a capo e ha una barra
di scorrimento. Le righe di note e avvisi sono in rosso.

Il log contiene, nell'ordine: ingredienti; **MISURE** (T iniziale, ingresso in frigo, τ, aria,
volume); **VOLUME E LIEVITAZIONE DEL MODELLO**; **ESITO**; **PIANIFICAZIONE** (fasi,
calendario, maturazione, lievitazione, note); **INCERTEZZA**.

Con la ricetta con biga il programma calcola solo gli ingredienti: la pianificazione dei tempi
con la biga non è implementata.

## 3. Come funziona il modello

### 3.1 Due orologi

Il processo è descritto da due grandezze che avanzano con la temperatura dell'impasto, misurate
in **ore-equivalenti (h-eq)**: ore reali moltiplicate per un fattore di velocità riferito a 20 °C.

```
f(T) = Q10 ^ ((T − 20) / 10)          Q10 = accelerazione ogni +10 °C

L = (Y / Y_rif) · ∫ f_liev(T(t)) dt    lievitazione (gas prodotto)
M = ∫ f_matur(T(t)) dt                 maturazione (enzimi, acidificazione)
```

- `L` dipende dalla dose di lievito `Y` (fresco equivalente: il secco vale 3 volte, indicativo)
  rispetto a quella di riferimento `Y_rif`; `M` non dipende dal lievito (primo ordine).
- Q10 predefiniti: 2,2 per la lievitazione e 1,5 per la maturazione. Sono **stime con un
  intervallo di incertezza**, non dati misurati (vedi sezione 5).
- Il lievito sposta l'orologio del gas senza spostare quello della maturazione: è la leva per
  far arrivare i due obiettivi insieme alla stesura. La temperatura sposta entrambi.
- W non è un fattore di velocità: indica la tenuta della rete e fissa il target di maturazione.

### 3.2 Le fasi

Il tempo tra impasto e stesura è diviso in tre fasi:

1. **Puntata** a temperatura ambiente: dura finché `L` raggiunge l'obiettivo di puntata
   (predefinito 2 h-eq). Se l'aria è a 35 °C o più la puntata è saltata.
2. **Appretto** a temperatura ambiente, dopo il frigo: dura finché `L` raggiunge l'obiettivo di
   appretto (predefinito 4 h-eq) prima della stesura. La durata si trova per bisezione.
3. **Frigo**: riempie il tempo che resta. Se è negativo, l'orario non è realizzabile e il
   programma lo segnala.

L'orario dell'impasto e quello della stesura sono dati dall'utente; puntata e appretto sono
calcolati. Gli orari del calendario sono arrotondati per eccesso a 5 minuti.

### 3.3 Temperatura dell'impasto

L'impasto non cambia temperatura di colpo: tende a quella dell'aria con una costante di tempo `τ`.

```
T(t) = T_aria + (T0 − T_aria) · exp(−t / τ)        passi di 1 minuto
```

Si usano due costanti: `τ_blocco` (impasto in blocco unico: puntata e frigo) e `τ_palline`
(appretto, e frigo se si fa lo staglio prima del frigo). Con `τ = 0` (non misurata) il cambio è
istantaneo. La temperatura all'ingresso in frigo, se misurata, sostituisce quella prevista.

La temperatura dell'aria è quella fissa del modulo, oppure un **profilo misurato**: se in una
fase ci sono punti con la temperatura dell'aria, il modello usa l'interpolazione lineare tra i
punti (costante prima del primo e dopo l'ultimo) al posto del valore fisso.

### 3.4 Maturazione e farina

Il target di maturazione dipende da W con una regola pratica, non validata su dati:

| W | Target (h-eq) |
|---|---|
| < 240 | 6-12 |
| 240-279 | 12-24 |
| 280-319 | 24-48 |
| 320-359 | 48-72 |
| ≥ 360 | 72-96 |

Con un range di W del produttore (per esempio 270-290) il target è l'unione dei range agli
estremi. Il log dice se la maturazione è sotto, dentro o sopra il target e fino a quale W resta
nel range.

### 3.5 Ingredienti

`farina = peso impasto / (1 + acqua + sale + olio + malto + lievito)`, con le percentuali sulla
farina. Con la biga la parte 1 calcola anche biga e rinfresco: `acqua` e `lievito` restano i totali;
il lievito del rinfresco è il totale meno quello della biga.

## 4. Misure di temperatura, volume ed esito

Le misure si prendono con una sonda al cuore dell'impasto, sempre nello stesso punto. Vengono
elaborate da `utils/misure.py`.

### 4.1 Temperature e τ

- **T iniziale**: il primo punto prima del frigo. Con un solo punto vale come temperatura iniziale
  se è più vicino all'orario dell'impasto che all'ingresso in frigo, altrimenti come temperatura
  all'ingresso. Se il punto iniziale è preso più di 20 minuti dopo l'impasto il log avvisa che può essere sottostimata.
- **T all'ingresso in frigo**: l'ultimo punto prima del frigo.
- **τ in frigo**: regressione lineare di `ln|T − T_frigo|` contro il tempo, sui punti in frigo
  e sull'ultimo punto pre-frigo (se è entro 15 minuti dall'ingresso). Con due punti coincide con
  `τ = −Δt / ln((T₂ − T_frigo) / (T₁ − T_frigo))`.
  - Si scartano i punti a meno di 0,5 °C dalla temperatura dell'ambiente di riferimento.
  - `τ` non si calcola se la variazione tra primo e ultimo punto è sotto 1,5 °C (il rumore
    della sonda dominerebbe).
  - Il log dà lo scarto medio e i `τ` delle coppie consecutive; avvisa se differiscono oltre
    1,5 volte o se lo scarto supera 1 °C (il raffreddamento non è un'esponenziale semplice).
  - Con la spunta "Staglio prima del frigo" il `τ` va alle palline, altrimenti al blocco.
- **τ delle palline in appretto**: i punti "Fuori frigo", se la temperatura sale dal freddo
  verso l'ambiente, danno un `τ` con la stessa regressione. Senza staglio prima del frigo è
  usato per le palline nell'appretto; con staglio resta quello ricavato in frigo e questo è solo
  un confronto.
- **τ in ambiente** dai punti prima del frigo: solo informativo.
- L'altra costante, se non misurata, resta 0 e il log lo dice.

### 4.2 Volume

Il volume si scrive in litri negli stessi punti. Non entra nel calcolo di `τ` né nelle durate:
serve a controllare il modello.

- **Frazione di gas** `1 − V₀/V` (assume il primo volume senza gas) e **volume specifico** in
  litri per kg di impasto, per confrontare prove diverse.
- **Confronto con la lievitazione del modello**: regressione `V ≈ a + b·L(t)` sui punti nel
  periodo simulato (almeno 3 punti, con una variazione di `L` di almeno 0,5 h-eq). `a` è il
  volume dell'impasto senza gas (da cui la densità implicita) e `b` i litri di gas per h-eq. Lo
  scarto e R² dicono se la forma temporale del modello regge; sotto R² 0,8 il log avvisa.
  Nessun parametro del modello viene modificato. Il log riporta anche il volume atteso a fine
  puntata, a inizio appretto e alla stesura secondo la retta: traduce gli obiettivi in litri.
- **Picco e cedimento**: con almeno 3 punti, il log indica il picco di volume e avvisa se dopo
  il picco il volume cala oltre il 3%: è una misura diretta della tenuta della rete.

### 4.3 Esito

La pizza condita non si pesa: le misure oggettive sul cotto si fanno su un **pezzo di prova senza
condimento**, per esempio una pallina piccola (30-50 g) dello stesso impasto, tirata a disco e
infornata insieme alla pizza nello stesso punto del forno, oppure un pezzo di cornicione pulito.
Dal menu Prova si registrano:

- **peso crudo** e **peso cotto** del pezzo di prova (dopo il raffreddamento): danno la perdita
  di cottura in %;
- **volume cotto** del pezzo, per spostamento di semi o riso in un contenitore graduato: con il
  peso dà il volume specifico in mL/g, una misura standard della leggerezza;
- punteggi da 1 a 9 per alveolatura, consistenza, sapore e digeribilità, **soggettivi**: servono
  solo per confrontare le prove;
- la spunta "collasso osservato".

I confronti tra prove valgono solo a parità di forno e di cottura: altrimenti si misura il forno,
non l'impasto. Nessun parametro del modello viene adattato sugli esiti.

### 4.4 Consigli pratici per misurare

Le misure più utili sono quelle **sull'impasto prima di infornare**: sono quelle che il modello
descrive. Non bastano un valore prima e uno dopo l'ultima fase: serve una curva, quindi alcuni
punti in ogni fase (impasto, fine puntata, ingresso in frigo, qualche punto in frigo, uscita,
appretto, stesura), gli stessi in cui si misura la temperatura.

- **Volume del blocco**: contenitore trasparente a pareti dritte, tarato una volta con l'acqua
  (segni sul nastro ogni 100 mL), così si legge il livello direttamente in litri senza aprire
  né toccare l'impasto. Leggere il livello a ±5 mm in un contenitore da 10 cm di diametro dà
  circa ±40 mL, cioè ±4% su 1 L: sufficiente per aumenti del 30% o più.
- **Volume delle palline in appretto**: una pallina-spia piccola, messa in un bicchiere
  graduato al momento dello staglio, con un segno al livello iniziale. Una massa piccola si
  scalda e si raffredda più in fretta del blocco, quindi la spia è affidabile in appretto
  (dove tutto è vicino alla temperatura ambiente) ma non in frigo: lì si misura il blocco.
  La pallina-spia può essere anche il **pezzo di prova** da infornare (sezione 4.3): si pesa
  quando entra nel bicchiere (peso crudo) e si cuoce alla fine. Serve estrarla senza sgonfiarla
  (bicchiere unto o con carta forno) e cuocerla sempre nello stesso modo, per esempio così com'è.
- **Temperatura dell'aria**: un termometro vicino all'impasto, letto negli stessi istanti.
- **Niente pesate della pizza condita.** Nemmeno servono pesate dell'impasto nel tempo, se non
  per vedere quanta acqua evapora in frigo (una misura di copertura, non di fermentazione).

## 5. Incertezza e costanti del modello

**Costanti** (menu Impostazioni → Costanti del modello). Valgono dal calcolo successivo e si
salvano con la prova.

- **Obiettivi di puntata e appretto** (h-eq): quanto lavoro di lievitazione deve compiere
  l'impasto prima del frigo e prima di stendere. **Sono convenzioni, non misure.**
- **Lievito di riferimento** `Y_rif` (% fresco sulla farina, predefinito 0,21): dose a cui
  1 h-eq vale 1 ora reale a 20 °C. È una convenzione: contano solo i prodotti obiettivo × `Y_rif`,
  quindi raddoppiare uno dei due equivale a raddoppiare l'altro. Con più lievito le ore si
  accorciano in proporzione.
- **Q10** di lievitazione e maturazione, ciascuno con un intervallo di incertezza (predefiniti
  2,0-2,5 e 1,3-2,2: ampiezze scelte, non da una fonte verificata).

**Analisi di incertezza.** A ogni calcolo il modello viene ripetuto agli estremi degli
intervalli dei Q10 (quattro angoli più il valore usato) e il log mostra minimo e massimo di
puntata, appretto, frigo, lievitazione e maturazione, e in quanti scenari la maturazione esce dal
target. Le grandezze sono monotone nei Q10, quindi gli estremi sono negli angoli. Con una stanza
vicina ai 20 °C le durate cambiano poco; lievitazione e maturazione cambiano di più, perché il
frigo (4 °C) è lontano dal riferimento.

## 6. Riga di comando e biga

`pizza.py` ripete la stessa logica da terminale. La configurazione è in cima al file: elenco
degli ingredienti (`INGREDIENTS_LIST`), tipo di lievito, tipo di ricetta (`TIPO_RICETTA`),
`BIGA_LIST`, e un oggetto `Parametri(...)` con temperature, W, orari, staglio, misure (`τ`,
temperature iniziali) e limiti. Con `TIPO_RICETTA = "biga"` stampa solo gli ingredienti.

`pizza-biga.py` è lo script originale con la biga e il modello semplice (puntata e appretto fissi,
nessuna temperatura dell'impasto). Resta come riferimento finché la biga non è integrata.

## 7. Dati salvati

I dati stanno in `%APPDATA%\pizza_recipes\` (su altri sistemi `~/.config/pizza_recipes/`).

- `stato.json`: contiene solo il puntatore alla prova corrente (`{"corrente": "<id>"}`).
- `prove/<id>.json`: una prova per file, con `id`, `creata` (data e ora ISO), `nota`, `versione`
  (del programma che l'ha salvata per ultima, utile se il modello cambia), `vars` (tutti i campi
  del modulo, comprese date, costanti ed esito) e `misure`.

```
misure = {
  "prima":    [ {"g": "1", "h": "16", "m": "30", "temp": "24", "vol": "0,85", "aria": "22"}, ... ],
  "ingresso": {"g": "1", "h": "18", "m": "20"} | null,
  "frigo":    [ ... ],
  "dopo":     [ ... ]
}
```

`g` è il giorno (1 = giorno dell'impasto), `h:m` l'ora; temperatura, volume e aria sono
facoltativi. La prova si salva a ogni calcolo, a ogni modifica delle misure e alla chiusura.
Un file di stato rovinato o con valori non ammessi viene ignorato. Le prove salvate con una
versione precedente (con i giorni totali al posto delle date, o senza costanti) si aprono con
date e valori predefiniti ricavati dai dati salvati.

## 8. Struttura del codice

```
pizza.py                       versione da riga di comando
pizza-biga.py                  script originale con la biga (modello semplice)
gui.py                         finestra principale, menu, calcolo e log
utils/                         logica, senza interfaccia
  ingredienti.py               parte 1: percentuali -> grammi (diretto e biga)
  modello_fisico.py            costanti, Q10, simulazione delle fasi e andamento nel tempo
  pianificazione.py            parte 2: calendario, maturazione, errori, analisi di incertezza
  calcoli_tempo.py             calendario e formato degli orari
  misure.py                    T iniziale, T all'ingresso, τ, profili dell'aria, volume
  esito.py                     perdita di cottura, volume specifico del cotto e punteggi
  versione.py                  versione del programma (unica fonte)
gui_utils/                     componenti dell'interfaccia, un file per compito
  campi.py                     costruzione e lettura dei campi
  calendario.py                calendario a comparsa e selettore di data e ora
  misure_ui.py                 pannello delle misure
  dialoghi.py                  limiti orari, costanti del modello, esito
  archivio.py                  salvataggio delle prove in %APPDATA%
  storico.py                   finestra delle prove con dettagli e grafico
  elenco_prove.py              elenco, ordinamento ed eliminazione delle prove
  barra_ingredienti.py         barra colorata delle quantità
  timeline.py                  fasi e frecce sugli eventi
  grafico_andamento.py         temperatura, volume, lievitazione e maturazione nel tempo
  grafico_temperature.py       punti misurati e curve di τ (usato nello storico)
  aiuti.py                     testi dei suggerimenti
  tooltip.py                   suggerimenti al passaggio del mouse
  icona.py                     icona della finestra, disegnata in codice
```

Le funzioni di `utils` non stampano e non chiudono il programma: restituiscono dati e testo,
usati sia dalla riga di comando sia dall'interfaccia. Tutto il codice ha docstring.

## 9. Affidabilità e limiti

**Cosa è stato verificato.** Con `τ = 0`, nessuna misura e le costanti predefinite, `pizza.py` dà
lo stesso risultato del modello semplice originale: è un controllo di regressione del codice, non
una validazione del modello. Su dati sintetici la stima di `τ` recupera il valore vero (3,00 h con
rumore di ±0,3 °C, valori tra 2,7 e 3,3 h su 200 prove) e la regressione del volume recupera
`a` e `b` (0,850 L e 0,0401 L/h-eq su 0,85 e 0,040). I controlli sono stati eseguiti con script
esterni al repository: non c'è ancora una suite di test automatici (vedi le idee).

**Cosa il modello è e non è.**

- Le **costanti sono stime**: i Q10 non hanno una fonte verificata in questo progetto; gli
  obiettivi e `Y_rif` sono convenzioni. Il log mostra l'incertezza, non la elimina.
- Il target di maturazione per W è una **regola pratica**, non validata su dati.
- La maturazione è un indice di tempo e temperatura: nessuna misura la vede direttamente.
- Il modello ragiona sul gas prodotto, non sul volume: in frigo parte della CO₂ resta disciolta
  e il volume è in ritardo. Il confronto con il volume è sulla forma, non sui valori.
- **Non tengono conto**: sale, idratazione, tipo di farina (enzimi, amido danneggiato),
  zuccheri, pH, crescita delle cellule di lievito, latenza iniziale, tenuta della rete
  (se non attraverso il picco di volume misurato), malto e olio.
- Il raffreddamento reale non è un'esponenziale perfetta (bordo e cuore differiscono); il
  modello usa un solo `τ` per oggetto.
- Le prove dell'utente non vengono usate per adattare nessun parametro: gli esiti servono solo
  a confrontare le prove.

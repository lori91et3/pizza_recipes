# Specifiche del modello di fermentazione (versione estesa)

Documento di progetto per estendere `utils/modello_fisico.py` e `pizza.py`.
Stato: i passi A, B e C del piano (sezione 5) sono implementati; i passi D-G no.

L'analisi dei fattori che determinano tempi e qualità, da cui derivano le sezioni 2.0, 5 e 7, è in [ANALISI_FATTORI.md](ANALISI_FATTORI.md). Le valutazioni sono teoriche e non usano risultati di infornate.

Parametri di `pizza.py` collegati al modello esteso:

| Variabile | Default | Significato |
|---|---|---|
| `TIPO_LIEVITO` | `"fresco"` | Tipo a cui si riferisce `YEAST_PERCENTAGE` |
| `STAGLIO_PRIMA_FRIGO` | `False` | Staglio dopo il frigo |
| `T_IMPASTO_INIZIALE` | `None` | Temperatura misurata a fine impastatura, all'inizio della puntata (`None` = temperatura ambiente) |
| `T_IMPASTO_PRE_FRIGO` | `None` | Temperatura misurata subito prima del frigo; se data sostituisce quella prevista dal modello (`None` = prevista) |
| `TAU_BLOCCO_H`, `TAU_PALLINE_H` | `0.0` | Costanti di tempo misurate (0 = cambio di temperatura istantaneo, come il modello semplice) |

Con `TAU_*` a 0, lievito pari a `Y_RIF` e le due temperature a `None` il risultato coincide con quello del modello semplice precedente. È un controllo di regressione del codice, non una validazione del modello.

## 1. Modello semplice originario (punto di partenza) e suoi limiti

La versione precedente ai passi A e B usava solo `TEMP_AMB` e `TEMP_FRIGO` e due costanti Q10. Questa sezione descrive quel modello; la tabella dei fattori ancora mancanti dopo A e B è nella sezione 2.0.

- ore-equivalenti = ore reali × Q10^((T − 20) / 10), con Q10 = 2,2 per la lievitazione e 1,5 per la maturazione
- puntata e appretto sono obiettivi fissi (2 e 4 h-eq), convertiti in ore reali con la sola temperatura ambiente
- il frigo è il tempo che rimane tra fine puntata e inizio appretto
- il target di maturazione dipende solo da W (soglie a gradini)

Cosa il modello ignora:

| Ignorato | Effetto reale |
|---|---|
| Dose di lievito | Con più lievito puntata e appretto si accorciano, ma il modello dà le stesse ore |
| Temperatura dell'impasto | L'impasto parte a 22-25 °C e ci mette ore a raffreddarsi in frigo, mentre il modello assume il cambio istantaneo |
| Blocco unico o palline | Le palline si raffreddano molto più in fretta del blocco |
| Sale e idratazione | Cambiano la velocità di lievito ed enzimi |
| Sovra-lievitazione | Nessun controllo: il report non dice se l'impasto rischia di collassare |

## 2. Principio del modello esteso

### 2.0 Struttura: due orologi e un vincolo

Il processo è governato da tre grandezze distinte (dettagli in `ANALISI_FATTORI.md`):

| Grandezza | Guidata da | Nel modello |
|---|---|---|
| Orologio del gas `L` (lievitazione) | Lievito, temperatura, zuccheri, sale, acqua | Sì: dose e temperatura; sale e acqua no |
| Orologio della maturazione `M` | Tempo, temperatura, enzimi della farina, acqua, pH, sale | Sì: solo tempo e temperatura |
| Tenuta della rete (vincolo) | Proteine (W, P/L), idratazione, sale, impastatura; calo con la maturazione | No: solo il limite superiore di `M` per W |

Principi da rispettare quando si estende il modello:

1. Il lievito sposta `L`, non `M` (primo ordine). È la leva che permette di far arrivare i due obiettivi insieme alla stesura.
2. W non è un fattore di velocità: è un indicatore del vincolo di tenuta. Il limite superiore di `M` dipende da W; il limite inferiore è una scelta dell'utente (la tabella attuale per W è il valore di default).
3. Un fattore entra nel codice solo se si può misurare o ricavare senza usare i risultati delle prove. Se non è misurabile ma è teoricamente rilevante, entra come moltiplicatore con valore 1 e si valuta con l'analisi di sensibilità (passo C), non con un coefficiente inventato.
4. Sale: la variabile giusta è la concentrazione nell'acqua (`SALT_PERCENTAGE / WATER_PERCENTAGE`), non il sale sulla farina. L'idratazione agisce quindi anche diluendo il sale.

Fattori noti ma non nel modello (sale, idratazione, enzimi della farina, pH, crescita del lievito, latenza, tenuta, prefermento): elenco e valutazione in `ANALISI_FATTORI.md`, sezioni 5-7.

### 2.0.1 Velocità

Ogni fase ha una velocità, prodotto di fattori indipendenti, che si integra nel tempo usando la temperatura reale dell'impasto, non quella dell'ambiente.

```
T_impasto(t)  →  velocità_lievitazione(t), velocità_maturazione(t)  →  integrale nel tempo
```

### 2.1 Temperatura dell'impasto

Temperatura iniziale (formula del "desired dough temperature", impasto con 3 fattori):

```
T_acqua = 3 × T_obiettivo − (T_farina + T_ambiente + T_attrito)
T_attrito = T_obiettivo − (T_farina + T_ambiente + T_acqua) / 3     (si ricava da una misura)
```

Poi l'impasto tende alla temperatura dell'ambiente in cui si trova (raffreddamento di Newton):

```
T(t) = T_env + (T0 − T_env) · exp(−t / τ)
```

`τ` è la costante di tempo e dipende da massa, forma e contenitore. Si usano due valori:
`τ_blocco` (impasto unico: puntata e frigo, se lo staglio è dopo il frigo) e `τ_palline` (appretto, e frigo se `STAGLIO_PRIMA_FRIGO = True`). L'appretto si fa sempre sulle palline, quindi `τ_palline` serve in ogni caso.

Si calcola con passi di 1 minuto: a ogni passo si aggiorna T con l'ambiente della fase corrente (ambiente, frigo, ambiente). Se hai misurato la temperatura all'ingresso in frigo, il modello parte da quella al posto della previsione.

### 2.2 Lievitazione

```
r_liev(t) = (Y / Y_rif) · g(T(t)) · s_sale
L = ∫ r_liev dt          (in "ore di lievitazione di riferimento")
```

- `Y / Y_rif`: dose di lievito rispetto a quella di riferimento. `Y_rif` (oggi 0,21% di lievito fresco sulla farina) è una convenzione arbitraria che fissa a quale dose corrispondono gli obiettivi di puntata e appretto, non una misura né un dato di letteratura (vedi 6). Per i selettori vedi 2.4.
- `g(T)`: curva della temperatura. Il Q10 semplice vale solo tra circa 4 e 30 °C. Per temperature più alte serve una curva con massimo (attorno a 30-35 °C) e calo oltre. Per ora si può tenere il Q10 = 2,2 nel range d'uso.
- `s_sale`: fattore di inibizione del sale (da calibrare, vedi 5).
- La proporzionalità con la dose è un'approssimazione: vale se le cellule non crescono. Con crescita `N(t) = N₀·e^{μt}` il gas cumulato è `∝ N₀(e^{μt}−1)/μ`: per tempi lunghi e dosi basse raddoppiare il lievito accorcia di circa `ln2/μ`, non della metà. `μ` dipende dalla temperatura ed è molto piccolo in frigo. Se si implementa, `μ = 0` di default deve dare il modello lineare. A dosi alte la risposta può anche saturare, con cause diverse (substrato, CO₂). Entrambi gli effetti vanno misurati, non assunti.
- `s_sale` dipende dalla concentrazione nell'acqua (`SALT_PERCENTAGE / WATER_PERCENTAGE`) e va definito come fattore moltiplicativo con valore 1 alla concentrazione di riferimento; la forma e il coefficiente non sono noti (vedi sezione 6).

Le fasi non hanno più durata fissa:
- la puntata finisce quando L raggiunge `L_puntata`
- l'appretto dura finché L arriva a `L_appretto` prima della stesura
- il frigo è il tempo residuo, come ora

Sovra-lievitazione: il report mostra `L_totale` ripartita in puntata, frigo e appretto. Non c'è un limite oggettivo. Con più lievito la quota in frigo cresce in proporzione, ma la soglia di collasso dipende da farina, idratazione e contenitore e non si può calibrare senza misure del volume. Il numero serve per confronti relativi tra prove, non come soglia.

### 2.4 Selettori di configurazione

| Selettore | Valori | Default | Effetto |
|---|---|---|---|
| `TIPO_LIEVITO` | `"fresco"`, `"secco"` | `"fresco"` | `YEAST_PERCENTAGE` si riferisce al tipo scelto. Per il confronto con `Y_rif` (dose di fresco) il modello converte in fresco equivalente: secco × 3 (indicativo, tra 2,5 e 3 a seconda del tipo). Cambiando tipo va cambiata anche la percentuale. |
| `STAGLIO_PRIMA_FRIGO` | `True`, `False` | `False` (staglio dopo il frigo) | Sceglie se in frigo si usa `τ_blocco` (default) o `τ_palline`, e le etichette del calendario. |

### 2.3 Maturazione

```
r_matur(t) = h(T(t)) · a_farina · f_idratazione · s_sale_enz
M = ∫ r_matur dt
```

- `h(T) = Q10_MATUR^((T − 20) / 10)`, come oggi. La maturazione è la somma di processi con dipendenze diverse da T (amilasi, proteasi, acidificazione), quindi un solo Q10 è una stima grezza.
- `a_farina`: attività enzimatica della farina (non nota dall'etichetta, valore 1 di default). Indizi nella scheda tecnica: numero di caduta (amilasi), amido danneggiato, estrazione. Nessun valore numerico finché non esiste una relazione verificata.
- `f_idratazione`: più acqua rende gli enzimi più attivi (direzione sicura, grandezza ignota).
- Il lievito non entra in `r_matur` (primo ordine). Eccezioni, trascurate: degradazione dei fruttani; indebolimento della rete a dosi alte e tempi molto lunghi.
- Il target di maturazione ha due limiti con significati diversi: il **massimo** dipende da W (tenuta della rete: si usa la tabella a gradini attuale, con range del produttore e intersezione già implementati); il **minimo** è una scelta dell'utente, con default dalla stessa tabella.

La maturazione resta una stima: il target è una regola empirica, non un dato misurato (vedi 6).

## 3. Parametri necessari

| Parametro | Simbolo | Fonte |
|---|---|---|
| Temperature di acqua, farina, ambiente, frigo | `T_acqua`, ... | Misura con termometro |
| Temperatura dell'impasto a fine impastatura | `T0` | Misura con sonda |
| Temperatura dell'impasto subito prima del frigo | `T_in` | Misura con sonda |
| Attrito dell'impasto | `T_attrito` | Ricavato da `T0` |
| Costante di tempo del blocco | `τ_blocco` | Misura: 2 punti di temperatura al cuore in frigo (vedi 4) |
| Costante di tempo delle palline | `τ_palline` | Come sopra, con le palline in frigo; vale anche per il riscaldamento durante l'appretto |
| Dose di lievito di riferimento (fresco) | `Y_rif` | Convenzione arbitraria, non misurata (vedi 6) |
| Obiettivi di lievitazione di puntata e appretto | `L_puntata`, `L_appretto` | Convenzioni impostabili da menu: 2 e 4 h-eq a 20 °C alla dose `Y_rif` |
| Q10 di lievitazione e maturazione | `Q10_LIEV`, `Q10_MATUR` | Stime con intervallo di incertezza, impostabili da menu; non verificate (vedi 6) |
| Inibizione del sale | `s_sale` | Prove controllate |
| Attività enzimatica e idratazione | `a_farina`, `f_idratazione` | Prove controllate |
| W (anche come range) e P/L | `FLOUR_W` | Etichetta della farina |

## 4. Procedura di calibrazione

Misure con sonda al cuore dell'impasto, sempre nello stesso punto, con l'orario di ciascuna.

Nella GUI le misure si inseriscono come elenco di punti (giorno, ora, temperatura) con il pulsante `+`, prima del frigo e in frigo, più il pulsante "Ho messo in frigo" che registra l'ora di ingresso. Le costanti `τ` non si inseriscono: le calcola `utils/misure.py` (vedi sotto). `pizza.py` da riga di comando continua ad accettare `T_IMPASTO_*` e `TAU_*` direttamente.

1. **Fine impastatura (inizio puntata):** misura `T0` e annota le temperature di acqua, farina e ambiente. Serve a calibrare `T_attrito`. Il primo punto prima del frigo è usato come `T0`; se è più di 20 minuti dopo l'orario dell'impasto il report avvisa che `T0` può essere sottostimata.
2. **Subito prima del frigo (fine puntata):** misura `T_in`. È la temperatura da cui parte il raffreddamento in frigo, quindi il modello la usa al posto della previsione: l'ultimo punto prima del frigo è usato come `T_in`. Con un solo punto, è `T0` se è più vicino all'impasto e `T_in` se è più vicino all'ingresso in frigo. Con due o più punti prima del frigo si ricava anche una `τ` in ambiente, ma solo come confronto: il modello usa una sola `τ` per oggetto.
3. **In frigo:** dopo l'ingresso aggiungi punti a distanze diverse (per esempio dopo 1, 3 e 6 h). `τ` si ricava con una regressione lineare di `ln|T − T_env|` contro il tempo su tutti i punti (da 2 in su), con `T_env` temperatura del frigo; con due punti coincide con la formula `τ = −Δt / ln((T₂ − T_env) / (T₁ − T_env))`. Si usano il punto all'ingresso (l'ultima misura pre-frigo, se è entro 15 minuti dall'ingresso) e i punti in frigo. Sono scartati i punti a meno di 0,5 °C dalla temperatura del frigo, e `τ` non viene calcolata se il calo tra primo e ultimo punto è sotto 1,5 °C (il rumore della sonda dominerebbe). Il report dà lo scarto medio tra misure e curva e i `τ` delle coppie consecutive: se sono molto diversi (rapporto oltre 1,5) o lo scarto supera 1 °C, il raffreddamento non è un'esponenziale semplice. Con spunta "Staglio prima del frigo" la `τ` calcolata è assegnata alle palline, altrimenti al blocco. L'altra `τ` resta 0 (non misurata), salvo il caso della lista "Fuori frigo" descritto qui sotto. Nell'appretto si assume che il riscaldamento delle palline abbia la stessa costante di tempo del raffreddamento. Su dati sintetici con `τ` = 3 h e rumore di ±0,3 °C la stima ha media 3,00 h e valori tra 2,7 e 3,3 h (200 prove).
   **Fuori frigo (appretto):** i punti della terza lista, se la temperatura sale dal freddo verso l'ambiente (almeno 2 punti, variazione di almeno 1,5 °C), danno con la stessa regressione (ambiente come `T_env`) la `τ` di riscaldamento delle palline. Senza staglio prima del frigo è usata come `τ_palline` per l'appretto; con staglio prima del frigo `τ_palline` resta quella ricavata in frigo (il modello ne usa una sola per oggetto) e quella dell'appretto è solo un confronto.
4. **Lievitazione e volume:** la lievitazione non viene calibrata. `Y_rif`, `L_puntata` e `L_appretto` sono convenzioni. Il volume, in litri, si registra negli stessi punti della temperatura (ora, temperatura e volume: ciascuno dei due valori è facoltativo), in tre liste: prima del frigo, in frigo, fuori frigo. Il volume non entra nel calcolo di `τ` né nelle durate. Usi, tutti fisici:
   - **Frazione di gas** `1 − V₀/V` e **volume specifico** (L per kg di impasto), per confrontare prove diverse. Assumono che il primo volume sia dell'impasto senza gas.
   - **Confronto con la lievitazione del modello:** regressione lineare `V ≈ a + b·L(t)` sui punti nel periodo simulato (almeno 3 punti, con una variazione di `L` di almeno 0,5 h-eq). `a` è il volume dell'impasto senza gas (da cui la densità implicita, massa/`a`), `b` i litri di gas per h-eq. Lo scarto e R² dicono se la *forma* temporale prevista dal modello regge; sotto R² 0,8 il report avvisa. Non viene adattato nessun parametro del modello: `a` e `b` servono solo al confronto, e il grafico "Andamento" mostra la curva adattata. Su dati sintetici con `a` = 0,85 L, `b` = 0,040 L/h-eq e rumore di ±0,01 L la regressione recupera 0,850 e 0,0401 (R² 0,999).
   - **Misure future** (sezione 7): stima di `Q10_LIEV` e della dipendenza dalla dose dal tempo per raggiungere lo stesso aumento di volume.
   Il volume resta poco affidabile come misura assoluta del gas: parte della CO₂ resta disciolta, soprattutto al freddo, e può scappare dalla rete. Il modello serve per confronti relativi (più o meno lievito, temperature diverse), non per prevedere in assoluto quanto lieviterà.
5. **Registro delle prove:** ogni giorno di lavoro è una prova salvata in `%APPDATA%\pizza_recipes\prove\<id>.json` con ricetta e parametri (tutti i campi), misure di temperatura e una nota libera. "Nuova prova" chiude la corrente (resta nello storico) e ne inizia una con le stesse impostazioni ma senza misure. Lo storico mostra le prove passate con misure, `τ` stimata e grafico, e permette di riaprirle o eliminarle. Per ora il registro non contiene punteggi sensoriali né confronta le prove tra loro: nessun parametro viene adattato sui risultati delle prove.
6. **Temperatura dell'aria per punto:** ogni punto ha anche la temperatura dell'aria attorno all'impasto (della stanza prima e fuori dal frigo, del frigo in frigo). Se ci sono punti in una fase, il modello usa per quella fase la temperatura dell'aria interpolata linearmente tra i punti, costante prima del primo e dopo l'ultimo, al posto della temperatura fissa del modulo; senza punti in una fase resta quella fissa. Il log indica "T amb = misurata" e il grafico "Andamento" mostra i punti (rombi grigi). Con la temperatura costante il risultato coincide con quello senza profilo. Effetto: con Q10 ≈ 2, una variazione di 3 °C cambia la velocità del 25-30%, quindi pesa più di molti fattori discussi in `ANALISI_FATTORI.md`.
7. **Esito della prova** (menu Prova): misure oggettive sul pezzo cotto, peso (g) e volume (mL, per spostamento di semi o riso), danno il volume specifico (mL/g), una misura standard della leggerezza e dell'alveolatura. Il collasso si legge anche dalle misure di volume: calo dopo il picco (avviso oltre il 3%). I punteggi da 1 a 9 per alveolatura, consistenza, sapore e digeribilità sono **soggettivi**: servono per confrontare le prove, non per misurare; per confronti affidabili serve l'assaggio alla cieca, a parità di condizioni e ripetuto. La digeribilità a casa non si può misurare. Nessun parametro viene adattato sugli esiti.

Si calibrano solo grandezze fisiche misurabili (`T0`, `T_in`, `τ`). Gli altri parametri restano ai valori di letteratura o a convenzioni dichiarate, finché non esistono prove controllate (una sola variabile cambiata per volta).

## 5. Piano di implementazione

| Passo | Contenuto | Richiede misure |
|---|---|---|
| A (fatto) | Lievito proporzionale (`Y / Y_rif`), durate di puntata e appretto da `L_puntata` e `L_appretto`, ripartizione della lievitazione nel report | No |
| B (fatto) | Temperatura dell'impasto: `T0` e `T_in` misurate, raffreddamento con `τ`, integrazione a passi di 1 minuto; `STAGLIO_PRIMA_FRIGO` sceglie `τ_blocco` o `τ_palline` in frigo | Sì (termometro) |
| C (fatto, in parte) | Intervallo di incertezza: il calcolo è ripetuto agli estremi di `Q10_LIEV` e `Q10_MATUR` (valore usato e intervalli impostabili da menu "Costanti del modello"; predefiniti 2,0-2,5 e 1,3-2,2, ampiezze scelte e non da una fonte) e il log mostra minimo e massimo di durate, lievitazione e maturazione. Mancano ancora l'incertezza su W e temperature e il moltiplicatore generico delle velocità | No |
| C2 (fatto) | Costanti del modello impostabili (obiettivi di puntata e appretto, lievito di riferimento, Q10) con spiegazione nella finestra; per ogni prova si salvano i valori usati. Il volume atteso a fine puntata, inizio appretto e stesura traduce gli obiettivi in litri | No |
| C3 (fatto) | Temperatura dell'aria per punto: profili di temperatura variabili per fase (sezione 4, punto 6) | Sì (termometro) |
| D | Moltiplicatori `f_altri_liev` e `f_altri_matur` (default 1) per sale, idratazione, farina, latenza: nel codice, senza coefficienti inventati | No |
| E | Prefermento (biga): dose totale di lievito, calendario, maturazione già accumulata | No (massa, T e durata sono note) |
| F | Coerenza dei due orologi nel report e dose di lievito a parità di `L_totale` e `M` rispetto a un processo di riferimento scelto dall'utente; minimo di maturazione scelto dall'utente | No |
| G | Sale e idratazione come funzioni calibrate, solo dopo avere dati | Sì (prove controllate) |

Distribuzione nel codice (due parti in sequenza, la seconda usa l'output della prima):
- Parte 1, `utils/ingredienti.py`: `Ricetta` (percentuali) → `calcola_ingredienti` → `Ingredienti` (grammi). Non conosce tempi né temperature.
- Parte 2, `utils/pianificazione.py`: `Ingredienti` + `Parametri` (ambiente, orari, misure, limiti) → `pianifica` → `Piano`; `report_piano` produce il testo. Non stampa e non termina il programma. `sensibilita` ripete il calcolo agli estremi dei Q10 (`Intervalli`) e `report_sensibilita` ne scrive il log.
- `utils/modello_fisico.py`: costanti e funzioni di velocità (lievitazione, maturazione, raffreddamento), simulazione delle fasi. `simula_processo` restituisce anche `serie`: temperatura dell'impasto, lievitazione e maturazione cumulate a passi di 1 minuto, coerenti con i totali per fase (vuota se il frigo risulta negativo). Le costanti sono raccolte in `Costanti` (Q10, obiettivi, lievito di riferimento) e la temperatura dell'aria può essere un profilo misurato nel tempo (`ProfiliAmbiente`, per fase).
- `utils/calcoli_tempo.py`: calendario.
- `pizza.py`: configurazione da riga di comando, chiama parte 1 e parte 2 e stampa.
- `utils/misure.py`: da punti (giorno, ora, temperatura, volume) a `T0`, `T_in`, `τ` (in frigo e in appretto), frazione di gas, volume specifico e regressione del volume sulla lievitazione del modello, con report e avvisi. Senza interfaccia, quindi testabile da solo. Legge anche la temperatura dell'aria per punto (`profilo_aria`), il picco di volume e il volume atteso agli obiettivi.
- `utils/esito.py`: volume specifico del pezzo cotto e punteggi dell'esito, senza interfaccia.
- `gui_utils/`: librerie dell'interfaccia, un file per compito: `campi.py` (costruzione e lettura dei campi), `calendario.py` (calendario a comparsa e selettore di data e ora, in tkinter puro), `tooltip.py`, `aiuti.py` (testi dei suggerimenti), `archivio.py` (prove salvate in `%APPDATA%`), `misure_ui.py` (pannello con tre liste di punti, ognuno con ora, °C e litri, i pulsanti `+` e "Ho messo in frigo": dopo il click mostra solo data e ora dell'ingresso, con "Modifica" per cambiarli o rimuoverli), `dialoghi.py` (finestre dei limiti orari, delle costanti del modello e dell'esito della prova), `storico.py` (finestra delle prove passate), `grafico_temperature.py` (punti misurati e curva di `τ`, usato nello storico), `grafico_andamento.py` (prova corrente, scheda "Andamento": in alto la temperatura dell'impasto, curva del modello e punti misurati; in basso il volume misurato in litri con lievitazione e maturazione previste dal modello e la curva `V = a + b·L` adattata; fasi in sfondo e ingresso in frigo), `barra_ingredienti.py` (barra colorata con le quantità, una per impasto, biga e rinfresco), `timeline.py` (fasi lungo l'asse del tempo, con frecce sugli eventi: impasto, in frigo, fuori frigo, stesura). Il log testuale resta sotto i grafici, va a capo se la finestra è stretta e ha una barra di scorrimento. `icona.py` disegna l'icona della finestra (una pizza) in codice, senza file immagine. Tutto il codice (moduli, classi, funzioni e metodi) ha docstring.
- `gui.py`: interfaccia tkinter con gli stessi parametri; "Calcola" esegue parte 1 e poi parte 2. Percentuali in %, virgola decimale ammessa, campi opzionali vuoti = non misurato. Impasto e stesura si scelgono con un calendario a comparsa (data) e due blocchi per ore e minuti; i giorni totali non si inseriscono ma si deducono dalle due date (da 1 a `GIORNI_MAX` = 7, lo stesso limite dei giorni G1..G7 delle misure; la stesura deve essere dopo l'impasto). Cambiando il giorno dell'impasto la stesura si sposta dello stesso numero di giorni, e "Nuova prova" porta l'impasto a oggi conservando l'intervallo. Le prove salvate prima, con i giorni totali e senza date, ricevono le date: impasto nel giorno della prova, stesura dopo i giorni indicati. La data dell'impasto è anche il giorno 1 delle misure. Barra dei menu: "Prova" (Nuova prova, Esito della prova…, Storico…) e "Impostazioni" (Costanti del modello…, Limiti orari impasto…); il pulsante "Calcola" è nella barra in alto; i limiti non sono nel modulo ma restano nei dati salvati. Suggerimenti al passaggio del mouse su ogni variabile. Spunta "Blocca ingredienti" per disabilitare i campi della ricetta. La prova corrente è salvata a ogni calcolo, a ogni modifica delle misure e alla chiusura; `stato.json` contiene solo il puntatore alla prova corrente (il vecchio formato, con i campi direttamente, viene migrato in una nuova prova). Nel calcolo, `T0`, `T_in` e `τ` ricavate dalle misure sostituiscono i parametri `t_impasto_iniziale`, `t_impasto_pre_frigo`, `tau_blocco_h` e `tau_palline_h`.

Tipo di ricetta (`Ricetta.tipo`): `"diretto"` o `"biga"`. Con la biga la parte 1 calcola anche biga e rinfresco (quota di farina, idratazione e lievito della biga; `lievito` e `acqua` restano i totali). La parte 2 per la biga non è implementata: `pianifica` solleva `NotImplementedError`, la GUI e `pizza.py` mostrano solo gli ingredienti. Il modello della biga (prontezza `BIGA_TARGET`, divisione tra ambiente e frigo, maturazione pesata) è per ora solo in `pizza-biga.py`, con il modello semplice originario.

Il lievito entra nella parte 2 come grammi di lievito sulla farina (`Ingredienti`), non come percentuale: i fattori di sale e idratazione del passo D useranno `sale` e `acqua` della stessa struttura. Con la biga, il passo E dovrà usare `Biga` e `Rinfresco` per il lievito di ciascuna parte.

## 6. Limiti da tenere presenti

- Né la lievitazione né la maturazione vengono misurate direttamente. `Y_rif`, `L_puntata` e `L_appretto` sono convenzioni: non esiste in letteratura un valore oggettivo che dica quale dose di lievito corrisponda a 2 h-eq di puntata. Il valore attuale di `Y_rif` coincide con la dose della ricetta di partenza solo per continuità e può essere cambiato senza che il modello diventi più o meno corretto: cambia solo l'ancora a cui si riferiscono le durate.
- Il target di 24-48 h-eq per W300 (e gli altri) è una regola pratica, non validata su dati.
- `Q10_LIEV = 2,2` e `Q10_MATUR = 1,5` non hanno fonte verificata in questo progetto. I commenti in `modello_fisico.py` li presentavano come "misurati in laboratorio"; ora sono dichiarati stime e il log mostra l'incertezza. I Q10 di reazioni enzimatiche sono spesso attorno a 2 e la differenza 2,2 contro 1,5, da cui dipende l'idea che il frigo rallenti la lievitazione più della maturazione, è piccola rispetto all'incertezza. Questo è il motivo del passo C.
- Il modello ragiona sul gas prodotto, non sul volume: in frigo parte della CO₂ resta disciolta (solubilità maggiore al freddo) e il volume è in ritardo rispetto al gas.
- Non c'è un vincolo di tenuta della rete: la tenuta cala con la maturazione (proteolisi, acidità), quindi gas e maturazione non sono indipendenti rispetto al risultato. Senza una misura non si può definire una soglia.
- Le prove dell'utente non sono usate per calibrare nulla: nessun parametro è dimensionato sui risultati delle infornate.
- Il raffreddamento reale dell'impasto non è un'esponenziale perfetta (bordo e cuore si raffreddano a velocità diverse): ricava `τ` dai punti dopo la prima ora.
- Il modello resta una semplificazione. Non tiene conto di tipo di farina (macinazione, attività enzimatica), pH, acidità, zuccheri, olio o miscele di farine.
- Le funzioni per sale e idratazione non hanno coefficienti affidabili in letteratura per un modello a poche costanti: inserirli senza dati sarebbe inventare numeri.
- Più parametri non significano più accuratezza: sono utili solo se vengono misurati o calibrati.

## 7. Possibili migliorie

Ordinate più o meno per utilità rispetto allo sforzo.

Priorità ricavate da `ANALISI_FATTORI.md`: il passo C è fatto in parte (Q10), come la temperatura dell'aria per punto e gli esiti. Ora conviene usare i volumi e le temperature per verificare le assunzioni (Q10, proporzionalità con la dose, latenza iniziale), poi D, E, F, G. Le voci qui sotto sono il dettaglio di quel piano.

**Uso delle misure**
- Misure fisiche oggettive utili: pH (poco utile per un impasto con solo lievito, dove varia poco in 24-48 h, da verificare; non conviene comprare uno strumento per questo), peso del contenitore chiuso con valvola (la perdita di massa segue la CO₂ che esce; da verificare quanta ne resta disciolta), temperatura al cuore. Non servono per adattare parametri ai risultati.
- Stima di `Q10_LIEV` dai volumi: tempo per raggiungere lo stesso aumento di volume (per esempio +30%) con lo stesso impasto a due temperature note, misurate nel tempo; il rapporto dei tempi è l'inverso del rapporto delle velocità, senza dover conoscere come il volume dipende dal gas. Analogo per la dose di lievito (proporzionalità o effetto più debole a dosi basse). Da usare nelle prime fasi, prima che la rete cominci a cedere, e confrontando solo prove con la stessa farina e idratazione.
- Bilancio termico (massa × calore specifico) per la temperatura dell'acqua, al posto dei pesi uguali: l'idratazione modifica il peso dell'acqua.
- (Fatto, `utils/misure.py` e pannello misure) Calcolo di `τ` dai punti misurati in frigo con controllo di coerenza tra le coppie di punti. Resta da fare: `τ` diversi per raffreddamento e riscaldamento (oggi il modello ne usa uno per oggetto), e un terzo elenco di punti per misurare le palline durante l'appretto.
- Temperatura dell'acqua consigliata per una temperatura obiettivo dell'impasto (formula del "desired dough temperature" della sezione 2.1), con `T_attrito` ricavato dalle misure.
- (In parte fatto, `gui_utils/archivio.py`) Registro delle prove in file strutturati con ricetta, temperature misurate e nota. Mancano i punteggi e il confronto tra prove (per esempio `τ` e `T_in` di più giorni sullo stesso grafico), senza adattare parametri sui punteggi. Fatto anche l'esito della prova (volume specifico del cotto, punteggi soggettivi, collasso).
- Un'ancora oggettiva per `Y_rif`: richiede prove di lievitazione misurabili (volume o altra misura affidabile) a dosi note.

**Fisica del modello**
- Curva di temperatura con massimo per la lievitazione, invece del Q10, per quando l'ambiente supera i 30 °C.
- Dose di lievito non proporzionale: esponente sulla dose (saturazione a dosi alte), da stimare con prove a dosi diverse.
- Sale e idratazione (passo C), con coefficienti calibrati e non presi da letteratura generica.
- Target di maturazione continuo in W, al posto dei gradini a 240, 280, 320 e 360.
- `τ` diversi per raffreddamento e riscaldamento, per contenitore e per frigo ventilato o no.
- (Fatto per le fasi misurate: temperatura dell'aria per punto, sezione 4 punto 6.) Resta da fare un profilo previsto per il futuro (per esempio più fredda di notte) quando non ci sono ancora misure, e il frigo che si scalda quando lo si apre.
- Momento dello staglio come parametro continuo (per esempio a un certo numero di ore dalla fine del frigo), invece del solo "prima o dopo il frigo".

**Prefermento e uso**
- Integrare la biga di `pizza-biga.py`: il lievito del prefermento entra nella dose totale e nel calendario.
- (Fatto per i Q10.) Incertezza anche su W e temperature: calcolare i risultati agli estremi dei range e mostrare un intervallo.
- Riattivare la sezione PROCEDURA (ora commentata) usando i selettori, così il testo cambia con lo staglio prima o dopo il frigo.
- Test automatici: oggi il controllo è l'equivalenza con il modello semplice a `τ = 0`; si può trasformare in un test ripetibile.

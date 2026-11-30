# Specifiche del modello di fermentazione (versione estesa)

Documento di progetto per estendere `utils/modello_fisico.py` e `pizza.py`.
Stato: i passi A e B del piano (sezione 5) sono implementati; il passo C no.

Parametri di `pizza.py` collegati al modello esteso:

| Variabile | Default | Significato |
|---|---|---|
| `TIPO_LIEVITO` | `"fresco"` | Tipo a cui si riferisce `YEAST_PERCENTAGE` |
| `STAGLIO_PRIMA_FRIGO` | `False` | Staglio dopo il frigo |
| `T_IMPASTO_INIZIALE` | `None` | Temperatura misurata a fine impastatura, all'inizio della puntata (`None` = temperatura ambiente) |
| `T_IMPASTO_PRE_FRIGO` | `None` | Temperatura misurata subito prima del frigo; se data sostituisce quella prevista dal modello (`None` = prevista) |
| `TAU_BLOCCO_H`, `TAU_PALLINE_H` | `0.0` | Costanti di tempo misurate (0 = cambio di temperatura istantaneo, come il modello semplice) |

Con `TAU_*` a 0, lievito pari a `Y_RIF` e le due temperature a `None` il risultato coincide con quello del modello semplice precedente. È un controllo di regressione del codice, non una validazione del modello.

## 1. Modello attuale e suoi limiti

Oggi il calcolo usa solo `TEMP_AMB` e `TEMP_FRIGO` e due costanti Q10:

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
- La proporzionalità con la dose è approssimata: a dosi alte tende a saturare. Da verificare con prove.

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

- `h(T) = Q10_MATUR^((T − 20) / 10)`, come oggi.
- `a_farina`: attività enzimatica della farina (non nota dall'etichetta, valore 1 di default).
- `f_idratazione`: più acqua rende gli enzimi più attivi (da calibrare).
- Il target di maturazione dipende da W (come oggi, con range del produttore e intersezione già implementati).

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
| Obiettivi di lievitazione di puntata e appretto | `L_puntata`, `L_appretto` | Convenzioni: 2 e 4 h-eq a 20 °C alla dose `Y_rif` |
| Q10 di lievitazione e maturazione | `Q10_LIEV`, `Q10_MATUR` | Già nel modello (letteratura) |
| Inibizione del sale | `s_sale` | Prove controllate |
| Attività enzimatica e idratazione | `a_farina`, `f_idratazione` | Prove controllate |
| W (anche come range) e P/L | `FLOUR_W` | Etichetta della farina |

## 4. Procedura di calibrazione

Misure con sonda al cuore dell'impasto, sempre nello stesso punto, con l'orario di ciascuna.

1. **Fine impastatura (inizio puntata):** misura `T0` e annota le temperature di acqua, farina e ambiente. Serve a calibrare `T_attrito`.
2. **Subito prima del frigo (fine puntata):** misura `T_in`. È la temperatura da cui parte il raffreddamento in frigo, quindi il modello la usa al posto della previsione. Con `T0`, `T_in`, il tempo trascorso e la temperatura ambiente si ricava anche la costante di tempo in ambiente, con la stessa formula del punto 3.
3. **In frigo:** dopo l'ingresso misura altre due volte (per esempio dopo 1 h e dopo 3 h). Con la temperatura del frigo `T_env`, ogni coppia di punti dà `τ = −Δt / ln((T₂ − T_env) / (T₁ − T_env))`. Con `T_in` come primo punto hai tre punti: se i valori di `τ` ricavati dalle due coppie sono molto diversi, il raffreddamento non è un'esponenziale semplice. `τ_blocco` si misura sull'impasto intero. `τ_palline` si misura allo stesso modo con le palline in frigo (serve in ogni caso per l'appretto, dove si assume che il riscaldamento abbia la stessa costante di tempo del raffreddamento).
4. **Lievitazione:** non viene calibrata. Il volume non si misura (poco affidabile in una terrina) e `Y_rif`, `L_puntata` e `L_appretto` sono convenzioni. Il modello serve per confronti relativi (più o meno lievito, temperature diverse), non per prevedere in assoluto quanto lieviterà.
5. **Registro delle prove:** per ogni infornata annota gli ingredienti, le temperature misurate, i tempi e, se vuoi, un punteggio sensoriale. Serve per confrontare le prove tra loro: nessun parametro viene adattato sui risultati delle prove.

Si calibrano solo grandezze fisiche misurabili (`T0`, `T_in`, `τ`). Gli altri parametri restano ai valori di letteratura o a convenzioni dichiarate, finché non esistono prove controllate (una sola variabile cambiata per volta).

## 5. Piano di implementazione

| Passo | Contenuto | Richiede misure |
|---|---|---|
| A (fatto) | Lievito proporzionale (`Y / Y_rif`), durate di puntata e appretto da `L_puntata` e `L_appretto`, ripartizione della lievitazione nel report | No |
| B (fatto) | Temperatura dell'impasto: `T0` e `T_in` misurate, raffreddamento con `τ`, integrazione a passi di 1 minuto; `STAGLIO_PRIMA_FRIGO` sceglie `τ_blocco` o `τ_palline` in frigo | Sì (termometro) |
| C | Sale e idratazione come fattori correttivi, solo dopo avere dati | Sì (prove controllate) |

Distribuzione nel codice:
- `utils/modello_fisico.py`: costanti e funzioni di velocità (lievitazione, maturazione, raffreddamento).
- `utils/calcoli_tempo.py`: calendario e integrazione nel tempo delle fasi.
- `pizza.py`: configurazione e report.

## 6. Limiti da tenere presenti

- Né la lievitazione né la maturazione vengono misurate direttamente. `Y_rif`, `L_puntata` e `L_appretto` sono convenzioni: non esiste in letteratura un valore oggettivo che dica quale dose di lievito corrisponda a 2 h-eq di puntata. Il valore attuale di `Y_rif` coincide con la dose della ricetta di partenza solo per continuità e può essere cambiato senza che il modello diventi più o meno corretto: cambia solo l'ancora a cui si riferiscono le durate.
- Il target di 24-48 h-eq per W300 (e gli altri) è una regola pratica, non validata su dati.
- Le prove dell'utente non sono usate per calibrare nulla: nessun parametro è dimensionato sui risultati delle infornate.
- Il raffreddamento reale dell'impasto non è un'esponenziale perfetta (bordo e cuore si raffreddano a velocità diverse): ricava `τ` dai punti dopo la prima ora.
- Il modello resta una semplificazione. Non tiene conto di tipo di farina (macinazione, attività enzimatica), pH, acidità, zuccheri, olio o miscele di farine.
- Le funzioni per sale e idratazione non hanno coefficienti affidabili in letteratura per un modello a poche costanti: inserirli senza dati sarebbe inventare numeri.
- Più parametri non significano più accuratezza: sono utili solo se vengono misurati o calibrati.

## 7. Possibili migliorie

Ordinate più o meno per utilità rispetto allo sforzo.

**Uso delle misure**
- Funzione o script che calcola `τ` dai punti misurati in frigo (formula in sezione 4) e controlla la coerenza tra le coppie di punti (inclusa `T_in`), invece di farlo a mano.
- Temperatura dell'acqua consigliata per una temperatura obiettivo dell'impasto (formula del "desired dough temperature" della sezione 2.1), con `T_attrito` ricavato dalle misure.
- Registro delle prove in un file strutturato (data, ingredienti, temperature misurate, punteggi) che il codice legge per confrontare le prove tra loro, senza adattare parametri sui punteggi.
- Un'ancora oggettiva per `Y_rif`: richiede prove di lievitazione misurabili (volume o altra misura affidabile) a dosi note.

**Fisica del modello**
- Curva di temperatura con massimo per la lievitazione, invece del Q10, per quando l'ambiente supera i 30 °C.
- Dose di lievito non proporzionale: esponente sulla dose (saturazione a dosi alte), da stimare con prove a dosi diverse.
- Sale e idratazione (passo C), con coefficienti calibrati e non presi da letteratura generica.
- Target di maturazione continuo in W, al posto dei gradini a 240, 280, 320 e 360.
- `τ` diversi per raffreddamento e riscaldamento, per contenitore e per frigo ventilato o no.
- Profilo di temperatura ambiente nel giorno (per esempio più fredda di notte) e frigo che si scalda quando lo si apre.
- Momento dello staglio come parametro continuo (per esempio a un certo numero di ore dalla fine del frigo), invece del solo "prima o dopo il frigo".

**Prefermento e uso**
- Integrare la biga di `pizza-biga.py`: il lievito del prefermento entra nella dose totale e nel calendario.
- Incertezza: calcolare i risultati agli estremi dei range di temperatura e di W e mostrare un intervallo, non un solo numero.
- Riattivare la sezione PROCEDURA (ora commentata) usando i selettori, così il testo cambia con lo staglio prima o dopo il frigo.
- Test automatici: oggi il controllo è l'equivalenza con il modello semplice a `τ = 0`; si può trasformare in un test ripetibile.

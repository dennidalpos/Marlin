# FLSUN Q5 — Quick config

Guida breve per ritarare la Q5. Tutto quello che serve è nel menu **Funzioni Q5** (menu principale, visibile solo a stampante ferma). Le altre voci di calibrazione standard di Marlin sono nascoste, così non ci si confonde.

## Prima di tutto

- **Sonda:** per *Calibrazione rapida*, *Calibrazione completa*, *Solo delta* e *Solo mesh* aggancia la sonda **prima** di confermare.
- **Piano:** ogni voce scalda il piano a 60 °C. L'ugello resta freddo e pulito.
- **Durante le misure** il menu mostra *Regola* / *Arresta stampa*: è normale, aspetta la fine.
- **Se una misura fallisce** compaiono *Sondaggio fallito: annullato* e tre bip: non viene salvato niente. Controlla la sonda e riprova.
- **Dopo un aggiornamento del firmware** controlla che la stampante ricordi ancora la sua taratura (vedi in fondo).

## Quale voce usare

| Situazione | Voce |
| --- | --- |
| Controllo periodico, stampe che partono male | **Calibrazione rapida** (circa 3 minuti) |
| Prima installazione, stampante smontata o piano cambiato | **Calibrazione completa** (circa 20 minuti) |
| Solo il primo layer (troppo schiacciato o staccato) | **Altezza ugello** |
| Solo la geometria | **Solo delta**, poi **Altezza ugello** |
| Solo il piano (vetro nuovo o deformato) | **Solo mesh** |

## Calibrazione rapida o completa

1. Aggancia la sonda.
2. *Funzioni Q5 → Calibrazione rapida* (o *completa*) → conferma.
3. Aspetta: la stampante misura e salva da sola.
4. Si ferma in alto e compare **Togli la sonda**: toglila e tocca *Continua*. L'ugello scende sul piano.
5. Continua con la **prova della carta**.

## Prova della carta (altezza ugello)

Ci arrivi dal punto 5 qui sopra, oppure da **Funzioni Q5 → Altezza ugello** (scalda il piano, si ferma in alto con *Togli la sonda*, poi scende sul piano).

1. Metti un foglio di carta normale tra ugello e piano.
2. Quando l'ugello è sul piano si apre da sola la schermata con i tasti **−** e **+** (a mano: *Funzioni Q5 → Regola altezza ugello*).
   - **−** abbassa l'ugello, **+** lo alza (ogni tocco circa 0,01 mm).
   - Muovi la carta mentre regoli: deve **frenare leggermente**, senza strapparsi.
3. Tocca *Indietro*: compare **Salva altezza ugello?**
   - **Sì** salva, l'ugello sale e il piano si spegne.
   - **No** esce senza salvare.
   - Se sei entrato dal menu, invece, *Indietro* torna al menu: scegli tu *Salva altezza ugello*.

Il primo layer si può correggere anche durante la stampa, da *Regola*, poi *Salva altezza ugello* a stampa finita.

**Non sbloccare i motori prima di salvare:** il salvataggio riesce, ma l'ugello non sale (*Home XYZ prima*).

## Altre voci

- **Sblocca motori:** i motori si rilassano e l'effettore può scendere: sostienilo. Si ribloccano con l'homing.
- **Calibra touch** (solo Color UI): tocca in ordine le 4 crocette. Se il touch è troppo sbagliato per arrivare alla voce, tieni premuto 2-3 secondi un punto vuoto della schermata principale.

## Dopo un aggiornamento del firmware

Collega la stampante a Pronterface o OctoPrint e invia `M503`. Se `M851` non è più il tuo valore o la mesh risulta spenta, invia:

`G29 L0`, `M420 S1`, `M851 Z<tuo valore>`, `M500`

Oppure rifai la **Calibrazione rapida** con la prova della carta.

Se è stato inviato `M502` (impostazioni di fabbrica), ricalibra anche il touch: *Funzioni Q5 → Calibra touch* oppure `M995`.

## Tarature per una stampa ottimale

Vanno fatte **in quest'ordine**: ognuna parte dal risultato della precedente. Se ne cambi una, rifai quelle che vengono dopo. I comandi `M…` si inviano da Pronterface o OctoPrint; dopo ogni valore nuovo invia `M500` per salvarlo.

| # | Taratura | Cosa corregge | Dove | Quando |
| --- | --- | --- | --- | --- |
| 1 | Controlli meccanici | giochi, cinghie, giunti | a mano | prima di tutto, poi ogni tanto |
| 2 | PID ugello e piano | temperatura che oscilla | `M303` | una volta; se cambi hotend, termistore, resistenza o ventola |
| 3 | Passi estrusore (E-steps) | quanto filamento entra davvero | `M92 E` | una volta; se cambi estrusore |
| 4 | Geometria delta (G33) | errori della macchina: altezza, torri, raggio | *Solo delta* o *Calibrazione completa* | dopo interventi meccanici o al piano |
| 5 | Mesh del piano (G29) | avvallamenti e bombature del piano | *Solo mesh* o *Calibrazione completa* | piano nuovo o deformato; ogni tanto |
| 6 | Altezza ugello | distanza del primo layer | prova della carta | dopo ogni calibrazione; cambio ugello |
| 7 | Primo layer di prova | conferma dell'altezza ugello | stampa di prova | dopo la 6 |
| 8 | Flusso | differenze tra filamenti | slicer | per ogni filamento |
| 9 | Temperatura | adesione e qualità degli strati | slicer (torre) | per ogni filamento |
| 10 | Retrazione | fili tra le parti | slicer (torre) | per ogni filamento |
| 11 | Linear Advance | angoli gonfi, linee che si assottigliano | `M900 K` | per ogni filamento |

### 1. Controlli meccanici

Cinghie tese allo stesso modo sulle tre torri, carrelli senza gioco, giunti a sfera puliti e liberi, piano fissato bene, ugello pulito. Nessuna taratura software compensa un gioco meccanico.

### 2. PID (temperatura stabile)

Insegna al firmware a tenere la temperatura ferma, senza oscillazioni che rendono irregolare l'estrusione.

- Ugello: `M303 E0 S210 C8 U1` (ventola del pezzo accesa come in stampa).
- Piano: `M303 E-1 S60 C8 U1`.
- Poi `M500`. Si trova anche nel menu *Avanzate*.

### 3. Passi estrusore (E-steps)

Verifica che quando il firmware chiede 100 mm di filamento ne entrino davvero 100. Riguarda la **macchina** e vale per tutti i filamenti.

1. Ugello caldo (circa 200 °C), `M83` (estrusione relativa).
2. Segna il filamento 120 mm sopra l'ingresso dell'estrusore.
3. `G1 E100 F100` e aspetta che finisca.
4. Misura quanto manca al segno: filamento estruso = 120 − misura.
5. Nuovo valore = valore attuale (`M503`, riga `M92`, di serie 367) × 100 / filamento estruso.
6. `M92 E<nuovo valore>`, `M500`.

### 4. Geometria delta (G33)

Misura il piano con la sonda e corregge altezza (H), finecorsa delle torri e raggio. È la taratura più importante su una delta: se è sbagliata l'ugello si muove su una "scodella" o una "cupola" e i pezzi escono con misure sbagliate.

### 5. Mesh del piano (G29)

Misura una griglia di punti e salva le irregolarità **del piano**. Nei primi strati il firmware le compensa (il *fade* a 10 mm toglie la correzione salendo).

- **Differenza con G33:** G33 corregge la **macchina**, la mesh corregge il **piano**. Non usare la mesh per nascondere una geometria sbagliata.
- La *Calibrazione rapida* non rifà la mesh: ri-inclina quella salvata con 3 punti.

### 6. Altezza ugello

È la prova della carta descritta sopra. La sonda pende circa 19,7 mm sotto l'ugello, quindi lo zero dell'ugello va trovato a mano (valore `M851 Z`).

Per alzare o abbassare l'ugello cambia **solo** `M851 Z` (è quello che fa il −/+), non anche l'altezza H di `M665`: le due correzioni si sommerebbero.

### 7. Primo layer di prova

Stampa un quadrato sottile di un solo strato, grande quasi quanto il piano.

| Cosa vedi | Significato | Correzione |
| --- | --- | --- |
| Linee tonde e separate, si staccano | ugello alto | − (abbassa) |
| Linee piatte, unite, superficie liscia | giusto | niente |
| Linee trasparenti, creste o graffi | ugello basso | + (alza) |
| Giusto al centro, sbagliato ai bordi | geometria o mesh | *Calibrazione completa* |

Puoi regolare anche durante la stampa da *Regola*, poi *Salva altezza ugello* a stampa finita.

### 8. Flusso (nello slicer)

Compensa le differenze tra un filamento e l'altro (diametro, densità). Stampa un cubo a parete singola, misura lo spessore della parete col calibro e correggi il moltiplicatore di flusso: nuovo = attuale × spessore previsto / spessore misurato.

**Differenza con gli E-steps:** gli E-steps sono della macchina e si fanno una volta; il flusso è del filamento e si fa per ogni bobina nuova.

### 9. Temperatura (nello slicer)

Stampa una torre di temperatura (una sezione ogni 5 °C) e scegli quella con strati ben uniti, ponti puliti e pochi fili.

### 10. Retrazione (nello slicer)

La Q5 ha l'estrusore bowden (tubo lungo): servono retrazioni più lunghe di una stampante ad estrusione diretta. Stampa una torre di retrazione, prima variando la lunghezza, poi la velocità.

**Differenza con Linear Advance:** la retrazione agisce quando l'ugello si sposta **senza** stampare; Linear Advance agisce **mentre** stampa, quando la velocità cambia.

### 11. Linear Advance

Compensa la pressione del filamento nel tubo bowden: senza, gli angoli escono gonfi e le linee si assottigliano in accelerazione. Stampa un test di K (per esempio il generatore di Marlin o quello dello slicer), poi `M900 K<valore>`, `M500`. Dipende anche dal filamento.

Solo nella build **TMC2208 standalone ColorUI**: nella **4xTMC2208** Linear Advance è spento, perché il driver dell'estrusore resta in stealthChop.

### Input shaping

Riduce le onde ripetute sulle pareti dopo spigoli e scritte (*ghosting*). Non è attivo in queste build e a velocità normali sulla Q5 il guadagno è piccolo: serve solo se vuoi stampare veloce.

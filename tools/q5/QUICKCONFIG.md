# FLSUN Q5 — Quick config

Guida breve per ritarare la Q5. Tutto è nel menu **Funzioni Q5** (menu principale, visibile solo a stampante ferma), diviso in due:

- **Tarature automatiche:** procedure guidate e numerate. Partono, si fermano solo quando devi fare qualcosa e arrivano da sole alla fine.
- **Tarature manuali:** una voce per ogni taratura, per correggere i valori a mano e poi salvarli.

Le voci di calibrazione standard di Marlin sono nascoste, così non ci si confonde.

## Prima di tutto

- **Comandi a schermo:** quando serve un tuo intervento compare una schermata *Funzioni Q5* con il messaggio (per esempio *Monta la sonda*) e due tasti: **✓ Continua** e **✗ Annulla**. *Annulla* interrompe la procedura: piano e ugello si spengono e tornano gli ultimi valori salvati (`M501`). Resta quello che la procedura ha già salvato: il PID prima di *Monta la sonda* (flusso 2), geometria e mesh prima dell'ultimo *Togli la sonda* (flussi 1-4).
- **Fermare una procedura in corso:** menu principale → **Interrompi taratura** (in cima). Riscaldamenti e PID si fermano subito, la geometria (`G33`) e la mesh (`G29`) al punto in corso, il test primo layer in circa un secondo, poi l'ugello sale a 50 mm. Anche i 3 punti del *Flusso rapido* si fermano al punto in corso, senza inclinare la mesh. Finisce prima solo un homing, che dura poco. Mentre una procedura è in corso *Funzioni Q5* e *Pausa* sono nascosti, così non se ne avvia un'altra per errore.
- **Fermare una stampa:** menu principale → **Arresta stampa** (la schermata principale non ha l'icona di Stop). In pausa la schermata mostra **Riprendi stampa** e **Arresta stampa** (con conferma); un tocco altrove non fa nulla. Dopo *Arresta stampa* la stampante spegne i riscaldatori e fa un homing XY, anche se stampi via USB: in quel caso controlla che anche il programma sul PC si sia fermato. Dopo 45 secondi l'ugello si spegne e il primo tasto diventa **Riscalda**: toccalo, aspetta la temperatura, poi tocca **Riprendi stampa**. Se togli la SD durante la pausa, la ripresa o un cambio filamento (`M600`), la stampa finisce e i riscaldatori si spengono da soli, al più tardi quando la testa finisce il movimento in corso. Dalla build `152a8b027e`, durante un `M600` la schermata che aspetta il filamento mostra **Continua** e **Arresta stampa**, e *Arresta stampa* c'è anche mentre l'ugello si riscalda. Con la build `38b4be73de` questi tasti non ci sono e un tocco vale come *Continua*: per fermare la stampa invia `M524` da host oppure, se stampi da SD, togli la scheda.
- **Avanzamento:** la riga di stato mostra il passo in corso, per esempio `2/3 Mesh 3 punti`.
- **Sonda:** la procedura chiede da sola quando agganciarla e quando toglierla. Fallo solo quando lo chiede. **Leggi il messaggio prima di toccare Continua:** la stampante non sa se la sonda è montata, e *4 Mesh* (sonda montata) e *5 Altezza ugello* (sonda tolta) sono una sotto l'altra. Le voci che abbassano l'ugello (*5 Altezza ugello*, *9 Test primo layer*, *Tarature manuali → 2* e *4*) si fermano a 25 mm e chiedono ancora **Togli la sonda**: confermare con la sonda montata la schiaccia sul piano. Se il messaggio non è quello che ti aspetti, tocca *Annulla*.
- **Piano:** le misure si fanno con il piano a 60 °C.
- **Se una misura fallisce** compaiono *Sondaggio fallito: annullato* e tre bip: le misure non vengono salvate. Controlla la sonda e riprova.
- **Se un PID fallisce** compare *PID fallito: non salvato*: restano i valori di prima.
- **Dopo un aggiornamento del firmware** controlla che la stampante ricordi ancora la sua taratura (vedi in fondo).

## Tarature automatiche: quale usare

| Situazione | Voce | Durata |
| --- | --- | --- |
| Controllo periodico, stampe che partono male | **1 Flusso rapido** | circa 5 minuti |
| Prima installazione, stampante smontata o piano cambiato | **2 Flusso completo** | circa 35 minuti |
| Solo la geometria | **3 Delta (G33)** (serve una mesh salvata e in uso; finisce con l'altezza ugello) | circa 20 minuti |
| Solo il piano (vetro nuovo o deformato) | **4 Mesh (G29)** | circa 10 minuti |
| Solo il primo layer (troppo schiacciato o staccato) | **5 Altezza ugello** | 2-3 minuti |
| Temperatura che oscilla | **6 PID ugello**, **7 PID piano** | 5-10 minuti l'una |
| Tocchi che non colpiscono la voce giusta | **8 Calibra touch** | 1 minuto |
| Controllare il primo layer su tutto il piano | **9 Test primo layer** | circa 15 minuti |

### 1 Flusso rapido

1. *Funzioni Q5 → Tarature automatiche → 1 Flusso rapido*. Serve una mesh già salvata e in uso: se compare *Nessuna mesh: fai prima 4 Mesh*, usa *4 Mesh (G29)* o *2 Flusso completo*; se compare *Nessuna mesh: fai 2 Completo* (per esempio dopo `M502`), usa *2 Flusso completo*.
2. **Monta la sonda** e tocca ✓.
3. Piano a 60 °C, `1/3` altezza al centro (`G33 P1`), `2/3` la mesh salvata viene riallineata con 3 punti e salvata.
4. `3/3`: si ferma in alto e chiede **Togli la sonda**: toglila e tocca ✓. L'ugello scende sul piano.
5. Continua con la **prova della carta** (sotto).

### 2 Flusso completo

1. *Tarature automatiche → 2 Flusso completo*: chiede di **togliere la sonda** (serve per il PID con l'ugello caldo), ✓.
2. `1/5` PID piano (60 °C), `2/5` PID ugello (210 °C, ventola accesa), salva. Avvialo a **piano freddo**. Poi la ventola raffredda l'ugello a 50 °C, così non ti scotti montando la sonda.
3. Chiede **Monta la sonda**: montala, ✓.
4. `3/5` geometria delta (`G33`), `4/5` mesh completa, salva.
5. `5/5`: **Togli la sonda**, ✓, poi la **prova della carta**.

## Prova della carta (altezza ugello)

Chiude i flussi 1, 2, 3 e la voce 5. Prima l'ugello si ferma a 25 mm e chiede **Togli la sonda**, anche se l'hai già tolta: controlla e tocca ✓. Poi si apre da sola la schermata con i tasti **−** e **+**.

1. Metti un foglio di carta normale tra ugello e piano.
2. **−** abbassa l'ugello, **+** lo alza (ogni tocco circa 0,01 mm). Muovi la carta mentre regoli: deve **frenare leggermente**, senza strapparsi.
3. Tocca **OK**: compare **Salva altezza ugello?**
   - **Sì** salva, l'ugello sale e il piano si spegne.
   - **No** rimette l'altezza di prima, l'ugello sale e il piano si spegne.

Il primo layer si può correggere anche durante la stampa, da *Regola*, poi *Tarature manuali → 7 Salva impostazioni* a stampa finita.

**Non sbloccare i motori prima di salvare:** il salvataggio riesce, ma l'ugello non sale (*Home XYZ prima*).

## Tarature manuali

I valori cambiano subito ma solo in memoria: per tenerli usa **7 Salva impostazioni**; **8 Annulla modifiche** ricarica gli ultimi salvati. Salva anche prima di usare *2 Mesh: modifica punti* o *4 Altezza ugello* (i punti della mesh si salvano con **3 Mesh: salva**): se lì tocchi *Annulla* o *Interrompi taratura*, tutte le modifiche non salvate si perdono.

| Voce | Cosa fa |
| --- | --- |
| **1 Delta: parametri** | altezza H, finecorsa Ex/Ey/Ez, raggio, angoli torri Tx/Ty/Tz, braccio. La mesh resta: dopo una correzione grande rifai *4 Mesh (G29)*. |
| **2 Mesh: modifica punti** | serve una mesh in uso (altrimenti compare *Nessuna mesh: fai 2 Completo*). Chiede *Sonda tolta?*, fa l'homing, si ferma a 25 mm e chiede *Togli la sonda*, poi apre la mappa: scegli un punto, l'ugello ci va e regoli l'altezza con la carta. Porta sempre l'ugello a contatto prima di confermare: con la build `38b4be73de` un punto confermato senza regolarlo viene salvato 0,2 mm più alto, da `b87ff9c36e` resta invariato. Dalla mappa si torna alla schermata principale: rientra in *Tarature manuali* e salva con **3 Mesh: salva**. |
| **3 Mesh: salva** | salva la mesh modificata nello slot 0 e le impostazioni. Se non c'è una mesh valida caricata (per esempio dopo `M502`) non salva e lo dice. |
| **4 Altezza ugello -/+** | chiede *Sonda tolta?*, homing, si ferma a 25 mm e chiede *Togli la sonda*, ugello al centro su Z0, poi la stessa schermata −/+ della prova della carta (senza scaldare il piano). |
| **5 PID: valori** | Kp, Ki, Kd di ugello e piano. |
| **6 E-steps** | passi/mm dell'estrusore (vedi *3. Passi estrusore* sotto). |
| **7 Salva impostazioni** | `M500`. |
| **8 Annulla modifiche** | `M501`, con conferma. |

## Altre voci

- **Sblocca motori** (in *Funzioni Q5*, con conferma): i motori si rilassano e l'effettore può scendere: sostienilo. Si ribloccano con l'homing.
- **Calibra touch** (*Tarature automatiche → 8*): tocca in ordine le 4 crocette. Se il touch è troppo sbagliato per arrivare alla voce, tieni premuto 2-3 secondi un punto vuoto della schermata principale.

## Dopo un aggiornamento del firmware

**Prima** di aggiornare collega la stampante a Pronterface o OctoPrint, invia `M503` e `G29 S-1` (esporta la mesh) e salva le risposte: un aggiornamento può riportare la memoria ai valori di fabbrica.

**Dopo** l'aggiornamento invia di nuovo `M503` e confronta. Se `M851` non è più il tuo valore o la mesh risulta spenta, invia:

`G29 L0`, `M420 S1`, `M851 Z<tuo valore>`, `M500`

Oppure rifai **1 Flusso rapido** con la prova della carta.

Se è stato inviato `M502` (impostazioni di fabbrica) e poi `M500`:

1. spegni e riaccendi la stampante;
2. ricalibra il touch: *Tarature automatiche → 8 Calibra touch* oppure `M995`;
3. fai **2 Flusso completo** prima di stampare. *1 Flusso rapido* e *3 Delta* non partono finché non c'è una mesh nuova (*Nessuna mesh: fai 2 Completo*). La vecchia mesh però resta in memoria e il G-code iniziale di Cura (`G29 L0`) la ricarica, anche se era stata misurata con altri valori.

## Tarature per una stampa ottimale

Vanno fatte **in quest'ordine**: ognuna parte dal risultato della precedente. Se ne cambi una, rifai quelle che vengono dopo. I comandi `M…` si inviano da Pronterface o OctoPrint; dopo ogni valore nuovo invia `M500` per salvarlo.

| # | Taratura | Cosa corregge | Dove | Quando |
| --- | --- | --- | --- | --- |
| 1 | Controlli meccanici | giochi, cinghie, giunti | a mano | prima di tutto, poi ogni tanto |
| 2 | PID ugello e piano | temperatura che oscilla | *6 PID ugello*, *7 PID piano* | una volta; se cambi hotend, termistore, resistenza o ventola |
| 3 | Passi estrusore (E-steps) | quanto filamento entra davvero | *Tarature manuali → 6 E-steps* | una volta; se cambi estrusore |
| 4 | Geometria delta (G33) | errori della macchina: altezza, torri, raggio | *3 Delta (G33)* o *2 Flusso completo* | dopo interventi meccanici o al piano |
| 5 | Mesh del piano (G29) | avvallamenti e bombature del piano | *4 Mesh (G29)* o *2 Flusso completo* | piano nuovo o deformato; ogni tanto |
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
- Poi `M500`. Dal display: *Tarature automatiche → 6 PID ugello* e *7 PID piano* (salvano da sole); i valori in *Tarature manuali → 5 PID: valori*.

### 3. Passi estrusore (E-steps)

Verifica che quando il firmware chiede 100 mm di filamento ne entrino davvero 100. Riguarda la **macchina** e vale per tutti i filamenti.

1. Ugello caldo (circa 200 °C), `M83` (estrusione relativa).
2. Segna il filamento 120 mm sopra l'ingresso dell'estrusore.
3. `G1 E100 F100` e aspetta che finisca.
4. Misura quanto manca al segno: filamento estruso = 120 − misura.
5. Nuovo valore = valore attuale (`M503`, riga `M92`, di serie 367) × 100 / filamento estruso.
6. `M92 E<nuovo valore>`, `M500`, oppure *Tarature manuali → 6 E-steps* e *7 Salva impostazioni*.

### 4. Geometria delta (G33)

Misura il piano con la sonda e corregge altezza (H), finecorsa delle torri e raggio. È la taratura più importante su una delta: se è sbagliata l'ugello si muove su una "scodella" o una "cupola" e i pezzi escono con misure sbagliate.

### 5. Mesh del piano (G29)

Misura una griglia di punti e salva le irregolarità **del piano**. Nei primi strati il firmware le compensa (il *fade* a 10 mm toglie la correzione salendo).

- **Differenza con G33:** G33 corregge la **macchina**, la mesh corregge il **piano**. Non usare la mesh per nascondere una geometria sbagliata.
- *1 Flusso rapido* non rifà la mesh: ri-inclina quella salvata con 3 punti.

### 6. Altezza ugello

È la prova della carta descritta sopra. La sonda pende circa 19,7 mm sotto l'ugello, quindi lo zero dell'ugello va trovato a mano (valore `M851 Z`).

Per alzare o abbassare l'ugello cambia **solo** `M851 Z` (è quello che fa il −/+), non anche l'altezza H di `M665`: le due correzioni si sommerebbero.

### 7. Primo layer di prova

Dal display: *Tarature automatiche → 9 Test primo layer*, con la sonda tolta e il PLA caricato. Serve una mesh in uso. L'ugello scalda in alto e spurga davanti, poi disegna un solo strato: un doppio bordo e 9 quadrati pieni uniti da linee sottili (circa 7 minuti). I quadrati devono venire lisci e uguali: righe staccate o tonde = ugello alto, strato trasparente o graffiato = ugello basso. Se cambia da un quadrato all'altro, rifai *4 Mesh*. Per fermarlo: menu principale → *Interrompi taratura* (toccare lo schermo non basta). In alternativa stampa dallo slicer un quadrato sottile di un solo strato, grande quasi quanto il piano.

| Cosa vedi | Significato | Correzione |
| --- | --- | --- |
| Linee tonde e separate, si staccano | ugello alto | − (abbassa) |
| Linee piatte, unite, superficie liscia | giusto | niente |
| Linee trasparenti, creste o graffi | ugello basso | + (alza) |
| Giusto al centro, sbagliato ai bordi | geometria o mesh | *2 Flusso completo* |

Puoi regolare anche durante la stampa da *Regola*, poi *Tarature manuali → 7 Salva impostazioni* a stampa finita.

### 8. Flusso (nello slicer)

Compensa le differenze tra un filamento e l'altro (diametro, densità). Stampa un cubo a parete singola, misura lo spessore della parete col calibro e correggi il moltiplicatore di flusso: nuovo = attuale × spessore previsto / spessore misurato. I profili Cura *Q5* partono dal 100%.

**Differenza con gli E-steps:** gli E-steps sono della macchina e si fanno una volta; il flusso è del filamento e si fa per ogni bobina nuova.

### 9. Temperatura (nello slicer)

Stampa una torre di temperatura (una sezione ogni 5 °C) e scegli quella con strati ben uniti, ponti puliti e pochi fili.

Valori di partenza dei profili Cura *Q5* (primo layer PLA 210 °C, PETG 235 °C): PLA 0.2 205 °C, PLA 0.2 Veloce 210 °C, PLA 0.1 200 °C, PETG 0.2 235 °C, PETG 0.1 230 °C. Con l'hotend di serie non superare 235 °C: il PTFE arriva fino all'ugello.

### 10. Retrazione (nello slicer)

La Q5 ha l'estrusore bowden (tubo lungo): servono retrazioni più lunghe di una stampante ad estrusione diretta. Stampa una torre di retrazione, prima variando la lunghezza, poi la velocità. I profili Cura *Q5* partono da 5 mm a 40 mm/s per il PLA e da 4 mm a 35 mm/s per il PETG.

**Differenza con Linear Advance:** la retrazione agisce quando l'ugello si sposta **senza** stampare; Linear Advance agisce **mentre** stampa, quando la velocità cambia.

### 11. Linear Advance

Compensa la pressione del filamento nel tubo bowden: senza, gli angoli escono gonfi e le linee si assottigliano in accelerazione. Stampa un test di K (per esempio il generatore di Marlin o quello dello slicer), poi `M900 K<valore>`, `M500`. Dipende anche dal filamento.

Solo nella build **TMC2208 standalone ColorUI**: nella **4xTMC2208** Linear Advance è spento, perché il driver dell'estrusore resta in stealthChop.

### Input shaping

Riduce le onde ripetute sulle pareti dopo spigoli e scritte (*ghosting*). Non è attivo in queste build e a velocità normali sulla Q5 il guadagno è piccolo: serve solo se vuoi stampare veloce.

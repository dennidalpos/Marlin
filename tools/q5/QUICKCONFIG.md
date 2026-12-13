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
2. *Funzioni Q5 → Regola altezza ugello*: si apre una schermata con i tasti **−** e **+**.
   - **−** abbassa l'ugello, **+** lo alza (ogni tocco circa 0,01 mm).
   - Muovi la carta mentre regoli: deve **frenare leggermente**, senza strapparsi.
3. Torna indietro e scegli *Funzioni Q5 → Salva altezza ugello*: salva, l'ugello sale e il piano si spegne.

Il primo layer si può correggere anche durante la stampa, da *Regola*, poi *Salva altezza ugello* a stampa finita.

## Altre voci

- **Sblocca motori:** i motori si rilassano e l'effettore può scendere: sostienilo. Si ribloccano con l'homing.
- **Calibra touch** (solo Color UI): tocca in ordine le 4 crocette. Se il touch è troppo sbagliato per arrivare alla voce, tieni premuto 2-3 secondi un punto vuoto della schermata principale.

## Dopo un aggiornamento del firmware

Collega la stampante a Pronterface o OctoPrint e invia `M503`. Se `M851` non è più il tuo valore o la mesh risulta spenta, invia:

`G29 L0`, `M420 S1`, `M851 Z<tuo valore>`, `M500`

Oppure rifai la **Calibrazione rapida** con la prova della carta.

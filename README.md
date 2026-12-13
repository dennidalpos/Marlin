# Marlin – fork personale (dennidalpos)

Fork di [MarlinFirmware/Marlin](https://github.com/MarlinFirmware/Marlin) con le configurazioni
delle mie stampanti. Questo branch (`fork-tools`) non contiene codice Marlin: solo gli strumenti
per tenere il fork aggiornato.

## Branch

| Branch | Contenuto | Base |
| --- | --- | --- |
| `bugfix-2.1.x` | Marlin pubblico, **mai modificato** | upstream |
| `flsun-q5-colorui` | FLSUN Q5, Robin Nano v1, TMC2208 standalone X/Y/Z, TFT Color UI | `bugfix-2.1.x` |
| `flsun-q5-4tmc-colorui` | FLSUN Q5, TMC2208 anche su E0, Color UI | `flsun-q5-colorui` |
| `flsun-q5-diag` | FLSUN Q5 Color UI, build di diagnostica della sonda, **non per stampare** | `flsun-q5-colorui` (non in `STACK`) |
| `fork-tools` | questo README, workflow e script (branch predefinito) | — |

I branch delle stampanti sono pensati come una pila: ognuno contiene solo i propri commit sopra
la base. Al momento la pila è disallineata: le ultime modifiche comuni sono state applicate con
`cherry-pick` su ogni branch. Prima del prossimo aggiornamento locale prova
`sync_fork.py --no-push` e verifica che il contenuto dei branch non cambi.

Le varianti Classic UI (`flsun-q5`, `flsun-q5-4tmc`) sono state eliminate il 13/12/2026: le modifiche
comuni sono già nei branch Color UI (ultimi commit: `flsun-q5` 70636e27f1, `flsun-q5-4tmc` 25a653a70e).

## FLSUN Q5 con Robin Nano v1

### Quale firmware scegliere

Per la Q5 con driver di serie (TMC2208 standalone su X, Y e Z, A4988 su E0),
scegli [ColorUI](../../tree/flsun-q5-colorui).
La variante [4tmc](../../tree/flsun-q5-4tmc-colorui) richiede un TMC2208 standalone anche sull'estrusore.
Verifica i driver installati prima di scegliere la build.

> [!WARNING]
> Su una Q5 con driver di serie e ColorUI la sonda ha toccato il piano, ma i
> motori hanno continuato a spingere. La causa era il cablaggio della sonda:
> dopo la riparazione l'arresto durante la discesa è stato verificato in aria
> (12/12/2026). Se la discesa non si arresta al contatto, interrompi la prova
> e controlla spinotto e cavo della sonda. Il test statico con `M119` da solo
> non verifica l'arresto durante la discesa.
>
> Le voci di calibrazione di **Funzioni Q5** (rapida, completa, solo delta,
> solo mesh) salvano la mesh nello slot 0 (`G29 S0`) e le impostazioni in
> EEPROM (`M500`). Evitale per le prove in sola RAM.

### Valori calibrati

Le due varianti usano come valori predefiniti la calibrazione della mia Q5 del 12/12/2026:
`G33` (altezza 197,77 mm, raggio 106,75 mm, finecorsa -0,56 / 0 / -1,47, angoli torri
-0,28 / 0,32 / -0,05) e offset Z della sonda -19,72 mm, corretto con la prova della carta.
Valgono dopo `M502` o con una EEPROM nuova; su un'altra Q5 vanno ricalibrati.
La mesh UBL resta solo in EEPROM.

Su questa delta con sonda, la Z dopo l'home vale *altezza delta − offset sonda*: per abbassare
l'ugello di x mm cambia l'offset sonda **oppure** l'altezza, mai entrambi.

### Menu

Il menu **Funzioni Q5** (menu principale, a stampante ferma) ha le stesse voci, nello stesso ordine,
in tutte e due le varianti, nell'ordine in cui si usano durante la taratura:

Le voci 1-4 vanno confermate **con la sonda già agganciata**. Durante le misure il menu resta in
modalità stampa (*Regola*), così non si avviano altre voci per errore.

1. **Calibrazione rapida** (circa 3 minuti): altezza al centro (`G33 P1`), poi la mesh dello slot 0
   viene ricaricata, riallineata con 3 punti (`G29 J`) e salvata. Serve una mesh buona già salvata.
2. **Calibrazione completa** (circa 20 minuti): `G33 P1`, `G33` completo e mesh UBL completa nello
   slot 0, poi salva.
   Al termine di 1 e 2 l'effettore si ferma a 25 mm con *Togli la sonda*; dopo il tocco/clic
   l'ugello scende a Z0 al centro e si apre da sola la schermata −/+ della voce 6 (`M1851`,
   opzione del fork `CUSTOM_MENU_MAIN_ZOFFSET_GCODE`). *Indietro* chiede *Salva altezza ugello?*:
   *Sì* esegue la voce 7, *No* esce senza salvare.
3. **Solo delta (G33)** e 4. **Solo mesh (G29)**: la singola calibrazione, poi salva, sale a 50 mm
   e chiede con un bip di togliere la sonda. Dopo *Solo delta* rifai *Altezza ugello*.
5. **Altezza ugello**: solo la prova della carta. Piano a 60 °C, home, sosta a 25 mm con
   *Togli la sonda*, poi l'ugello scende a Z0 al centro e si apre la schermata −/+ come sopra.
6. **Regola altezza ugello**: apre una schermata con i tasti **−** e **+** (babystep Z, 0,0125 mm
   per tocco, aggiorna l'offset della sonda `M851`). Si resta sulla schermata finché un foglio di
   carta frena leggermente, poi si torna indietro.
7. **Salva altezza ugello**: `M500`, l'effettore sale a 50 mm, piano spento.
8. **Sblocca motori** (con conferma).
9. **Calibra touch** (solo Color UI): tocca in ordine le 4 crocette; i valori si salvano da soli.

Le voci 1-5 e 8 chiedono conferma. Per non confondere, i menu standard che ripetono la calibrazione
sono nascosti (opzione del fork `HIDE_STOCK_CALIBRATION_MENUS`): *Sonda e livella*,
*Configurazione → Calibrazione delta* (dove un solo tocco avviava `G33` senza conferma) e
*Configurazione → Impostazioni cinematica*. Da host `G33`, `G29`, `M851` e `M665` funzionano come
sempre. Durante la stampa il babystep resta in *Regola*.

Nelle versioni precedenti `M190` nella voce *Altezza ugello* avviava il timer di stampa e il menu
mostrava *Regola* / *Arresta stampa* al posto di *Funzioni Q5*.

Se i tocchi attivano la voce accanto a quella premuta, il touch non è calibrato: prima di usare il
menu tieni premuto 2-3 secondi un punto vuoto della schermata principale (oppure invia `M995`) e
calibra. Il 13/12 sono stati provati *Calibra touch*, il percorso *Altezza ugello* → *Salva altezza
ugello*, la presenza delle voci del menu a 7 voci di allora e, sulla build `521f1b97b0`, la
*Calibrazione rapida* (`G33 P1`, `G29 J` su 3 punti, salvataggio, *Togli la sonda*). Senza sonda
agganciata la calibrazione si annulla con *Sondaggio fallito* senza salvare nulla. Non ancora
provati: la calibrazione completa, *Regola altezza ugello*, i menu nascosti e l'apertura
automatica della schermata −/+ (`M1851`, build `ccdf586a0b`). Per semplificare sono state tolte
la scorciatoia *Preriscalda* (resta in *Temperatura*), la voce per disattivare i fine corsa
software, la procedura guidata dell'offset sonda (resta *Regola altezza ugello*) e la
calibrazione delta manuale (la fa `G33` con la sonda).

Nella variante `4tmc` Linear Advance è disattivato: il TMC2208 standalone dell'estrusore lavora
in stealthChop e potrebbe perdere passi. Nella variante di serie è attivo con K = 0, quindi senza
effetto finché non viene calibrato con `M900`.

### Blocco dei motori

In tutte e due le varianti, XYZ restano alimentati dall'accensione, durante
l'inattività e al termine di una stampa da SD. L'estrusore mantiene il timeout
predefinito di 120 secondi. I comandi espliciti `M84` e `M18` restano validi.
Controlla il G-code finale dello slicer perché un comando di rilascio senza
assi specificati sblocca anche XYZ.

### Verifica sulla stampante

1. All'accensione verifica che l'effettore rimanga in posizione anche dopo
   oltre 120 secondi di inattività. Controlla separatamente il timeout di E
   dopo aver usato l'estrusore.
2. A stampante ferma, sostieni l'effettore prima di confermare **Funzioni Q5 →
   Sblocca motori**. Può scendere quando gli assi vengono rilasciati.
3. Esegui l'homing (`G28` o *Movimento → Home automatico*) e verifica che XYZ
   tornino a sostenere l'effettore. Ripeti l'homing dopo ogni sblocco o
   spostamento manuale.
4. A calibrazione verificata, prova una stampa breve da SD senza comandi di
   rilascio finali e controlla che XYZ rimangano attivi al termine.

## Aggiornamento

**Automatico (GitHub Action):** ogni giorno alle 05:30 UTC il workflow
[`sync-upstream.yml`](.github/workflows/sync-upstream.yml) porta `bugfix-2.1.x` del fork allo
stesso commit di Marlin. Si può lanciare a mano da *Actions → Sync bugfix-2.1.x with Marlin →
Run workflow*. Non tocca i branch delle stampanti.

Se Marlin modifica i propri file in `.github/workflows`, il token predefinito non basta: crea un
token *fine-grained* sul solo repository `dennidalpos/Marlin` con permessi *Contents* e
*Workflows* in scrittura e salvalo come secret `SYNC_TOKEN` (*Settings → Secrets and variables →
Actions*), oppure aggiorna in locale.

**Locale (rebase dei branch stampanti):** dal checkout `D:\GITHUB\Marlin`

```powershell
python firmware/tools/sync_fork.py --dry-run   # cosa cambierebbe, senza toccare nulla
python firmware/tools/sync_fork.py             # aggiorna bugfix-2.1.x, ribasa, push sul fork
python firmware/tools/sync_fork.py --build     # come sopra + ricompila tutti i firmware
python firmware/tools/sync_fork.py --no-push   # solo in locale
```

Lo script richiede il working tree pulito. In caso di conflitto annulla il rebase di quel branch,
non fa push e stampa il comando per risolverlo a mano; dopo averlo risolto si rilancia e riprende
dai branch rimanenti. `firmware/` è escluso da git: la copia di riferimento dello script è
[`sync_fork.py`](sync_fork.py) in questo branch.

Remote del checkout locale: `origin` = questo fork, `upstream` = MarlinFirmware/Marlin
(push disattivato).

## Nuova stampante

1. `git switch -c <stampante> bugfix-2.1.x` (o da una variante esistente), configura e committa.
2. Aggiungi `("<stampante>", "<branch padre>")` a `STACK` in `sync_fork.py` (padri prima dei figli),
   qui e nella copia in `firmware/tools/`.
3. `git push -u origin <stampante>` e aggiungi una riga alla tabella sopra.

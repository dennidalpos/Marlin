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
la base. La pila è allineata a Marlin del 27/12/2026 (`850e3ebec1`): `flsun-q5-4tmc-colorui` è `flsun-q5-colorui` più un solo
commit con le 3 righe di configurazione del quarto driver. Le modifiche comuni si fanno su
`flsun-q5-colorui`, poi si riporta quel commit sopra la nuova base (`sync_fork.py --rebase`).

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
> Le procedure di **Funzioni Q5 → Tarature automatiche** (flussi rapido e
> completo, delta, mesh) salvano la mesh nello slot 0 (`G29 S0`) e le
> impostazioni in EEPROM (`M500`). Evitale per le prove in sola RAM.

### Valori calibrati

Le due varianti usano come valori predefiniti la calibrazione della mia Q5 del 12/12/2026:
`G33` (altezza 197,77 mm, raggio 106,75 mm, finecorsa -0,56 / 0 / -1,47, angoli torri
-0,28 / 0,32 / -0,05) e offset Z della sonda -19,72 mm, corretto con la prova della carta.
Valgono dopo `M502` o con una EEPROM nuova; su un'altra Q5 vanno ricalibrati.
`M502` azzera anche la calibrazione del touch: subito dopo rifalla con `M995`.
La mesh UBL resta solo in EEPROM. `M502` e `M500` spengono il livellamento ma non cancellano la mesh
dallo slot 0: un G-code iniziale con `G29 L0` (quello di Cura) la ricarica, anche se era stata misurata con
altri valori. *1 Flusso rapido* e *3 Delta* invece non partono finché nessuna mesh è in uso. Dopo un reset spegni e riaccendi, calibra il touch e usa *2 Flusso
completo* prima di stampare.

Su questa delta con sonda, la Z dopo l'home vale *altezza delta − offset sonda*: per abbassare
l'ugello di x mm cambia l'offset sonda **oppure** l'altezza, mai entrambi.

### Menu

Il menu **Funzioni Q5** (menu principale, a stampante ferma, opzione del fork `Q5_CALIBRATION_MENU`)
è uguale nelle due varianti e ha tre voci: **Tarature automatiche**, **Tarature manuali** e
**Sblocca motori** (con conferma). La guida passo per passo è in [`tools/q5/QUICKCONFIG.md`](tools/q5/QUICKCONFIG.md).

Durante una stampa la schermata principale della Color UI **non** ha l'icona di Stop, per evitare che un
tocco fantasma annulli la stampa (opzione del fork `HIDE_STATUS_STOP_BUTTON`): al suo posto resta l'icona
SD in grigio, non attiva. Per fermare la stampa: menu principale → **Arresta stampa**. In pausa la
schermata mostra due tasti, **Riprendi stampa** e **Arresta stampa** (con conferma), e un tocco altrove non
fa nulla (opzione del fork `PAUSE_STOP_BUTTON`). Dopo 45 secondi l'ugello si spegne e il primo tasto
diventa **Riscalda**: a temperatura raggiunta torna *Riprendi stampa* e serve un secondo tocco. Dalla build `152a8b027e`
*Arresta stampa* c'è anche mentre l'ugello si riscalda e durante un cambio filamento (`M600`), che mentre aspetta il
filamento mostra **Continua** e **Arresta stampa**: anche lì un tocco altrove non fa nulla. Se la SD viene
tolta durante la pausa, anche mentre la testa si parcheggia, la stampa finisce e i riscaldatori si spengono.
*Arresta stampa* chiude nello stesso modo anche una stampa via USB, in pausa o no: riscaldatori spenti, comandi già
ricevuti dal PC scartati e homing XY. Un comando lungo in corso (`G28`, `G29`) finisce prima. Il programma sul PC viene
avvisato: se ignora l'avviso e continua a inviare comandi, la stampante li esegue, quindi fermalo anche lì.

**Tarature automatiche:** procedure guidate e numerate che vanno avanti da sole fino alla fine.

- Quando serve un intervento (montare o togliere la sonda, avviare) compare una schermata con il
  messaggio e i tasti **✓ Continua** / **✗ Annulla** (`M1852`). *Annulla* salta il resto: piano e
  ugello spenti, timer fermo, ultimi valori salvati ricaricati (`M501`). Resta quello che la procedura
  ha già salvato: il PID prima di *Monta la sonda* (flusso 2), geometria e mesh prima dell'ultimo
  *Togli la sonda* (flussi 1-4).
- Da host (seriale, OctoPrint) `M108` vale come *Continua*, tranne dove il messaggio chiede di togliere la sonda:
  lì viene ignorato e si conferma solo dal display. Con le build fino a `5fb3ea143b` confermava anche quelli: non
  inviarlo con la sonda montata. `M524` interrompe la procedura come *Interrompi
  taratura*, anche mentre aspetta *Continua*. Non ripeterlo a procedura finita:
  lì è il normale arresto di Marlin, che spegne tutto e fa un homing. `M876` viene ignorato.
- La riga di stato mostra il passo, per esempio `2/3 Mesh 3 punti`.
- Per fermare una procedura in corso: menu principale → **Interrompi taratura** (in cima).
  Riscaldamenti e PID si fermano subito, `G33` e `G29` al punto in corso, il test
  primo layer in circa un secondo, poi l'ugello sale a 50 mm. Anche i 3 punti del *Flusso rapido*
  (`G29 J`) si fermano al punto in corso, senza inclinare la mesh. Finisce prima solo un homing
  (`G28`), che dura poco. Mentre una procedura è in corso
  *Funzioni Q5* e *Pausa* sono nascosti, così non se ne avvia un'altra che sostituirebbe quella in corso.
- Prima di abbassare l'ugello, le voci 5 e 9 e le voci manuali 2 e 4 si fermano a 25 mm e chiedono di nuovo
  *Togli la sonda*: un tocco sulla riga sbagliata e un solo *Continua* non schiacciano la sonda.
- `M112` (arresto di emergenza) da host agisce subito anche durante un PID (`M303`).
- I flussi 1, 2, 3 e la voce 5 finiscono con *Togli la sonda*, l'ugello a Z0 al centro e la
  schermata **−/+** (`M1851`, babystep Z, 0,0125 mm per tocco, aggiorna `M851`). **OK** chiede
  *Salva altezza ugello?*: *Sì* salva, sale a 50 mm e spegne il piano; *No* rimette l'altezza di prima, sale e spegne il piano.

| Voce | Cosa fa | Durata |
| --- | --- | --- |
| 1 Flusso rapido | `G33 P1`, mesh dello slot 0 riallineata con 3 punti (`G29 J`), altezza ugello. Parte solo se nello slot 0 c'è una mesh valida e in uso | ~5 min |
| 2 Flusso completo | PID piano (60 °C) e ugello (210 °C, ventola accesa), ugello raffreddato a 50 °C prima di montare la sonda, `G33`, mesh UBL completa, altezza ugello | ~35 min |
| 3 Delta (G33) | `G33 P1` + `G33`, mesh salvata ricaricata, altezza ugello. Parte solo se nello slot 0 c'è una mesh valida e in uso | ~20 min |
| 4 Mesh (G29) | mesh UBL completa nello slot 0, fade 10 mm | ~10 min |
| 5 Altezza ugello | piano a 60 °C, home, seconda conferma a 25 mm, prova della carta | 2-3 min |
| 6 PID ugello / 7 PID piano | `M303 … U1`, poi `M500`. Se fallisce non salva e compare *PID fallito: non salvato* | 5-10 min |
| 8 Calibra touch | `M995`, 4 crocette | 1 min |
| 9 Test primo layer | senza sonda e con PLA: home, seconda conferma a 25 mm, scalda a 25 mm sopra il bordo davanti (piano 60 °C, ugello 210 °C), spurga e disegna un solo strato (`M1853`): un doppio bordo e 9 quadrati pieni uniti da linee, con flusso, velocità e retrazione del profilo Cura. Non parte senza una mesh in uso. *Interrompi taratura* ferma il disegno (toccare lo schermo non basta) | ~15 min (stima) |

**Tarature manuali:** una voce per taratura; i valori cambiano in RAM finché non li salvi.

| Voce | Cosa fa |
| --- | --- |
| 1 Delta: parametri | H, Ex/Ey/Ez, raggio, angoli torri, braccio. La mesh resta: dopo una correzione grande rifai *4 Mesh* |
| 2 Mesh: modifica punti | parte solo con una mesh in uso. Chiede *Sonda tolta?*, home, *Togli la sonda* a 25 mm, mappa dei punti con regolazione a carta (`G29 P4`). Porta sempre l'ugello a contatto con la carta prima di confermare: con la build `38b4be73de` un punto confermato senza regolarlo viene salvato 0,2 mm più alto, da `b87ff9c36e` resta invariato. Dalla mappa si torna alla schermata principale: poi salva con *3 Mesh: salva*. Fallo prima di rientrare nella voce: *Annulla* a 25 mm e *Interrompi taratura* ricaricano i valori salvati, e le modifiche non salvate (mesh, delta, PID, E-steps) si perdono |
| 3 Mesh: salva | `G29 S0` e `M500`, solo se è caricata una mesh valida |
| 4 Altezza ugello -/+ | chiede *Sonda tolta?*, home, *Togli la sonda* a 25 mm, ugello a Z0 al centro, schermata −/+ |
| 5 PID: valori | Kp, Ki, Kd di ugello e piano |
| 6 E-steps | passi/mm dell'estrusore |
| 7 Salva impostazioni | `M500` |
| 8 Annulla modifiche | `M501`, con conferma |

Per non confondere, i menu standard che ripetono la calibrazione sono nascosti (opzione del fork
`HIDE_STOCK_CALIBRATION_MENUS`): *Sonda e livella* e, in *Configurazione*, *Calibrazione delta* (dove un
solo tocco avviava `G33` senza conferma) e *Impostazioni cinematica*. Dalla build `b87ff9c36e` Marlin divide
*Configurazione* in categorie (movimento, temperatura, filamento e altre): le voci di sempre sono lì dentro. Da host
`G33`, `G29`, `M851` e `M665` funzionano come sempre. Durante la stampa il babystep resta in *Regola*.

Se i tocchi attivano la voce accanto a quella premuta, il touch non è calibrato: prima di usare il
menu tieni premuto 2-3 secondi un punto vuoto della schermata principale (oppure invia `M995`) e
calibra.

Senza sonda agganciata la calibrazione si annulla con *Sondaggio fallito* e non salva nulla. Per semplificare
sono state tolte la scorciatoia *Preriscalda* (resta in *Temperatura*), la voce per disattivare i fine corsa
software, la procedura guidata dell'offset sonda e la calibrazione delta manuale a punti (la fa `G33` con la sonda).

La build più recente è `152a8b027e` (`4tmc` `99ed59a3c7`) del 2/1/2027: le stesse funzioni Q5 riallineate a Marlin
`0aad136baf`, più il tasto *Arresta stampa* durante un `M600` e mentre l'ugello si riscalda in pausa. Il formato
della EEPROM non cambia, ma prima del flash salva comunque l'output di `M503` e `M420 V`. L'ultima installata sulla
mia Q5 è `38b4be73de` del 27/12/2026. Le istruzioni qui sopra valgono per entrambe, salvo
dove è indicata una differenza.

Come si comportano pause, arresti e tarature:

- **Interrompere una taratura:** *Annulla* sul prompt, *Interrompi taratura* dal menu o `M524` da host. `G29` e `G33`
  si fermano al punto in corso; dopo una `G29` la stampante rifà l'home, quindi *Taratura annullata* arriva dopo
  circa 20 secondi. Mesh e valori salvati restano invariati. Dopo l'arresto del test primo layer l'ugello sale a
  50 mm. `M112` ferma subito anche un PID.
- **Durante una taratura:** `M108` da host vale come *Continua*, tranne sui messaggi che chiedono di togliere la
  sonda; `M876` viene ignorato. *Togli la sonda* viene chiesto una seconda volta a 25 mm (voci 5, 9 e manuali 2 e 4).
- **2 Flusso completo:** fa il PID del piano prima di quello dell'ugello e raffredda l'ugello a 50 °C prima di
  *Monta la sonda*. Un PID fallito non viene salvato.
- **Senza una mesh in uso** (per esempio dopo `M502`) *1 Flusso rapido*, *3 Delta* e *2 Mesh: modifica punti* sono
  bloccati e rimandano a *2 Flusso completo*. Una mesh salvata con altezze oltre 10 mm viene rifiutata.
- **In pausa:** tasti *Riprendi stampa* e *Arresta stampa*; a ugello spento compare *Riscalda*. Tenere il dito su
  *Riprendi stampa* non accorcia lo spurgo.
- **Arresto di una stampa:** vale da SD e via USB, anche durante `M109` e `M190`, in pausa e in `M600`: i riscaldatori
  si spengono e la stampa non riprende. `M524` chiude subito una stampa via USB in pausa.
- **SD tolta** durante la pausa, la ripresa o un `M600`: la stampa finisce, anche se la scheda viene rimessa. Una
  stampa via USB in pausa non risente di una SD inserita e tolta.
- **Resume dell'host** (`M876`): ignorato se arriva prima che la pausa sia partita; va ripetuto.

Limiti noti:

- Il tasto *Arresta stampa* manca mentre la testa si parcheggia e durante scarico, carico e spurgo del filamento. Con la
  build `38b4be73de` manca per tutto l'`M600`, dove un tocco vale come *Continua*, e mentre l'ugello si riscalda. In questi
  casi invia `M524` da host oppure, se stampi da SD, togli la scheda.
- Se l'ugello arriva in temperatura mentre è aperta la conferma di *Arresta stampa*, la conferma si chiude: tocca di
  nuovo il tasto.
- Se fermi la stampa o togli la SD durante un `M600`, la stampa si chiude quando finisce il movimento in corso (fino a
  circa 30 secondi).
- Dopo `M502` il G-code iniziale dei profili Cura (`G29 L0`) ricarica comunque la vecchia mesh: non stampare prima di
  aver rifatto la taratura con *2 Flusso completo*.

La voce *9 Test primo layer* stampa, dalla build `38b4be73de`, un disegno che riproduce un test fatto con Cura. Non
usa `G26` perché con i valori predefiniti mette circa 2,2 volte il filamento di Cura per ogni mm di linea. Nella
build `G26` è disattivato (`G26_MESH_VALIDATION`).

Nella variante `4tmc` Linear Advance è disattivato: il TMC2208 standalone dell'estrusore lavora
in stealthChop e potrebbe perdere passi. Nella variante di serie è attivo con K = 0, quindi senza
effetto finché non viene calibrato con `M900`.

### Blocco dei motori

In tutte e due le varianti, XYZ restano alimentati dall'accensione, durante
l'inattività e al termine di una stampa da SD. L'estrusore mantiene il timeout
predefinito di 120 secondi. I comandi espliciti `M84` e `M18` restano validi.
Controlla il G-code finale dello slicer perché un comando di rilascio senza
assi specificati sblocca anche XYZ.

Prima di confermare **Funzioni Q5 → Sblocca motori**, a stampante ferma, sostieni l'effettore: può scendere quando
gli assi vengono rilasciati. Ripeti l'homing (`G28` o *Movimento → Home automatico*) dopo ogni sblocco o
spostamento manuale.

### Profili Cura

Per UltiMaker Cura 5.14 la stampante *Flsun Q5* va configurata con raggio 100 mm, altezza 195 mm e
i limiti del firmware (accelerazione 1000 mm/s², estrusore 250, jerk 10/5, velocità 200 mm/s).

- **G-code iniziale:** riscalda il piano, `G28`, `G29 L0` e `M420 S1 Z10` (carica e attiva la mesh
  salvata nello slot 0, **senza sondare**: la sonda va montata a mano), attende le temperature e
  stende un arco di spurgo di 90° sul bordo.
- **G-code finale:** retrae, alza, spegne riscaldamenti e ventola, `G28`, poi `M84 E`, che
  sblocca solo l'estrusore: XYZ restano alimentati.
- **Profili:**

  | Profilo | Layer | Pareti / riempimento | Ugello / piano | Velocità stampa / parete esterna | Retrazione |
  | --- | --- | --- | --- | --- | --- |
  | Q5 PLA 0.2 | 0,2 | 3 / gyroid 15% | 205 °C / 60 °C | 50 / 25 mm/s | 5 mm a 40 mm/s |
  | Q5 PLA 0.2 Veloce | 0,2 | 2 / gyroid 10% | 210 °C / 60 °C | 70 / 35 mm/s | 5 mm a 40 mm/s |
  | Q5 PLA 0.1 | 0,1 (primo 0,2) | 3 / gyroid 15% | 200 °C / 60 °C | 40 / 20 mm/s | 5 mm a 40 mm/s |
  | Q5 PETG 0.2 | 0,2 | 4 / gyroid 25% | 235 °C / 80 °C | 40 / 25 mm/s | 4 mm a 35 mm/s, z-hop 0,3 |
  | Q5 PETG 0.1 | 0,1 (primo 0,2) | 4 / gyroid 25% | 230 °C / 80 °C | 35 / 20 mm/s | 4 mm a 35 mm/s, z-hop 0,3 |

  *Q5 PLA 0.2* è il profilo per l'uso normale, *Veloce* serve per figure e prove dove la robustezza
  non conta, gli *0.1* per i dettagli fini.

  I supporti sono spenti e si attivano modello per modello; sono regolati per staccarsi (distacco
  0,2 mm, 0,25 nel PETG, con tetto denso). I ponti hanno velocità e flusso ridotti e nei profili 0.1
  il riempimento si stampa ogni 2 layer.

  Il PETG resta a 235 °C al massimo perché l'hotend di serie ha il PTFE fino all'ugello; prima di
  usarlo rifai il PID dell'ugello a 235 °C e del piano a 80 °C. Temperature, retrazione e flusso
  sono valori di partenza da affinare per ogni filamento con le torri di prova.
- In Cura conviene disattivare *Preferenze → Generale → rileva automaticamente stampanti USB*: apre
  la porta seriale della stampante e disturba Pronterface o altri terminali.

I profili esportati (`.curaprofile`, file di configurazione, start/end G-code e istruzioni) stanno
sul PC di lavoro in `Marlin-q5\firmware\cura\`, fuori da Git.

Per provare i profili senza stampare c'è `slice_profiles.py`, nella sottocartella `script\`. Va
lanciato con Cura chiuso: taglia un modello con ogni profilo in copie temporanee della configurazione,
quella vera viene solo letta, e confronta i risultati. Le modifiche non salvate in Cura
vengono elencate e ignorate; un modello più grande del piano viene segnalato.

```powershell
python D:\GITHUB\Marlin-q5\firmware\cura\script\slice_profiles.py                                        # cubo di prova, tutti i profili
python D:\GITHUB\Marlin-q5\firmware\cura\script\slice_profiles.py modello.stl --profiles "PLA 0.2" "PETG 0.2"
```

## Aggiornamento

**Automatico (GitHub Action):** ogni giorno alle 05:30 UTC il workflow
[`sync-upstream.yml`](.github/workflows/sync-upstream.yml) porta `bugfix-2.1.x` del fork allo
stesso commit di Marlin. Si può lanciare a mano da *Actions → Sync bugfix-2.1.x with Marlin →
Run workflow*. Non tocca i branch delle stampanti.

Se Marlin modifica i propri file in `.github/workflows`, il token predefinito non basta: crea un
token *fine-grained* sul solo repository `dennidalpos/Marlin` con permessi *Contents* e
*Workflows* in scrittura e salvalo come secret `SYNC_TOKEN` (*Settings → Secrets and variables →
Actions*), oppure aggiorna in locale.

**Locale.** Un solo repository con più *worktree* git, così il checkout principale resta sempre
Marlin pubblico e ogni stampante si compila nella propria cartella:

| Cartella | Contenuto |
| --- | --- |
| `D:\GITHUB\Marlin` | checkout principale, sempre su `bugfix-2.1.x` (Marlin pubblico, mai modificato) |
| `D:\GITHUB\Marlin-q5\<branch>` | un worktree per ogni branch stampante (`flsun-q5-colorui`, `flsun-q5-4tmc-colorui`, `flsun-q5-diag`): lì si modifica e si compila |
| `D:\GITHUB\Marlin-q5\fork-tools` | questo branch: copia di riferimento degli strumenti |
| `D:\GITHUB\Marlin-q5\firmware` | fuori da git: `.bin` e `LEGGIMI.md` di ogni variante, `calibrazioni\`, `cura\`, `stock-flsun\`, `QUICKCONFIG.md` e le copie degli strumenti in `tools\` |

Per ricreare i worktree su un altro PC, dal checkout principale:

```powershell
git worktree add ..\Marlin-q5\fork-tools fork-tools
git worktree add ..\Marlin-q5\flsun-q5-colorui flsun-q5-colorui
git worktree add ..\Marlin-q5\flsun-q5-4tmc-colorui flsun-q5-4tmc-colorui
```

[`sync_fork.py`](sync_fork.py) si lancia da qualunque cartella:

```powershell
python D:\GITHUB\Marlin-q5\firmware\tools\sync_fork.py --dry-run          # cosa cambierebbe, senza toccare nulla
python D:\GITHUB\Marlin-q5\firmware\tools\sync_fork.py                    # aggiorna bugfix-2.1.x e lo pubblica sul fork
python D:\GITHUB\Marlin-q5\firmware\tools\sync_fork.py --rebase           # ... e riallinea i branch stampanti
python D:\GITHUB\Marlin-q5\firmware\tools\sync_fork.py --rebase --build   # ... e ricompila tutti i firmware
python D:\GITHUB\Marlin-q5\firmware\tools\sync_fork.py --no-push          # solo in locale
```

`--build` usa lo stesso Python con cui lanci lo script, che deve avere PlatformIO (`q5serial.py` richiede invece
`pyserial`). Su questo PC il `python` predefinito (3.15) non li ha: al suo posto usa
`& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"`.

Senza `--rebase` i branch delle stampanti restano dove sono: si riallineano quando si sceglie.

Sul PC di lavoro c'è un hook pre-push che cerca dati personali. Le email degli autori già presenti nei
file pubblici di Marlin lo farebbero scattare a ogni push:

- Gli avvisi già rivisti stanno in una lista locale, mai committata, nel worktree di `bugfix-2.1.x`.
- L'hook legge la lista solo se è nell'indice di git. Lo script fa il push da quel worktree, aggiunge
  la lista all'indice solo per la durata del push e poi la toglie, anche se il push fallisce o si
  preme Ctrl+C. Il resto dell'indice non cambia. Con `--dry-run` e `--no-push` non tocca l'indice.
- L'hook resta sempre attivo. Se trova un avviso non in lista blocca il push e lo script lo mostra:
  `bugfix-2.1.x` è già aggiornato in locale ma non sul fork. Rivedi l'avviso e rilancia, senza
  `--no-verify`.
- Se la lista è già nell'indice, per scelta o perché uno script è stato chiuso a metà, viene usata e
  lasciata lì. Lo script lo segnala e stampa il comando per toglierla.
- Se la lista non c'è, il push è normale e decide solo l'hook.
- L'hook controlla tutti i file del branch, quindi blocca anche un `git push` diretto di un branch
  stampante. Per pubblicarne uno modificato senza `--rebase` si usa la stessa funzione dello script:

  ```powershell
  cd D:\GITHUB\Marlin-q5\firmware\tools
  python -c "from pathlib import Path; import sync_fork; sync_fork.push(['push', 'origin', 'flsun-q5-colorui'], Path('D:/GITHUB/Marlin'))"
  ```

  Se non stampa errori il push è riuscito. I push di `fork-tools` passano normalmente.

Con `--rebase` ogni branch viene ribasato nel proprio worktree, che deve essere senza modifiche
non salvate. In caso di conflitto lo script annulla il rebase di quel branch, non fa push e stampa
il comando per risolverlo a mano in quel worktree; dopo averlo risolto si rilancia con `--rebase`
e riprende dai branch rimanenti. `make_leggimi.py --build` compila ogni variante nel suo worktree
senza cambiare branch e scrive i risultati in `Marlin-q5\firmware`.

Remote: `origin` = questo fork, `upstream` = MarlinFirmware/Marlin (push disattivato).

## Nuova stampante

1. Dal checkout principale: `git worktree add ..\Marlin-q5\<stampante> -b <stampante> bugfix-2.1.x`
   (o da una variante esistente), poi configura e committa in quella cartella.
2. Aggiungi `("<stampante>", "<branch padre>")` a `STACK` in `sync_fork.py` (padri prima dei figli),
   qui e nella copia in `Marlin-q5\firmware\tools\`.
3. Pubblica il branch come indicato sopra (con l'hook, `git push` diretto si blocca) e aggiungi una
   riga alla tabella sopra.

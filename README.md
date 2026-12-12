# Marlin – fork personale (dennidalpos)

Fork di [MarlinFirmware/Marlin](https://github.com/MarlinFirmware/Marlin) con le configurazioni
delle mie stampanti. Questo branch (`fork-tools`) non contiene codice Marlin: solo gli strumenti
per tenere il fork aggiornato.

## Branch

| Branch | Contenuto | Base |
| --- | --- | --- |
| `bugfix-2.1.x` | Marlin pubblico, **mai modificato** | upstream |
| `flsun-q5` | FLSUN Q5, Robin Nano v1, TMC2208 standalone X/Y/Z, Classic UI | `bugfix-2.1.x` |
| `flsun-q5-colorui` | come sopra, TFT Color UI | `flsun-q5` |
| `flsun-q5-4tmc` | FLSUN Q5, TMC2208 anche su E0, Classic UI | `flsun-q5` |
| `flsun-q5-4tmc-colorui` | FLSUN Q5, TMC2208 anche su E0, Color UI | `flsun-q5-colorui` |
| `fork-tools` | questo README, workflow e script (branch predefinito) | — |

I branch delle stampanti sono impilati: ognuno contiene solo i propri commit sopra la base.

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

# Strumenti FLSUN Q5

Copia pubblicata degli strumenti locali usati per le build della Q5. Sul PC di lavoro le copie in
uso stanno in `D:\GITHUB\Marlin-q5\firmware\tools\` (fuori da Git), accanto ai worktree dei branch
(vedi il [README principale](../../README.md#aggiornamento)). `make_leggimi.py` trova la cartella
`firmware` dalla propria posizione, quindi funziona sia da lì sia da questo worktree.

| File | Dove va | A cosa serve |
| --- | --- | --- |
| `make_leggimi.py` | `Marlin-q5\firmware\tools\` | Compila le 2 varianti Color UI e la build diagnostica (`--build`), ognuna nel proprio worktree `Marlin-q5\<branch>` senza cambiare branch, e genera `LEGGIMI.md` e `build.json` in ogni cartella firmware. Copia anche `QUICKCONFIG.md` nelle cartelle. |
| `q5serial.py` | `Marlin-q5\firmware\tools\` | Invia G-code alla stampante una riga alla volta e registra le risposte (`python q5serial.py COM3 M115`, `--listen N` per solo ascolto, `--max S` per un tempo massimo per comando, `--emergency` per inviare subito `M112`). Richiede `pyserial`. |
| `QUICKCONFIG.md` | `Marlin-q5\firmware\` | Guida breve per ritarare piano, mesh e altezza ugello dal menu *Funzioni Q5*, con l'ordine e la spiegazione di tutte le tarature per una stampa ottimale. |

Lancia `make_leggimi.py --build` e `q5serial.py` con un Python che ha PlatformIO e `pyserial`. Se il `python`
predefinito non li ha, usa il 3.12: `& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" <script>`.

`make_leggimi.py --build` rifiuta i worktree con modifiche non salvate su file tracciati:
committale o mettile da parte (`git stash`) prima di lanciarlo.

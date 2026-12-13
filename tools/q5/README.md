# Strumenti FLSUN Q5

Copia pubblicata degli strumenti locali usati per le build della Q5. Nel checkout di lavoro
vivono in `firmware/` (escluso da Git): copiali lì per usarli, perché `make_leggimi.py`
ricava i percorsi dalla propria posizione (`firmware/tools/`).

| File | Dove va | A cosa serve |
| --- | --- | --- |
| `make_leggimi.py` | `firmware/tools/` | Compila le 2 varianti Color UI e la build diagnostica (`--build`) e genera `LEGGIMI.md` e `build.json` in ogni cartella firmware. Copia anche `QUICKCONFIG.md` nelle cartelle. |
| `q5serial.py` | `firmware/tools/` | Invia G-code alla stampante una riga alla volta e registra le risposte (`python q5serial.py COM3 M115`, `--listen N` per solo ascolto). Richiede `pyserial`. |
| `QUICKCONFIG.md` | `firmware/` | Guida breve per ritarare piano, mesh e altezza ugello dal menu *Funzioni Q5*, con l'ordine e la spiegazione di tutte le tarature per una stampa ottimale. |

`make_leggimi.py --build` cambia branch nel checkout e rifiuta modifiche non salvate su file
tracciati: metti da parte le modifiche locali (`git stash`) prima di lanciarlo.

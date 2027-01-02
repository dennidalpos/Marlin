"""Write LEGGIMI.md into each FLSUN Q5 firmware folder, reading the data automatically.

Usage (from anywhere, with the Python that has PlatformIO):
  python make_leggimi.py            regenerate every LEGGIMI.md
  python make_leggimi.py --build    rebuild every variant first, copy
                                    Robin_nano.bin, record build.json

Layout: every branch is built in its own git worktree, D:\\GITHUB\\Marlin-q5\\<branch>
(git worktree add ..\\Marlin-q5\\<branch> <branch>); the output goes to the `firmware` folder
next to them (D:\\GITHUB\\Marlin-q5\\firmware), found from this script's position: it can run
from firmware\\tools or from the fork-tools worktree (tools\\q5). No branch is ever switched.

Sources:
  - git: branch commit, Marlin base (merge-base with bugfix-2.1.x), Configuration.h
    of the branch (drivers, E steps/direction, accelerations, delta geometry, UI).
  - Robin_nano.bin in the folder: size and SHA-256.
  - build.json in the folder (written by --build): RAM/Flash use, build date and the
    commit it was built from. A LEGGIMI whose build.json does not match the branch
    commit is flagged as stale.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def find_firmware():
  """firmware\\tools -> firmware; fork-tools\\tools\\q5 -> the `firmware` folder next to the worktrees."""
  for p in [HERE.parent, *(a / "firmware" for a in HERE.parents)]:
    if p.name == "firmware" and p.is_dir():
      return p
  sys.exit("No `firmware` folder found next to the worktrees.")


FIRMWARE = find_firmware()
WORKTREES = FIRMWARE.parent          # D:\\GITHUB\\Marlin-q5
BASE_BRANCH = "bugfix-2.1.x"
ENV = "mks_robin_nano_v1v2"
FLASH_NAME = "Robin_nano.bin"

# Folder -> local branch. Everything else is read from git and the files.
VARIANTS = {
  "MKS-Robin-Nano-v1_FLSUN-Q5_TMC2208-standalone_ColorUI":     "flsun-q5-colorui",
  "MKS-Robin-Nano-v1_FLSUN-Q5_4xTMC2208-standalone_ColorUI":   "flsun-q5-4tmc-colorui",
}
# Last commit installed and used on the real printer, by hand after each flash. Not listed: never tried.
ON_PRINTER = {
  "flsun-q5-colorui": ("38b4be73de", "27/12/2026"),
}
# Probe diagnostics build: same pipeline, its own LEGGIMI (not for printing).
DIAG = {
  "DIAG-PROBE_MKS-Robin-Nano-v1_FLSUN-Q5_TMC2208-standalone_ColorUI": "flsun-q5-diag",
}


def find_repo():
  """Any worktree of the Marlin repository (refs are shared by all of them)."""
  cands = [HERE, *(WORKTREES / b for b in [*VARIANTS.values(), *DIAG.values(), "fork-tools"]),
           WORKTREES.parent / "Marlin"]
  for p in cands:
    if p.is_dir() and subprocess.run(["git", "rev-parse"], cwd=p, capture_output=True).returncode == 0:
      return p
  sys.exit("No Marlin git worktree found.")


def git(*args, cwd=None):
  return subprocess.run(["git", *args], cwd=cwd or REPO, check=True, capture_output=True,
                        text=True, encoding="utf-8").stdout.strip()


def worktrees():
  """Branch -> path of the worktree that has it checked out."""
  out, path = {}, None
  for line in git("worktree", "list", "--porcelain").splitlines():
    if line.startswith("worktree "):
      path = Path(line[len("worktree "):])
    elif line.startswith("branch refs/heads/"):
      out[line[len("branch refs/heads/"):]] = path
  return out


REPO = find_repo()


def defines(text):
  """Active (uncommented) #define NAME value pairs; first occurrence wins."""
  out = {}
  for m in re.finditer(r"^[ \t]*#define[ \t]+(\w+)(?:[ \t]+([^\n]*?))?[ \t]*(?://[^\n]*)?$", text, re.M):
    out.setdefault(m.group(1), (m.group(2) or "").strip())
  return out


def braces(value):
  return [v.strip() for v in value.strip("{} ").split(",")]


def it_int(n):
  return f"{n:,}".replace(",", ".")


def it_dec(x, digits=1):
  return f"{x:.{digits}f}".replace(".", ",")


def build_all():
  wt = worktrees()
  targets = {**VARIANTS, **DIAG}
  for branch in targets.values():
    if branch not in wt:
      sys.exit(f"{branch} has no worktree: git worktree add {WORKTREES / branch} {branch}")
    if git("status", "--porcelain", "--untracked-files=no", cwd=wt[branch]):
      sys.exit(f"{wt[branch]} has uncommitted changes: commit or stash them before --build.")
  for folder, branch in targets.items():
    tree = wt[branch]
    print(f"== build {branch} in {tree}")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")  # PlatformIO output on a cp1252 console
    run = subprocess.run([sys.executable, "-m", "platformio", "run", "-e", ENV], cwd=tree, env=env,
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = run.stdout + run.stderr
    if run.returncode != 0:
      print(log[-3000:])
      sys.exit(f"Build failed for {branch}")
    ram = re.search(r"RAM:.*?used (\d+) bytes from (\d+) bytes", log)
    fl = re.search(r"Flash:.*?used (\d+) bytes from (\d+) bytes", log)
    dest = FIRMWARE / folder
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(tree / ".pio" / "build" / ENV / "Robin_nano35.bin", dest / FLASH_NAME)
    info = {"env": ENV, "commit": git("rev-parse", "HEAD", cwd=tree), "built": datetime.date.today().isoformat(),
            "ram_used": int(ram.group(1)), "ram_total": int(ram.group(2)),
            "flash_used": int(fl.group(1)), "flash_total": int(fl.group(2))}
    (dest / "build.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"   RAM {info['ram_used']}/{info['ram_total']}  Flash {info['flash_used']}/{info['flash_total']}")


def build_table(branch, head, base, size, sha, ram, flash, built):
  return f"""| Voce | Valore |
| --- | --- |
| Marlin | `{BASE_BRANCH}` @ `{base[:10]}` |
| Branch locale | `{branch}` @ `{head[:10]}` |
| Ambiente PlatformIO | `{ENV}` |
| Data build | {built} |
| RAM | {ram} |
| Flash | {flash} |
| File | `{FLASH_NAME}`, {it_int(size)} byte |
| SHA-256 | `{sha}` |"""


def build_data(dest, head):
  data = (dest / FLASH_NAME).read_bytes()
  size, sha = len(data), hashlib.sha256(data).hexdigest()
  info_path = dest / "build.json"
  info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.exists() else None
  stale = info is None or info.get("commit") != head
  if info:
    ram = f"{it_dec(100 * info['ram_used'] / info['ram_total'])}% ({it_int(info['ram_used'])} / {it_int(info['ram_total'])} byte)"
    flash = f"{it_dec(100 * info['flash_used'] / info['flash_total'])}% ({it_int(info['flash_used'])} / {it_int(info['flash_total'])} byte)"
    built = info["built"]
  else:
    ram = flash = "non disponibile (esegui `make_leggimi.py --build`)"
    built = "sconosciuta"
  return info, size, sha, ram, flash, built, stale


def render_diag(folder, branch):
  dest = FIRMWARE / folder
  head = git("rev-parse", branch)
  base = git("merge-base", branch, BASE_BRANCH)
  d = defines(git("show", f"{branch}:Marlin/Configuration.h"))
  adv = defines(git("show", f"{branch}:Marlin/Configuration_adv.h"))
  info, size, sha, ram, flash, built, stale = build_data(dest, head)
  table = build_table(branch, head, base, size, sha, ram, flash, built)
  item1 = adv.get("MAIN_MENU_ITEM_1_DESC", "").strip('"')
  menu = adv.get("CUSTOM_MENU_MAIN_TITLE", "").strip('"')
  feats = []
  if "DEBUG_LEVELING_FEATURE" in d:
    feats.append("- Log dettagliato di homing, sonda e livellamento (`DEBUG_LEVELING_FEATURE`): attivalo con `M111 S32`, spegnilo con `M111 S0`.")
  if "PINS_DEBUGGING" in adv:
    feats.append("- `M43` per leggere lo stato dei pin; `M43 W` controlla i fine corsa e la sonda in tempo reale.")
  fast = float(d["Z_PROBE_FEEDRATE_FAST"].strip("() "))
  div = re.search(r"/\s*(\d+)", d["Z_PROBE_FEEDRATE_SLOW"])
  slow = fast / int(div.group(1)) if div else float(d["Z_PROBE_FEEDRATE_SLOW"].strip("() "))
  feats.append(f"- Sonda più lenta: avvicinamento {it_dec(fast / 60)} mm/s, misura {it_dec(slow / 60)} mm/s.")
  feats.append(f"- `PROBE_OFFSET_ZMIN` {d['PROBE_OFFSET_ZMIN']} mm: permette `M851 Z-60` (solo in RAM) per provare `G30` con l'ugello lontano dal piano.")
  if item1:
    feats.append(f"- Menu *{menu}*: la prima voce è *{item1}* (`{adv.get('MAIN_MENU_ITEM_1_GCODE', '').strip(chr(34))}`), al posto della calibrazione automatica.")
  warn = ""
  if stale:
    warn = (f"\n> **Build non aggiornata:** il file `{FLASH_NAME}` non risulta compilato dall'ultimo commit del branch "
            f"`{branch}`. Ricompila con `make_leggimi.py --build`.\n")
  return f"""# FLSUN Q5 — Marlin DIAG, diagnostica della sonda (Color UI, A4988 sull'estrusore)

> **Attenzione:** firmware **solo per diagnostica, non per stampare**. Non salvare niente con `M500` mentre è installato.
> Finiti i test, rimetti il firmware normale (`MKS-Robin-Nano-v1_FLSUN-Q5_TMC2208-standalone_ColorUI`) e dai `M502` e `M500`.
{warn}
Stesso hardware della variante Color UI di serie: MKS Robin Nano v1.0–v1.2, TMC2208 standalone su X/Y/Z, A4988 sull'estrusore, MKS TFT32.
Sul display compare il nome `{d['CUSTOM_MACHINE_NAME'].strip(chr(34))}`.

## Cosa cambia rispetto al firmware normale

""" + "\n".join(feats) + f"""

## Build

{table}

## Come usarlo

1. Flash come il firmware normale: `{FLASH_NAME}` nella radice della microSD (FAT32), stampante spenta, poi accendi.
2. Collega un host (OctoPrint, Pronterface) per leggere i messaggi sulla seriale.
3. `M111 S32` per il log, poi le prove: `M119` o `M43 W` per la sonda, `G28`, `G30`.
4. Non usare `M500`. A fine prova reinstalla il firmware normale.
""", stale


def render(folder, branch):
  dest = FIRMWARE / folder
  head = git("rev-parse", branch)
  base = git("merge-base", branch, BASE_BRANCH)
  d = defines(git("show", f"{branch}:Marlin/Configuration.h"))

  e_drv = d["E0_DRIVER_TYPE"]
  tmc4 = e_drv.startswith("TMC")
  color = "TFT_COLOR_UI" in d
  ui = "Color UI" if color else "Classic UI" if "TFT_CLASSIC_UI" in d else "LVGL UI"
  steps = braces(d["DEFAULT_AXIS_STEPS_PER_UNIT"])[-1]
  accel = braces(d["DEFAULT_MAX_ACCELERATION"])
  e_inv = d["INVERT_E0_DIR"]
  rod = d["DELTA_DIAGONAL_ROD"].rstrip("0").rstrip(".")
  height = d["DELTA_HEIGHT"].rstrip("0").rstrip(".")
  calibrated = height != "200"
  probe_z = braces(d["NOZZLE_TO_PROBE_OFFSET"])[-1]
  if calibrated:
    geo_row = (f"| Geometria delta | H {height} mm, raggio {d['DELTA_RADIUS']} mm, finecorsa "
               f"{' / '.join(braces(d['DELTA_ENDSTOP_ADJ']))}, angoli torri {' / '.join(braces(d['DELTA_TOWER_ANGLE_TRIM']))} "
               f"| `G33` su questa Q5, 12/12/2026 |\n"
               f"| Offset Z sonda | {probe_z} mm | prova della carta, 12/12/2026 |")
  else:
    geo_row = f"| Altezza delta iniziale | {height} mm (da calibrare con `G33`) | esempio Marlin |"
  xyz_drv = d["X_DRIVER_TYPE"]

  binf = dest / FLASH_NAME
  data = binf.read_bytes()
  size, sha = len(data), hashlib.sha256(data).hexdigest()

  info_path = dest / "build.json"
  info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.exists() else None
  stale = info is None or info.get("commit") != head
  if info:
    ram_pct = 100 * info["ram_used"] / info["ram_total"]
    fl_pct = 100 * info["flash_used"] / info["flash_total"]
    ram = f"{it_dec(ram_pct)}% ({it_int(info['ram_used'])} / {it_int(info['ram_total'])} byte)"
    flash = f"{it_dec(fl_pct)}% ({it_int(info['flash_used'])} / {it_int(info['flash_total'])} byte)"
    free_kb = (info["ram_total"] - info["ram_used"]) / 1024
    built = info["built"]
  else:
    ram = flash = "non disponibile (esegui `make_leggimi.py --build`)"
    ram_pct, free_kb, built = 0, 0, "sconosciuta"

  drv_label = lambda v: v.replace("_STANDALONE", " standalone")
  e_drv_txt = (f"{drv_label(e_drv)} (kit FLSUN \"4 TMC2208\")" if tmc4 else f"{e_drv} (di serie)")
  e_inv_txt = f"`{e_inv}` ({'invertito' if e_inv == 'true' else 'non invertito'})"
  title_drv = "4× TMC2208 (anche estrusore)" if tmc4 else "TMC2208 su X/Y/Z, A4988 sull'estrusore (di serie)"

  warn = ("> **Attenzione:** questo firmware è solo per stampanti con un driver **TMC2208 anche sull'estrusore**. "
          "Con l'A4988 di serie l'estrusore girerebbe al contrario: usa le cartelle `..._TMC2208-standalone_...`.\n"
          if tmc4 else
          "> **Attenzione:** questo firmware è per l'hardware **di serie** (A4988 sull'estrusore). "
          "Se hai montato un TMC2208 anche sull'estrusore usa le cartelle `..._4xTMC2208-standalone_...`.\n")
  if stale:
    warn += ("\n> **Build non aggiornata:** il file `Robin_nano.bin` non risulta compilato dall'ultimo commit del branch "
             f"`{branch}`. Ricompila con `make_leggimi.py --build`.\n")

  notes = []
  if color:
    notes.append("- **Color UI:** al primo avvio può chiedere la calibrazione del touch: tocca i punti indicati, i valori si salvano da soli.")
    notes.append("- **Menu:** un solo tocco apre la voce (`SINGLE_TOUCH_NAVIGATION`)." if "SINGLE_TOUCH_NAVIGATION" in d
                 else "- **Menu:** il primo tocco seleziona la voce, il secondo la apre.")
    if ram_pct >= 85:
      notes.append(f"- **RAM al {it_dec(ram_pct)}%:** restano circa {it_dec(free_kb, 0)} KB liberi: se noti blocchi o riavvii, segnalalo.")
    if "MESH_EDIT_GFX_OVERLAY" not in d:
      notes.append("- L'editor grafico della mesh delle UI monocromatiche (`MESH_EDIT_GFX_OVERLAY`) è disattivato: la Color UI ha il suo.")
  else:
    notes.append("- **Classic UI:** menu Marlin standard sul TFT, ruotato di 180° come nel montaggio della Q5.")
  adv = defines(git("show", f"{branch}:Marlin/Configuration_adv.h"))
  extras = [txt for name, txt in (
    ("SDCARD_SORT_ALPHA", "file della SD in ordine alfabetico"),
    ("EMERGENCY_PARSER", "`M108`/`M112` eseguiti subito anche da host (OctoPrint)"),
    ("BABYSTEP_ZPROBE_OFFSET", "il babystep Z durante la stampa aggiorna l'offset della sonda (`M851 Z`)"),
  ) if name in adv]
  if extras:
    notes.append("- **Comodità:** " + "; ".join(extras) + ".")
  if "HIDE_STATUS_STOP_BUTTON" in adv:
    notes.append("- **Stop di una stampa:** menu principale → *Arresta stampa*. La schermata principale non ha l'icona "
                 "di Stop, per evitare che un tocco fantasma annulli la stampa (al suo posto c'è l'icona SD in grigio). "
                 + ("In pausa la schermata mostra *Riprendi stampa* e *Arresta stampa* (con conferma); un tocco altrove "
                    f"non fa nulla. Dopo {adv.get('PAUSE_PARK_NOZZLE_TIMEOUT', '45')} secondi l'ugello si spegne e il primo "
                    "tasto diventa *Riscalda*: a temperatura raggiunta torna *Riprendi stampa*. *Arresta stampa* c'è anche "
                    "mentre l'ugello si riscalda e, accanto a *Continua*, quando un `M600` aspetta il filamento."
                    if "PAUSE_STOP_BUTTON" in adv else
                    "In pausa qualsiasi tocco riprende la stampa: riprendi, poi arresta."))
  if "LIN_ADVANCE" in adv:
    notes.append(f"- **Linear Advance:** attivo con K = {adv.get('ADVANCE_K', '0').strip('{} ')}, cioè senza effetto finché non lo calibri con `M900 K<valore>` e `M500`.")
  elif tmc4:
    notes.append("- **Linear Advance:** disattivato: il TMC2208 standalone dell'estrusore lavora in stealthChop (impostato dall'hardware) e con Linear Advance potrebbe perdere passi.")
  q5menu = "Q5_CALIBRATION_MENU" in adv
  if q5menu:
    menu = adv.get("Q5_MENU_TITLE", "").strip('"')
    items = [adv.get(f"Q5_AUTO_{i}_DESC", "").strip('"') for i in range(1, 10)]
  else:
    menu = adv.get("CUSTOM_MENU_MAIN_TITLE", "").strip('"') if "CUSTOM_MENU_MAIN" in adv else ""
    items = [adv.get(f"MAIN_MENU_ITEM_{i}_DESC", "").strip('"') for i in range(1, 26)]
  auto_cal = bool(menu) and "Calibrazione completa" in items and "Calibrazione rapida" in items
  nozzle_h = bool(menu) and "Altezza ugello" in items and "Salva altezza ugello" in items
  if q5menu:
    notes.append(f"- **Menu *{menu}*** (menu principale, solo a stampante ferma): *Tarature automatiche* "
                 "(procedure guidate numerate: " + "; ".join(f"*{x}*" for x in items if x) + "), *Tarature manuali* "
                 "(*1 Delta: parametri*; *2 Mesh: modifica punti*; *3 Mesh: salva*; *4 Altezza ugello -/+*; *5 PID: valori*; "
                 "*6 E-steps*; *7 Salva impostazioni*; *8 Annulla modifiche*) e *Sblocca motori*. "
                 "XYZ restano alimentati dall'avvio, anche a riposo e dopo la stampa SD. L'estrusore mantiene il timeout di 120 s. "
                 "Prima di confermare *Sblocca motori*, sostieni l'effettore perché può scendere. "
                 "Anche M84 o M18 nello slicer possono sbloccare gli assi. Dopo uno sblocco o uno spostamento manuale "
                 "ripeti l'homing, che riattiva anche XYZ.")
  elif menu:
    notes.append(f"- **Menu *{menu}*** (menu principale, solo a stampante ferma): "
                 + "; ".join(f"*{x}*" for x in items if x) + ". "
                  + "XYZ restano alimentati dall'avvio, anche a riposo e dopo la stampa SD. L'estrusore mantiene il timeout di 120 s. "
                 "Prima di confermare *Sblocca motori*, sostieni l'effettore perché può scendere. "
                 "Anche M84 o M18 nello slicer possono sbloccare gli assi. Dopo uno sblocco o uno spostamento manuale "
                 "ripeti l'homing, che riattiva anche XYZ.")
  touch_item = next((x for x in items if x.endswith("Calibra touch")), "")
  if menu and touch_item:
    notes.append(f"- **Touch:** se i tocchi non colpiscono la voce giusta, calibra con *{menu} → {'Tarature automatiche → ' if q5menu else ''}{touch_item}* "
                 "(o tieni premuto 2-3 s un punto vuoto della schermata principale, o `M995`): tocca in ordine le 4 crocette, "
                 "possibilmente con un pennino a punta morbida. I valori si salvano da soli. Se il touch è troppo sballato "
                 "per raggiungere la voce, usa la pressione lunga o `M995`.")
  if not any(k in adv for k in ("PREHEAT_SHORTCUT_MENU_ITEM", "PROBE_OFFSET_WIZARD")) \
     and not any(k in d for k in ("SOFT_ENDSTOPS_MENU_ITEM", "DELTA_CALIBRATION_MENU")):
    notes.append("- **Menu semplificati:** niente scorciatoia *Preriscalda* (resta in *Temperatura*), niente voce per "
                 "disattivare i fine corsa software, niente procedura guidata dell'offset sonda e niente calibrazione "
                 "delta manuale (la fa `G33` con la sonda).")
  if q5menu:
    a = f"*{menu} → Tarature automatiche"
    cal_steps = f"""2. Calibrazione da {a}* (guida breve: `QUICKCONFIG.md` in questa cartella). Ogni procedura va avanti da
   sola fino alla fine: dove serve un tuo intervento compare una schermata con **✓ Continua** e **✗ Annulla**
   (monta/togli la sonda), la riga di stato mostra il passo (es. `2/3 Mesh 3 punti`). *Annulla* spegne piano e ugello,
   ferma il timer e ricarica gli ultimi valori salvati (`M501`). Resta quello che la procedura ha già salvato: il PID
   prima di *Monta la sonda* (flusso 2), geometria e mesh prima dell'ultimo *Togli la sonda* (flussi 1-4).
   Per fermare una procedura in corso: menu principale → *Interrompi taratura*. Geometria
   (`G33`) e mesh (`G29`) si fermano al punto in corso, il test primo layer in circa un secondo, poi l'ugello sale a 50 mm.
   Anche i 3 punti del *Flusso rapido* (`G29 J`) si fermano al punto in corso, senza inclinare la mesh. Finisce
   prima solo un homing (`G28`), che dura poco.
   Durante una procedura *Funzioni Q5* e *Pausa* sono nascosti.
   - *1 Flusso rapido* (controllo periodico, circa 5 minuti): monta la sonda, piano a 60 °C, `G33 P1`, la mesh dello
     slot 0 viene ricaricata e riallineata con 3 punti (`G29 J`), `M500`, poi altezza ugello. Se nello slot 0 non c'è
     una mesh valida non parte e chiede prima *4 Mesh (G29)*; se nessuna mesh è in uso (dopo `M502`) non parte e
     rimanda a *2 Flusso completo*.
   - *2 Flusso completo* (prima installazione o meccanica cambiata, circa 35 minuti): senza sonda PID piano
     (60 °C) e ugello (210 °C, ventola accesa) con `M303 U1`, ugello raffreddato a 50 °C, poi monta la sonda: `G33 P1`, `G33`,
     mesh UBL completa (`G29 P1`, `G29 P3`) nello slot 0 con fade 10 mm, `M500`, poi altezza ugello.
   - Singole: *3 Delta (G33)* (poi altezza ugello), *4 Mesh (G29)*, *5 Altezza ugello*, *6 PID ugello*, *7 PID piano*,
     *8 Calibra touch*. Ognuna salva da sola. *3 Delta* parte solo se nello slot 0 c'è una mesh valida e in uso.
   - *9 Test primo layer* (sonda tolta, PLA caricato, mesh in uso): scalda, spurga davanti e disegna un solo strato con un
     doppio bordo e 9 quadrati pieni uniti da linee (`M1853`). Non cambia né salva niente. Si ferma con *Interrompi taratura*, non toccando lo schermo.
   - Se una misura fallisce compare **Sondaggio fallito: annullato** con tre bip: il resto viene saltato, piano e
     ugello si spengono e le misure non vengono salvate. Controlla che la sonda sia agganciata e collegata e riprova.
     Se fallisce un PID compare **PID fallito: non salvato** e restano i valori di prima.
   - La sonda scende al massimo 5 mm oltre il punto atteso; senza sonda l'ugello resta comunque sopra il piano.
   - I menu standard che ripetono la calibrazione (*Sonda e livella* e, in *Configurazione*, *Calibrazione delta* e
     *Impostazioni cinematica*) sono nascosti. Da host `G33`, `G29`, `M851` e `M665` funzionano come sempre.
3. Altezza dell'ugello (primo layer): chiude i flussi 1, 2, 3 e la voce 5. L'effettore si ferma a 25 mm e chiede di
   togliere la sonda (sporge circa 19 mm sotto l'ugello), anche se la voce 5 lo aveva già chiesto; con ✓ l'ugello scende a Z0 al centro e si apre da sola la
   schermata **−/+** (babystep Z, 0,0125 mm per tocco, aggiorna `M851`). Con un foglio di carta sotto l'ugello tocca
   finché la carta frena leggermente, poi **OK**: **Salva altezza ugello?** *Sì* salva (`M500`), sale a 50 mm e spegne
   il piano; *No* rimette l'altezza di prima, sale e spegne il piano. A mano: *{menu} → Tarature manuali → 4 Altezza ugello -/+*.
   - *{menu} → Tarature manuali*: i valori cambiano in RAM; *7 Salva impostazioni* li salva, *8 Annulla modifiche*
     ricarica quelli salvati. *1 Delta: parametri* tiene la mesh: dopo una correzione grande rifai *4 Mesh*.
     *2 Mesh: modifica punti* (solo con una mesh in uso; sonda tolta, richiesta di nuovo a 25 mm) corregge i singoli punti con la carta (porta l'ugello a
     contatto prima di confermare; un punto confermato senza regolarlo resta com'era), poi *3 Mesh: salva*."""
  elif auto_cal:
    cal_steps = f"""2. Calibrazione dal menu *{menu}* (guida breve: `QUICKCONFIG.md` in questa cartella):
   - **prima** aggancia la sonda stock sotto l'effettore (connettore inserito), **poi** conferma la voce.
   - *Calibrazione completa* (prima installazione o meccanica cambiata, circa 20 minuti): piano a 60 °C (ugello freddo),
     `G28`, altezza al centro (`G33 P1`), calibrazione delta completa (`G33`), mesh UBL completa (`G29 P1`, `G29 P3`)
     salvata nello slot 0 e attivata con fade 10 mm, `M500`.
   - *Calibrazione rapida* (controllo periodico, circa 3 minuti): `G33 P1`, poi la mesh dello slot 0 viene ricaricata
     e riallineata con 3 punti (`G29 J`) e salvata, `M500`. Serve una mesh buona già salvata.
   - Alla fine di entrambe l'effettore si ferma a 25 mm e compare **Togli la sonda**: toglila e conferma, l'ugello
     scende a Z0 al centro e si continua con la prova della carta (punto 3).
   - Singolarmente: *Solo delta (G33)* e *Solo mesh (G29)* salvano, salgono a 50 mm e chiedono di togliere la sonda
     con un bip. Dopo *Solo delta* rifai *Altezza ugello*.
   - Se una misura fallisce compare **Sondaggio fallito: annullato** con tre bip: il resto viene saltato, piano e
     ugello si spengono e non viene salvato niente. Controlla che la sonda sia agganciata e collegata e riprova.
   - La sonda scende al massimo 5 mm oltre il punto atteso; senza sonda l'ugello resta comunque sopra il piano.
""" + ("""
   - I menu standard che ripetono la calibrazione (*Sonda e livella*, *Configurazione → Calibrazione delta* e
     *Impostazioni cinematica*) sono nascosti: si calibra solo da *""" + menu + """*. Da host `G33`, `G29`, `M851`
     e `M665` funzionano come sempre.""" if "HIDE_STOCK_CALIBRATION_MENUS" in adv else """
   - **Non** usare *Configurazione → Calibrazione delta → Calibrazione automatica*: parte con un solo tocco, senza conferma.""")
    if nozzle_h:
      cal_steps += f"""
3. Altezza dell'ugello (primo layer): segue da sola le calibrazioni rapida e completa, oppure da sola con
   *{menu} → Altezza ugello*, con la sonda **ancora agganciata** all'inizio:
   - conferma la voce: piano a 60 °C, `G28`, l'effettore si ferma a 25 mm al centro e compare **Togli la sonda**.
   - **Togli la sonda** (sporge circa 19 mm sotto l'ugello), poi tocca/premi per continuare: l'ugello scende a Z0 al centro.
   - Il menu resta quello normale (la voce ferma il timer di stampa con `M77`). Con un foglio di carta sotto l'ugello
     apri *{menu} → {adv.get('CUSTOM_MENU_MAIN_ZOFFSET_DESC', '"Regola altezza ugello"').strip('"')}*: una schermata con **−** e **+**
     (babystep Z, 0,0125 mm per tocco, aggiorna l'offset della sonda `M851`). Tocca finché la carta frena
     leggermente, poi torna indietro.
   - Poi scegli *{menu} → Salva altezza ugello*: `M500`, l'effettore sale a 50 mm, piano spento, bip.
   - La stessa regolazione si può fare durante la prima stampa con il babystep Z, poi *Salva altezza ugello* o `M500`."""
    else:
      cal_steps += """
3. Controlla la prima stampa e, se serve, correggi l'altezza con il babystep Z (aggiorna l'offset sonda, poi `M500`)."""
  else:
    cal_steps = """2. Calibrazione delta: `G28` e poi `G33` (con la sonda montata), quindi `M500`.
3. Mesh UBL: `G29 P1`, `G29 P3`, `G29 S1` per salvarla, poi `M500`."""
  langs = [d.get("LCD_LANGUAGE")] + [adv[k] for k in ("LCD_LANGUAGE_2", "LCD_LANGUAGE_3", "LCD_LANGUAGE_4", "LCD_LANGUAGE_5") if k in adv]
  names = {"it": "italiano", "en": "inglese", "fr": "francese", "de": "tedesco", "es": "spagnolo"}
  if len(langs) > 1:
    notes.append(f"- **Lingua:** {names.get(langs[0], langs[0])} di default; selezionabili dal menu (voce *Lingua*/*Language*) o con `M414 S<n>`: "
                 + ", ".join(f"{i} = {names.get(l, l)}" for i, l in enumerate(langs))
                 + (". La scelta viene salvata da sola." if "LCD_LANGUAGE_AUTO_SAVE" in adv else ". Salvala con `M500`."))
  else:
    notes.append(f"- **Lingua:** solo {names.get(langs[0], langs[0])}.")
  tried = ON_PRINTER.get(branch)
  if not tried:
    notes.append("- **Prove:** questa variante non è mai stata provata su una stampante reale, solo compilata.")
  elif head.startswith(tried[0]):
    notes.append(f"- **Prove:** questa build è installata sulla mia Q5 dal {tried[1]}.")
  else:
    notes.append(f"- **Prove:** questa build non è ancora stata provata sulla stampante. L'ultima installata sulla mia Q5 è `{tried[0]}` ({tried[1]}).")

  return f"""# FLSUN Q5 — Marlin, {title_drv}, {ui}

Firmware Marlin per FLSUN Q5 (delta) con scheda MKS Robin Nano v1.x e schermo touch MKS TFT32 da 3,2".

{warn}
## Hardware compatibile

| Componente | Valore |
| --- | --- |
| Scheda | MKS Robin Nano v1.0–v1.2 (STM32F103). **Non** per la v1.3 (STM32F407) |
| Driver X/Y/Z | {drv_label(xyz_drv)} (originali) |
| Driver estrusore | {e_drv_txt} |
| Schermo | MKS TFT32, 320x240, touch — interfaccia **{ui}** |
| Sonda | fissa (`FIX_MOUNTED_PROBE`), livellamento UBL |

## Impostazioni principali

Lette da `Marlin/Configuration.h` del branch `{branch}`.

| Impostazione | Valore | Origine |
| --- | --- | --- |
| Passi X/Y/Z | 80 passi/mm | esempio Marlin = FLSUN |
| Passi estrusore | {steps} passi/mm | FLSUN `EXT0_STEPS_PER_MM` |
| Verso estrusore (`INVERT_E0_DIR`) | {e_inv_txt} | firmware FLSUN (`EXT0_INVERSE`) |
| Accelerazione max estrusore | {accel[3]} mm/s² | FLSUN "E_250" `MAX_ACCELERATION_EXT0` |
| Accelerazione max X/Y/Z | {accel[0]} mm/s² | esempio Marlin |
| Asta diagonale | {rod} mm | esempio Marlin = FLSUN |
{geo_row}
| Seriale | {d['BAUDRATE']} baud | esempio Marlin |

Base: esempio ufficiale `config/examples/delta/FLSUN/Q5-nano_v1` del repository MarlinFirmware/Configurations.

## Build

| Voce | Valore |
| --- | --- |
| Marlin | `{BASE_BRANCH}` @ `{base[:10]}` |
| Branch locale | `{branch}` @ `{head[:10]}` |
| Ambiente PlatformIO | `{ENV}` |
| Data build | {built} |
| RAM | {ram} |
| Flash | {flash} |
| File | `{FLASH_NAME}`, {it_int(size)} byte |
| SHA-256 | `{sha}` |

Ogni variante si compila nel proprio worktree (`D:\\GITHUB\\Marlin-q5\\<branch>`). Per ricompilarle tutte e rigenerare questi file:

```powershell
& "$env:LOCALAPPDATA\\Programs\\Python\\Python312\\python.exe" D:\\GITHUB\\Marlin-q5\\firmware\\tools\\make_leggimi.py --build
```

## Come flashare

1. Copia `{FLASH_NAME}` nella cartella principale di una microSD (FAT32), **senza rinominarlo**. Non servono `mks_font`, `mks_pic` né `robin_nano_config.txt`: sono del firmware originale FLSUN e Marlin li ignora.
2. Inserisci la SD a stampante spenta e accendila. Il bootloader carica il firmware in pochi secondi, poi parte Marlin.
3. Se il flash riesce, di solito il file sulla SD viene rinominato. Per tornare al firmware FLSUN basta rifare lo stesso con il suo `Robin_nano.bin`.

## Dopo il primo avvio

1. `M502` poi `M500`: carica i valori di questo firmware al posto di quelli rimasti in memoria.""" + ("""
   La geometria delta e l'offset sonda di questo firmware sono quelli calibrati su questa Q5 il 12/12/2026.
   Se la memoria ha già quei valori (aggiornamento da una build precedente di questo fork) **salta questo passo**,
   ma controllali con `M503`: il flash del 13/12/2026 ha riportato la memoria ai valori di fabbrica.
   `M502` azzera anche la mesh UBL attiva: la copia nello slot 0 resta, ricaricala con `G29 L0`, `G29 A` e `M500`.
   `M502` azzera anche la calibrazione del touch: subito dopo rifalla (*8 Calibra touch* o `M995`), altrimenti i tocchi
   possono attivare la voce sbagliata.
   Se la meccanica o il piano sono cambiati, rifai i punti 2 e 3.""" if calibrated else "") + f"""
{cal_steps}
""" + (f"""4. PID: *{menu} → Tarature automatiche → 6 PID ugello* e *7 PID piano* (già inclusi in *2 Flusso completo*);
   i valori si vedono e si correggono in *Tarature manuali → 5 PID: valori*.""" if q5menu else
"""4. PID: `M303 E0 S210 C8 U1` (ugello) e `M303 E-1 S60 C8 U1` (piano), poi `M500`.""") + f"""
5. Test estrusore: scalda l'ugello, segna il filamento a 120 mm, estrudi 100 mm con `G91` e `G1 E100 F100`.
   - Se il filamento torna indietro, il verso è sbagliato.
   - Se entra una lunghezza diversa da 100 mm: nuovi passi = {steps} × 100 / mm entrati, poi """ + (
     f"*{menu} → Tarature manuali → 6 E-steps* e *7 Salva impostazioni* (o `M92 E<valore>` e `M500`)." if q5menu else
     "`M92 E<valore>` e `M500`.") + """

## Note

""" + "\n".join(notes) + "\n", stale


def main():
  ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  ap.add_argument("--build", action="store_true", help="rebuild every variant before writing")
  args = ap.parse_args()
  if args.build:
    build_all()
  for folder, branch in VARIANTS.items():
    text, stale = render(folder, branch)
    (FIRMWARE / folder / "LEGGIMI.md").write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {folder}/LEGGIMI.md" + ("  [STALE build]" if stale else ""))
    quick = FIRMWARE / "QUICKCONFIG.md"
    if quick.exists():
      shutil.copyfile(quick, FIRMWARE / folder / "QUICKCONFIG.md")
  for folder, branch in DIAG.items():
    text, stale = render_diag(folder, branch)
    (FIRMWARE / folder / "LEGGIMI.md").write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {folder}/LEGGIMI.md" + ("  [STALE build]" if stale else ""))


if __name__ == "__main__":
  main()

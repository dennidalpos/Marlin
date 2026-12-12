"""Keep the dennidalpos/Marlin fork up to date with public Marlin.

Steps:
  1. fetch `upstream` (MarlinFirmware/Marlin) and `origin` (the fork);
  2. fast-forward the local `bugfix-2.1.x` to upstream/bugfix-2.1.x (it is never edited);
  3. rebase the printer branches in STACK onto their new parent, in order;
  4. push bugfix-2.1.x and the printer branches to the fork (printer branches with
     --force-with-lease, since a rebase rewrites them);
  5. with --build, rebuild every firmware with firmware/tools/make_leggimi.py --build.

If a rebase conflicts, that rebase is aborted and nothing is pushed: bugfix-2.1.x and the
branches already rebased stay updated, the conflicting branch and the ones after it are
untouched. Rebase that branch by hand (the script prints the command), then run it again:
it carries on with the remaining branches.

Usage, from the Marlin checkout (Python with PlatformIO only needed for --build):
  python firmware/tools/sync_fork.py --dry-run   show what would change, touch nothing
  python firmware/tools/sync_fork.py             update and push
  python firmware/tools/sync_fork.py --no-push   update locally only
  python firmware/tools/sync_fork.py --build     update, push, rebuild the firmware

A new printer: add its branches to STACK as (branch, parent), parents first.
The master copy of this script is on the fork's `fork-tools` branch.
"""
import argparse
import subprocess
import sys
from pathlib import Path

BASE = "bugfix-2.1.x"
UPSTREAM = "upstream"   # MarlinFirmware/Marlin, push disabled
FORK = "origin"         # dennidalpos/Marlin

# (branch, parent). Parents must come before their children.
STACK = [
  ("flsun-q5",              BASE),
  ("flsun-q5-colorui",      "flsun-q5"),
  ("flsun-q5-4tmc",         "flsun-q5"),
  ("flsun-q5-4tmc-colorui", "flsun-q5-colorui"),
]


def git(*args, check=True):
  r = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, encoding="utf-8")
  if check and r.returncode:
    sys.exit(f"git {' '.join(args)} failed:\n{r.stdout}{r.stderr}")
  return r


def rev(ref):
  r = git("rev-parse", "--verify", "--quiet", ref + "^{commit}", check=False)
  return r.stdout.strip() or None


def count(a, b):
  return int(git("rev-list", "--count", f"{a}..{b}").stdout)


def is_ancestor(a, b):
  return git("merge-base", "--is-ancestor", a, b, check=False).returncode == 0


def old_base(branch, parent):
  """Commit of `parent` that `branch` currently sits on (fork point if parent was rebased)."""
  tip = rev(parent)
  if is_ancestor(tip, branch):
    return tip
  fp = git("merge-base", "--fork-point", parent, branch, check=False).stdout.strip()
  if fp:
    return fp
  sys.exit(f"{branch} is not based on {parent} and its fork point is unknown: fix the stack by hand.")


def main():
  ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
  ap.add_argument("--dry-run", action="store_true", help="show what would change, touch nothing")
  ap.add_argument("--no-push", action="store_true", help="do not push to the fork")
  ap.add_argument("--build", action="store_true", help="rebuild the firmware afterwards")
  opt = ap.parse_args()

  if git("status", "--porcelain", "--untracked-files=no").stdout.strip():
    sys.exit("The working tree has uncommitted changes: commit or stash them first.")
  start = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
  if start == "HEAD":
    sys.exit("Detached HEAD: check out a branch first.")

  print(f"Fetching {UPSTREAM} and {FORK}...")
  git("fetch", "--quiet", UPSTREAM, BASE)
  git("fetch", "--quiet", "--prune", FORK)

  up = rev(f"{UPSTREAM}/{BASE}")
  base_old = rev(BASE)
  if not is_ancestor(base_old, up):
    sys.exit(f"{BASE} has commits that are not in {UPSTREAM}/{BASE}: it must stay identical to Marlin.")
  new = count(base_old, up)
  print(f"{BASE}: {new} new Marlin commit(s) ({base_old[:10]} -> {up[:10]})")

  tips = {b: rev(b) for b, _ in STACK}
  bases = {}
  for b, parent in STACK:
    if not tips[b]:
      sys.exit(f"Branch {b} does not exist locally.")
    bases[b] = old_base(b, parent)
    print(f"  {b}: {count(bases[b], tips[b])} own commit(s) on {parent}")

  if opt.dry_run:
    for b in [BASE] + [b for b, _ in STACK]:
      remote = rev(f"{FORK}/{b}")
      state = "missing on fork" if not remote else ("in sync" if remote == tips[b] else "differs from fork")
      print(f"  fork {b}: {state}")
    print("Dry run: nothing changed.")
    return

  # 1. Base: fast-forward only.
  if new:
    if start == BASE:
      git("merge", "--quiet", "--ff-only", up)
    else:
      git("branch", "--force", BASE, up)

  # 2. Printer branches, parents first.
  done = []
  for b, parent in STACK:
    old_parent, new_parent = bases[b], rev(parent)
    if old_parent == new_parent:
      continue
    print(f"Rebasing {b} onto {parent}...")
    r = git("rebase", "--quiet", "--onto", new_parent, old_parent, b, check=False)
    if r.returncode:
      conflicts = git("diff", "--name-only", "--diff-filter=U", check=False).stdout.split()
      git("rebase", "--abort", check=False)
      git("checkout", "--quiet", start, check=False)
      sys.exit(f"Conflict while rebasing {b} onto {parent} ({', '.join(conflicts) or 'see git'}).\n"
               f"Nothing pushed. Updated: {', '.join([BASE] + done)}. Untouched: {b} and later branches.\n"
               f"Resolve it by hand:\n"
               f"  git rebase --onto {parent} {old_parent[:10]} {b}\n"
               f"  (fix the files, git add, git rebase --continue)\n"
               f"then run this script again.")
    done.append(b)
  git("checkout", "--quiet", start)

  # 3. Push.
  if opt.no_push:
    print("Not pushed (--no-push).")
  else:
    args = ["push", "--quiet", FORK, f"{BASE}:{BASE}"]
    for b, _ in STACK:
      remote = rev(f"{FORK}/{b}") or ""
      args += [f"--force-with-lease={b}:{remote}", f"+{b}:{b}"]
    r = git(*args, check=False)
    if r.returncode:
      sys.exit(f"Push failed (local branches are updated):\n{r.stdout}{r.stderr}")
    print(f"Pushed {BASE} and {len(STACK)} printer branch(es) to {FORK}.")

  for b, _ in STACK:
    print(f"  {b}: {tips[b][:10]} -> {rev(b)[:10]}")

  # 4. Firmware.
  if opt.build:
    tool = REPO / "firmware" / "tools" / "make_leggimi.py"
    if not tool.exists():
      sys.exit(f"{tool} not found: build skipped.")
    print("Rebuilding the firmware...")
    sys.exit(subprocess.run([sys.executable, str(tool), "--build"], cwd=REPO).returncode)


REPO = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                           text=True).stdout.strip() or ".")

if __name__ == "__main__":
  main()

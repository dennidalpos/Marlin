"""Keep the dennidalpos/Marlin fork up to date with public Marlin.

Layout (one repository, several git worktrees):
  D:\\GITHUB\\Marlin                  main checkout, always on bugfix-2.1.x (public Marlin, never edited)
  D:\\GITHUB\\Marlin-q5\\<branch>      one worktree per printer branch, where its firmware is built
  D:\\GITHUB\\Marlin-q5\\fork-tools    this branch (master copy of the tools)
  D:\\GITHUB\\Marlin-q5\\firmware      bins, logs and docs, not in git; tool copies in firmware\\tools

Default run:
  1. fetch `upstream` (MarlinFirmware/Marlin) and `origin` (the fork);
  2. fast-forward `bugfix-2.1.x` to upstream/bugfix-2.1.x in the worktree that has it checked out
     (local edits are kept; git refuses if the update would overwrite them);
  3. push bugfix-2.1.x to the fork.
  The printer branches are not touched: realign them when you choose, with --rebase.

--rebase also rebases every printer branch in STACK onto its parent, parents first, inside its own
worktree (which must have no uncommitted changes), then pushes them with --force-with-lease.
If a rebase conflicts it is aborted and nothing is pushed: the branches already rebased stay
rebased, the conflicting one and the ones after it are untouched. Rebase it by hand in its
worktree (the script prints the command), then run again: it carries on with the rest.

If a pre-push hook looks for personal data, the authors' emails in public Marlin would block the push.
The findings already reviewed are listed in .sbcheck-ignore, a local file never committed, in the
bugfix-2.1.x worktree. The hook reads the list only from the index, so the script pushes from that
worktree and stages the list just for the push; the hook stays on and still blocks anything else.
A list that is already staged (by you, or by a run that was killed) is used, left there and reported.

--build rebuilds every firmware afterwards with make_leggimi.py --build.

Usage, from anywhere (Python with PlatformIO only needed for --build):
  python sync_fork.py --dry-run           show what would change, touch nothing
  python sync_fork.py                     update bugfix-2.1.x and push it
  python sync_fork.py --rebase            also realign and push the printer branches
  python sync_fork.py --rebase --build    ... and rebuild the firmware
  python sync_fork.py --no-push           update locally only

A new printer: create its worktree (git worktree add ..\\Marlin-q5\\<branch> -b <branch> <parent>)
and add (branch, parent) to STACK, parents first.
The master copy of this script is on the fork's `fork-tools` branch.
"""
import argparse
import signal
import subprocess
import sys
import time
from pathlib import Path

BASE = "bugfix-2.1.x"
UPSTREAM = "upstream"   # MarlinFirmware/Marlin, push disabled
FORK = "origin"         # dennidalpos/Marlin
REVIEWED = ".sbcheck-ignore"  # findings of the pre-push hook already reviewed: local, never committed

# (branch, parent). Parents must come before their children.
STACK = [
  ("flsun-q5-colorui",      BASE),
  ("flsun-q5-4tmc-colorui", "flsun-q5-colorui"),
]

HERE = Path(__file__).resolve().parent


def find_repo():
  """A worktree of the Marlin repository: this script's own, the current folder, or the layout."""
  for p in (HERE, Path.cwd(), HERE.parent.parent / "fork-tools", HERE.parent.parent.parent / "Marlin"):
    if p.is_dir():
      r = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=p, capture_output=True, text=True)
      if r.returncode == 0:
        return Path(r.stdout.strip())
  sys.exit("No Marlin git worktree found: run this script from inside one.")


def git(*args, check=True, cwd=None):
  r = subprocess.run(["git", *args], cwd=cwd or REPO, capture_output=True, text=True, encoding="utf-8")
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


def worktrees():
  """Branch -> path of the worktree that has it checked out."""
  out, path = {}, None
  for line in git("worktree", "list", "--porcelain").stdout.splitlines():
    if line.startswith("worktree "):
      path = Path(line[len("worktree "):])
    elif line.startswith("branch refs/heads/"):
      out[line[len("branch refs/heads/"):]] = path
  return out


def dirty(path):
  return git("status", "--porcelain", "--untracked-files=no", cwd=path).stdout.strip()


def old_base(branch, parent):
  """Commit of `parent` that `branch` currently sits on (fork point if parent was rebased), or None."""
  tip = rev(parent)
  if is_ancestor(tip, branch):
    return tip
  if parent == BASE:  # Only ever fast-forwarded: no need for the reflog, whose entries expire
    return git("merge-base", parent, branch, check=False).stdout.strip() or None
  return git("merge-base", "--fork-point", parent, branch, check=False).stdout.strip() or None


def staged(path):
  """Is the reviewed list in the index of `path`? Yes also when git cannot tell."""
  return git("ls-files", "--error-unmatch", "--", REVIEWED, cwd=path, check=False).returncode != 1


def unstage(path):
  """Take the list out of the index, nothing else. False, with the command to run, if it stays there."""
  handler = signal.signal(signal.SIGINT, signal.SIG_IGN)  # A second Ctrl+C must not stop this
  try:
    for _ in range(5):  # Another git may hold index.lock for a moment
      if not staged(path):
        return True
      r = git("update-index", "--force-remove", "--", REVIEWED, cwd=path, check=False)
      if r.returncode == 0:
        return True
      time.sleep(1)
  finally:
    signal.signal(signal.SIGINT, handler)
  print(f"\n*** WARNING: {REVIEWED} is STILL STAGED in {path}: do not commit there.\n{r.stderr}"
        f"*** Fix it with: git -C \"{path}\" reset -- {REVIEWED}\n", file=sys.stderr)
  return False


def push(args, where):
  """git push, from the worktree `where` and with its reviewed list staged meanwhile, if it has one."""
  clean = True
  if not where or not (where / REVIEWED).is_file():
    r = git(*args, check=False)
  elif staged(where):
    print(f"{REVIEWED} was already staged in {where}: left as it is.\n"
          f"  If an interrupted run left it there: git -C \"{where}\" reset -- {REVIEWED}")
    r = git(*args, cwd=where, check=False)
  else:
    try:
      r = git("update-index", "--add", "--", REVIEWED, cwd=where, check=False)
      if r.returncode == 0:
        r = git(*args, cwd=where, check=False)
    finally:
      clean = unstage(where)
  if r.returncode:
    sys.exit(f"Push failed (local branches are updated):\n{r.stdout}{r.stderr}")
  if not clean:
    sys.exit("Pushed, but the index needs the fix above.")


def main():
  ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
  ap.add_argument("--dry-run", action="store_true", help="show what would change, touch nothing")
  ap.add_argument("--rebase", action="store_true", help="also realign and push the printer branches")
  ap.add_argument("--no-push", action="store_true", help="do not push to the fork")
  ap.add_argument("--build", action="store_true", help="rebuild the firmware afterwards")
  opt = ap.parse_args()

  wt = worktrees()

  print(f"Fetching {UPSTREAM} and {FORK}...")
  git("fetch", "--quiet", UPSTREAM, BASE)
  git("fetch", "--quiet", "--prune", FORK)

  up = rev(f"{UPSTREAM}/{BASE}")
  base_old = rev(BASE)
  if not base_old:
    sys.exit(f"Branch {BASE} does not exist locally.")
  if not is_ancestor(base_old, up):
    sys.exit(f"{BASE} has commits that are not in {UPSTREAM}/{BASE}: it must stay identical to Marlin.")
  new = count(base_old, up)
  where = wt.get(BASE)
  print(f"{BASE}: {new} new Marlin commit(s) ({base_old[:10]} -> {up[:10]})"
        + (f", checked out in {where}" if where else ", not checked out"))

  tips = {b: rev(b) for b, _ in STACK}
  bases = {}
  for b, parent in STACK:
    if not tips[b]:
      sys.exit(f"Branch {b} does not exist locally.")
    bases[b] = old_base(b, parent)
    if not bases[b] and opt.rebase:
      sys.exit(f"{b} is not based on {parent} and its fork point is unknown: fix the stack by hand.")
    own = f"{count(bases[b], tips[b])} own commit(s)" if bases[b] else "unknown fork point"
    print(f"  {b}: {own} on {parent}, {count(b, parent)} behind it"
          + (f", worktree {wt[b]}" if b in wt else ", NO worktree"))

  if opt.dry_run:
    for b in [BASE] + [b for b, _ in STACK]:
      remote = rev(f"{FORK}/{b}")
      state = "missing on fork" if not remote else ("in sync" if remote == rev(b) else "differs from fork")
      print(f"  fork {b}: {state}")
    print("Dry run: nothing changed.")
    return

  # 1. Base: fast-forward only.
  if new:
    if where:
      r = git("merge", "--quiet", "--ff-only", up, cwd=where, check=False)
      if r.returncode:
        sys.exit(f"Fast-forward of {BASE} in {where} failed (local changes in the way?):\n{r.stdout}{r.stderr}")
    else:
      git("branch", "--force", BASE, up)

  # 2. Printer branches, parents first, each in its own worktree.
  done = []
  if opt.rebase:
    for b, _ in STACK:
      if b not in wt:
        sys.exit(f"{b} has no worktree: git worktree add ..\\Marlin-q5\\{b} {b}")
      if dirty(wt[b]):
        sys.exit(f"{wt[b]} has uncommitted changes: commit or stash them first.")
    for b, parent in STACK:
      old_parent, new_parent = bases[b], rev(parent)
      if old_parent == new_parent:
        continue
      print(f"Rebasing {b} onto {parent} in {wt[b]}...")
      r = git("rebase", "--quiet", "--onto", new_parent, old_parent, cwd=wt[b], check=False)
      if r.returncode:
        conflicts = git("diff", "--name-only", "--diff-filter=U", cwd=wt[b], check=False).stdout.split()
        git("rebase", "--abort", cwd=wt[b], check=False)
        sys.exit(f"Conflict while rebasing {b} onto {parent} ({', '.join(conflicts) or 'see git'}).\n"
                 f"Nothing pushed. Updated: {', '.join([BASE] + done)}. Untouched: {b} and later branches.\n"
                 f"Resolve it by hand in {wt[b]}:\n"
                 f"  git rebase --onto {parent} {old_parent[:10]}\n"
                 f"  (fix the files, git add, git rebase --continue)\n"
                 f"then run this script again with --rebase.")
      done.append(b)

  # 3. Push.
  if opt.no_push:
    print("Not pushed (--no-push).")
  else:
    args = ["push", "--quiet", FORK, f"{BASE}:{BASE}"]
    if opt.rebase:
      for b, _ in STACK:
        remote = rev(f"{FORK}/{b}") or ""
        args += [f"--force-with-lease={b}:{remote}", f"+{b}:{b}"]
    push(args, where)
    print(f"Pushed {BASE}" + (f" and {len(STACK)} printer branch(es)" if opt.rebase else "") + f" to {FORK}.")

  for b, _ in STACK:
    print(f"  {b}: {tips[b][:10]} -> {rev(b)[:10]}")

  # 4. Firmware.
  if opt.build:
    candidates = [HERE / "make_leggimi.py", HERE / "tools" / "q5" / "make_leggimi.py",
                  HERE.parent / "firmware" / "tools" / "make_leggimi.py"]
    tool = next((c for c in candidates if c.exists()), None)
    if not tool:
      sys.exit("make_leggimi.py not found: build skipped.")
    print(f"Rebuilding the firmware with {tool}...")
    sys.exit(subprocess.run([sys.executable, str(tool), "--build"]).returncode)


REPO = find_repo()

if __name__ == "__main__":
  main()

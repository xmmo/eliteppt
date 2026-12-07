"""Apply officecli's suggested heights for text-overflow issues, with persistence verification.

Usage:
  python fix_overflows.py DECK.pptx [--rounds 2]

Reads `officecli view DECK issues --json`, sets height=suggest.height on each overflow
shape, re-checks, and repeats up to --rounds. Exits non-zero if issues remain.
Requires: officecli on PATH.
"""
import argparse
import json
import re
import subprocess
import sys


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        sys.exit("command failed: %s\n%s" % (" ".join(cmd), p.stderr or p.stdout))
    return p.stdout


def issues(deck):
    doc = json.loads(run(["officecli", "view", deck, "issues", "--json"]))
    return doc["data"]["issues"]


def cm(v):
    return float(str(v).strip().removesuffix("cm"))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("deck")
    ap.add_argument("--rounds", type=int, default=2)
    a = ap.parse_args()

    for rnd in range(1, a.rounds + 1):
        items = issues(a.deck)
        ops = []
        for it in items:
            m = re.search(r"suggest\.height=([\d.]+)cm", it.get("message", ""))
            if m and it.get("path"):
                ops.append({"command": "set", "path": it["path"], "props": {"height": m.group(1) + "cm"}})
        if not ops:
            print("round %d: %d issue(s), none height-fixable" % (rnd, len(items)))
            break
        batch = json.dumps(ops, ensure_ascii=False)
        for attempt in (1, 2):
            run(["officecli", "batch", a.deck, "--commands", batch, "--json"])
            run(["officecli", "save", a.deck])
            got = json.loads(run(["officecli", "get", a.deck, ops[0]["path"], "--json"]))
            if abs(cm(got["data"]["results"][0]["format"].get("height", "-1cm"))
                   - cm(ops[0]["props"]["height"])) < 0.02:
                break
            print("attempt %d did not persist; retrying" % attempt)
        print("round %d: applied %d height fix(es)" % (rnd, len(ops)))
    left = issues(a.deck)
    print("remaining issues: %d" % len(left))
    for it in left:
        print("  %s %s" % (it["path"], it.get("message", "")))
    sys.exit(1 if left else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Pick which OpenCode model writes the per-round reports (saved in loop/report_model.txt).
Usage: set_report_model.py            -> numbered menu
       set_report_model.py <model-id> -> set directly (e.g. opencode/flint-v1.1-free)"""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(ROOT, "loop", "report_model.txt")
cur = open(F).read().strip() if os.path.isfile(F) else "opencode/muse-ember-1.1-free"
if len(sys.argv) > 1:
    choice = sys.argv[1]
else:
    out = subprocess.run("opencode models", capture_output=True, text=True, shell=True).stdout.split()
    free = [m for m in out if m.startswith("opencode/") or m.startswith("gufo/")]
    print("Current report model:", cur, "\nFree / local models (no Claude tokens):")
    for i, m in enumerate(free, 1):
        print(f"  {i:2d}. {m}" + ("   <- current" if m == cur else ""))
    s = input("Number (or Enter to keep): ").strip()
    if not s:
        sys.exit(0)
    choice = free[int(s) - 1]
if choice.startswith("claude"):
    sys.exit("Refusing: Claude models use your plan tokens. Pick an opencode/ or gufo/ model.")
open(F, "w").write(choice + "\n")
print("Report model set to", choice)

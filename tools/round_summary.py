#!/usr/bin/env python3
"""Plain-English round report written by a FREE OpenCode model (no Claude tokens).
Model = env FS_REPORT_MODEL, else loop/report_model.txt, else opencode/muse-ember-1.1-free.
Change it with "Set report model.cmd". Writes loop/reports/round-NNN.md and prepends the summary to loop/latest_report.md.
Never fails the loop."""
import argparse, os, re, subprocess, sys, tempfile

DEFAULT = "opencode/muse-ember-1.1-free"

def tail(path, n):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read().splitlines()[-n:]
    except OSError:
        return []

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--timeout", type=int, default=240)
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    loop = os.path.join(root, "loop")
    mf = os.path.join(loop, "report_model.txt")
    model = os.environ.get("FS_REPORT_MODEL") or (open(mf).read().strip() if os.path.isfile(mf) else "") or DEFAULT
    log = [l for l in tail(os.path.join(loop, "runner.log"), 400) if re.search(r"Round %d\b" % a.round, l)]
    scores = tail(os.path.join(loop, "scores.csv"), 6)
    notes = tail(os.path.join(loop, "progress.md"), 40)
    prompt = ("You write short status reports for a game-dev owner. Plain text only, no tools, no file edits.\n"
              "Write a report of round %d of an automated loop that builds a Dragon Ball Sparking-style fighting game "
              "('Fighting Spirit', Unreal 5.9) and tries to match a reference photo of its Training Yard.\n"
              "Format: 1 line verdict (kept or thrown away, score vs best, critic /10); then 3-5 bullets of what changed and why "
              "it matters; then 1 line on what is next. Max 130 words. Use only facts below; do not invent numbers. "
              "The 'script score' (0-100 pixel compare) and the 'critic' (0-10 AI judge) are different things.\n\n"
              "=== runner log lines for this round ===\n%s\n\n=== last score rows (time,round,job,verdict,score,best,critic) ===\n%s\n\n=== agent's progress notes (tail) ===\n%s\n"
              % (a.round, "\n".join(log), "\n".join(scores), "\n".join(notes)))
    summary, err = "", ""
    try:
        exe = "opencode"
        # The multi-line prompt goes in as an attached file: newlines in a command-line arg get cut by cmd.exe.
        tmp = os.path.join(tempfile.gettempdir(), "fs_report_round_%d.md" % a.round)
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(prompt)
        cp = subprocess.run([exe, "run", "-m", model, "--title", "fs report round %d" % a.round, "--archived",
                             "-f", tmp, "Follow the instructions in the attached file and reply with the report only."],
                            capture_output=True, text=True, encoding="utf-8", errors="replace",
                            timeout=a.timeout, cwd=tempfile.gettempdir(), shell=(os.name == "nt"))
        summary = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", cp.stdout or "").strip()
        err = (cp.stderr or "")[-300:]
    except Exception as e:  # noqa: BLE001 - reports never break the loop
        err = str(e)[:300]
    if not summary:
        summary = "(report model %s returned nothing%s; raw notes below)" % (model, ": " + err if err else "")
    pic = os.path.join(loop, "pictures", "round-%03d.png" % a.round)
    body = "# Round %d report\n\n_Written by %s_\n\n%s\n\n![round pictures](%s)\n" % (a.round, model, summary, pic)
    os.makedirs(os.path.join(loop, "reports"), exist_ok=True)
    with open(os.path.join(loop, "reports", "round-%03d.md" % a.round), "w", encoding="utf-8") as f:
        f.write(body)
    lr = os.path.join(loop, "latest_report.md")
    old = open(lr, encoding="utf-8").read() if os.path.isfile(lr) else ""
    with open(lr, "w", encoding="utf-8") as f:
        f.write(body + "\n---\n" + old)
    print("report ->", os.path.join(loop, "reports", "round-%03d.md" % a.round), "model", model)

if __name__ == "__main__":
    main()

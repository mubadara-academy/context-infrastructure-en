#!/usr/bin/env python3
"""Run a job from jobs/ with your AI tool and save the answer as a file.

python3 tools/run_job.py daily-review --dry-run   show the text that would be sent
python3 tools/run_job.py daily-review             run it once
python3 tools/run_job.py --status                 see when each job last worked

The AI only needs to read files. This script saves its answer in notes/jobs/.
Choose your AI tool in tools/config.json first. See tools/README.md.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROTECTED = ["AGENTS.md", "CLAUDE.md", "USER.md", "BEHAVIOR.md", "names.md", "perspectives.md",
             "skills", "principles", "jobs", "tools"]


def read_job(path):
    """Return (settings, text). Settings are the 'key: value' lines between two --- lines."""
    text = path.read_text(encoding="utf-8")
    settings = {}
    if text.startswith("---\n") and "\n---\n" in text[4:]:
        head, text = text[4:].split("\n---\n", 1)
        for line in head.splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                settings[key.strip()] = value.strip()
    return settings, text.strip()


def fingerprint(root):
    found = {}
    for name in PROTECTED:
        place = root / name
        files = [place] if place.is_file() else sorted(place.rglob("*")) if place.is_dir() else []
        for f in files:
            if f.is_file() and "__pycache__" not in f.parts:
                found[str(f.relative_to(root))] = hashlib.sha256(f.read_bytes()).hexdigest()
    return found


def log(root, job, result, note=""):
    place = root / "notes" / "jobs" / "log.csv"
    place.parent.mkdir(parents=True, exist_ok=True)
    new = not place.exists()
    with place.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["time", "job", "result", "note"])
        w.writerow([dt.datetime.now().isoformat(timespec="seconds"), job, result, note])


def status(root):
    last_ok, last = {}, {}
    place = root / "notes" / "jobs" / "log.csv"
    if place.exists():
        with place.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                last[row["job"]] = row
                if row["result"] == "ok":
                    last_ok[row["job"]] = row
    problems = 0
    for path in sorted((root / "jobs").glob("*.md")):
        if path.name == "README.md":
            continue
        job, every = path.stem, int(read_job(path)[0].get("every_days", "1"))
        if job not in last:
            print(f"{job}: has not run yet")
            continue
        ok = last_ok.get(job)
        late = not ok or dt.datetime.now() - dt.datetime.fromisoformat(ok["time"]) > dt.timedelta(days=every, hours=6)
        failed = last[job]["result"] != "ok"
        problems += late or failed
        word = "FAILED" if failed else "LATE" if late else "ok"
        print(f"{job}: {word}, last success {ok['time'] if ok else 'never'} {last[job]['note']}".rstrip())
    return 1 if problems else 0


def run(root, job, again=False, dry=False, today=None):
    path = root / "jobs" / f"{job}.md"
    if not path.is_file() or path.parent != root / "jobs":
        print(f"There is no job called {job} in jobs/.", file=sys.stderr)
        return 2
    today = today or dt.date.today().isoformat()
    settings, text = read_job(path)
    prompt = text.replace("{date}", today)
    if dry:
        print(prompt)
        return 0
    if re.search(r"\[[^\]]{2,}\](?!\()", re.sub(r"`[^`]*`", "", prompt)):
        print(f"Open jobs/{job}.md and replace the text in [brackets] first.", file=sys.stderr)
        return 2
    target = root / "notes" / "jobs" / job / f"{today}.md"
    if target.exists() and not again:
        print(f"Already done today: {target.relative_to(root)}. Add --again to repeat it.")
        return 0
    config = json.loads((root / "tools" / "config.json").read_text(encoding="utf-8"))
    choice = config.get("agents", {}).get(config.get("agent", ""), {})
    command = list(choice.get("web" if settings.get("web") == "yes" else "files") or [])
    if not command:
        print("No AI tool is set. Open tools/README.md and follow the setup.", file=sys.stderr)
        return 2
    name = command[0]
    command[0] = shutil.which(name) or name
    before = fingerprint(root)
    with tempfile.TemporaryDirectory() as temp:
        file = Path(temp) / "prompt.txt"
        file.write_text(prompt, encoding="utf-8")
        sent = None if "{prompt_file}" in command else prompt
        command = [str(file) if part == "{prompt_file}" else part for part in command]
        try:
            done = subprocess.run(command, input=sent or "", text=True, encoding="utf-8", capture_output=True,
                                  cwd=root, timeout=60 * int(config.get("time_limit_minutes", 20)))
            error = "" if done.returncode == 0 else (done.stderr.strip() or done.stdout.strip() or f"exit code {done.returncode}")
            answer = done.stdout.strip()
        except OSError:
            error, answer = f"could not start the command: {name}", ""
        except subprocess.TimeoutExpired:
            error, answer = "took longer than the time limit", ""
    after = fingerprint(root)
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    if changed:
        error = "files that need your approval were changed: " + ", ".join(changed)
    if not error and not answer:
        error = "the AI returned an empty answer"
    if error:
        error = " ".join(error.split())[:300]
        log(root, job, "failed", error)
        print(f"{job} failed: {error}", file=sys.stderr)
        return 1
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(answer + "\n", encoding="utf-8")
    log(root, job, "ok")
    print(f"Saved: {target.relative_to(root)}")
    return 0


def main():
    p = argparse.ArgumentParser(description="Run a job from jobs/ and save the answer.")
    p.add_argument("job", nargs="?")
    p.add_argument("--dry-run", action="store_true", help="show the text only")
    p.add_argument("--again", action="store_true", help="repeat a job already done today")
    p.add_argument("--status", action="store_true", help="show when each job last worked")
    a = p.parse_args()
    if a.status:
        return status(ROOT)
    if not a.job:
        p.error("give the name of a job, or use --status")
    return run(ROOT, a.job, a.again, a.dry_run)


if __name__ == "__main__":
    sys.exit(main())

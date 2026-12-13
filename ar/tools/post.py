#!/usr/bin/env python3
"""Check a post, preview it, and send it only after you approve it.

python3 tools/post.py check posts/2026-12-20-topic.md
python3 tools/post.py preview posts/2026-12-20-topic.md
python3 tools/post.py send posts/2026-12-20-topic.md        shows what would be sent
python3 tools/post.py send posts/2026-12-20-topic.md --real sends it, after you type the word send

Sending needs POST_WEBHOOK_URL in .env: an https address from your own posting service.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"https?://\S+")


def read_post(path):
    text = Path(path).read_text(encoding="utf-8")
    found = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not found:
        raise ValueError("the file must start with settings between two --- lines. Copy posts/TEMPLATE.md")
    settings = dict((k.strip(), v.strip()) for k, v in
                    (line.split(":", 1) for line in found[1].splitlines() if ":" in line))
    parts = re.split(r"^## (\w+)\s*$", found[2], flags=re.M)
    versions = {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}
    return settings, versions


def length(text, network):
    """X counts every link as 23, and Chinese characters and emoji as 2."""
    if network != "x":
        return len(text)
    links = len(LINK.findall(text))
    light = lambda n: n <= 4351 or 8192 <= n <= 8205 or 8208 <= n <= 8223 or 8242 <= n <= 8247
    return 23 * links + sum(1 if light(ord(c)) else 2 for c in LINK.sub("", text))


def check(settings, versions, limits):
    problems = []
    network = settings.get("network", "")
    wanted = settings.get("languages", "").split()
    if network not in limits:
        problems.append(f"unknown network {network!r}. Choose one of: {', '.join(limits)}")
    if not wanted:
        problems.append("no languages are listed")
    for lang in wanted:
        text = versions.get(lang, "")
        if not text:
            problems.append(f"{lang}: the text is missing")
            continue
        if re.search(r"\[[^\]]*\](?!\()", text):
            problems.append(f"{lang}: there is still text in [brackets]")
        if "http://" in text:
            problems.append(f"{lang}: use https links")
        size = length(text, network)
        if network in limits and size > limits[network]:
            problems.append(f"{lang}: {size} characters, the limit is {limits[network]}")
    return problems


def webhook(root):
    if os.environ.get("POST_WEBHOOK_URL"):
        return os.environ["POST_WEBHOOK_URL"]
    env = root / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("POST_WEBHOOK_URL="):
                return line.split("=", 1)[1].strip().strip("'\"")
    return ""


def send(root, path, settings, versions, real, ask=input, opener=urllib.request.urlopen):
    wanted = settings["languages"].split()
    body = {"network": settings["network"], "posts": [{"language": k, "text": versions[k]} for k in wanted]}
    mark = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16]
    book = root / "posts" / "sent.csv"
    if book.exists() and mark in book.read_text(encoding="utf-8"):
        print("This exact post was already sent, or a try was started. Check your account first.", file=sys.stderr)
        return 1
    print(json.dumps(body, ensure_ascii=False, indent=2))
    if not real:
        print("\nNothing was sent. Add --real to send.")
        return 0
    if settings.get("status") != "approved":
        print("Not sent. Read the final text, then change status to approved.", file=sys.stderr)
        return 1
    url = webhook(root)
    if not url.startswith("https://"):
        print("Not sent. Put an https address in .env as POST_WEBHOOK_URL.", file=sys.stderr)
        return 1
    if ask("Type send to publish this post: ").strip() != "send":
        print("Not sent.")
        return 1

    def record(result):
        new = not book.exists()
        with book.open("a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["time", "file", "network", "mark", "result"])
            w.writerow([dt.datetime.now().isoformat(timespec="seconds"), Path(path).name, settings["network"], mark, result])

    record("started")
    request = urllib.request.Request(url, json.dumps(body, ensure_ascii=False).encode(),
                                     {"Content-Type": "application/json"}, method="POST")
    try:
        with opener(request, timeout=30) as answer:
            code = answer.status
    except (urllib.error.URLError, OSError) as e:
        record("unclear")
        reason = f"code {e.code}" if isinstance(e, urllib.error.HTTPError) else type(e).__name__
        print(f"No clear answer from the service ({reason}). Check your account before trying again.", file=sys.stderr)
        return 1
    record(f"sent {code}")
    print("Sent to your posting service. Open your account and check the post.")
    return 0


def main():
    p = argparse.ArgumentParser(description="Check, preview and send a post.")
    p.add_argument("action", choices=["check", "preview", "send"])
    p.add_argument("file")
    p.add_argument("--real", action="store_true", help="really send it")
    a = p.parse_args()
    try:
        settings, versions = read_post(a.file)
        limits = json.loads((ROOT / "tools" / "config.json").read_text(encoding="utf-8"))["post_limits"]
    except (ValueError, OSError, KeyError) as e:
        print(f"Could not read the post: {e}", file=sys.stderr)
        return 2
    problems = check(settings, versions, limits)
    if a.action == "preview":
        for lang, text in versions.items():
            print(f"--- {lang} ({length(text, settings.get('network', ''))} characters)\n{text}\n")
    if problems:
        print("Fix these first:\n" + "\n".join(f"- {x}" for x in problems), file=sys.stderr)
        return 1
    if a.action == "check":
        print("The post passed the check. A person still needs to read it.")
    return send(ROOT, a.file, settings, versions, a.real) if a.action == "send" else 0


if __name__ == "__main__":
    sys.exit(main())

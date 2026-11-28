"""Append unique random daily entries to a hidden log file and commit them."""
import datetime
import json
import pathlib
import random
import re
import subprocess
import urllib.request

LOG = pathlib.Path(".streak/log.md")
LOG.parent.mkdir(parents=True, exist_ok=True)
HEADER = "# Daily Streak Log\n\nHidden file, only here to keep the contribution streak alive.\n"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "streak-keeper/1.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)


def grab():
    fact = ""
    quote = ""
    trick = ""
    try:
        fact = fetch("https://uselessfacts.jsph.pl/api/v2/facts/random?language=en")["text"]
    except Exception:
        pass
    try:
        quote = fetch("https://zenquotes.io/api/random")[0]["q"]
    except Exception:
        pass
    try:
        num = random.randint(1, 999)
        trick = fetch(f"http://numbersapi.com/{num}/trivia?json").get("text", "")
    except Exception:
        pass
    return fact, quote, trick


def build_entry(day_no, date_str, time_str, fact, quote, trick):
    line = f"- **Day {day_no} ({date_str} {time_str})**: {fact or trick or 'Streak entry recorded today.'}"
    if trick and fact:
        line += f" | {trick}"
    if quote:
        line += f' | "{quote}"'
    return line


def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    date_str = now.strftime("%Y-%m-%d")

    text = LOG.read_text(encoding="utf-8") if LOG.exists() else HEADER

    today_marker = f"({date_str}"
    if today_marker in "\n".join(l for l in text.splitlines() if l.startswith("- **Day")):
        print("Entries for today already exist, skipping run")
        return

    total = random.randint(2, 5)
    committed = 0

    for i in range(total):
        text = LOG.read_text(encoding="utf-8") if LOG.exists() else HEADER
        day_no = len(re.findall(r"\*\*Day \d+", text)) + 1

        time_str = now.strftime("%H:%M")
        entry = build_entry(day_no, date_str, time_str, *grab())

        text = text.rstrip() + "\n" + entry + "\n"
        LOG.write_text(text, encoding="utf-8")

        subprocess.run(["git", "add", str(LOG)], check=True)
        msg = f"Profile streak day {day_no} entry {i + 1} of {total} logged on {date_str}"
        result = subprocess.run(["git", "commit", "-m", msg], capture_output=True, text=True)
        if result.returncode == 0:
            committed += 1
        else:
            print(f"Commit failed for entry {i + 1}: {result.stderr.strip()}")
            break

    print(f"Recorded {committed} entries for {date_str}")


if __name__ == "__main__":
    main()

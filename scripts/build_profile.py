#!/usr/bin/env python3
"""Build learning streak art and the recent journal section."""

from datetime import date, datetime, timedelta
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
JOURNAL = ROOT / "journal"
README = ROOT / "README.md"
SVG = ROOT / "assets" / "learning-streak.svg"
ZONE = __import__("zoneinfo").ZoneInfo("Asia/Kolkata")


def parse_entries():
    entries = []
    for path in JOURNAL.glob("*.md"):
        if path.name.startswith("_"):
            continue
        text = path.read_text(encoding="utf-8")
        match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
        if not match:
            continue
        meta = dict(re.findall(r"^(\w+):\s*(.*?)\s*$", match.group(1), re.M))
        if meta.get("sample", "false").lower() == "true":
            continue
        try:
            entry_date = date.fromisoformat(meta["date"])
        except (KeyError, ValueError):
            continue
        body = match.group(2)
        learned = re.search(r"^## What I learned\s*\n(.*?)(?=^## |\Z)", body, re.M | re.S)
        first_line = next((line.strip() for line in (learned.group(1) if learned else "").splitlines() if line.strip()), "TODO: add a learning note")
        entries.append({"date": entry_date, "title": meta.get("title", "Untitled"), "layer": meta.get("layer", "Other"), "status": meta.get("status", "Idea"), "learned": first_line})
    return sorted(entries, key=lambda entry: entry["date"], reverse=True)


def streaks(days, today):
    if not days:
        return 0, 0
    longest = run = 0
    previous = None
    for day in sorted(days):
        run = run + 1 if previous and day == previous + timedelta(days=1) else 1
        longest = max(longest, run)
        previous = day
    cursor = today if today in days else today - timedelta(days=1)
    current = 0
    while cursor in days:
        current += 1
        cursor -= timedelta(days=1)
    return current, longest


def make_svg(days, current, longest, total, layers, today):
    start = today - timedelta(days=83)
    palette = {"#07111F": "#f8fafc", "#13233d": "#e2e8f0", "#312E81": "#c7d2fe", "#67E8F9": "#0e7490"}
    cells = []
    for offset in range(84):
        day = start + timedelta(days=offset)
        week, weekday = divmod(offset, 7)
        fill = "#67E8F9" if day in days else ("#13233d" if (week + weekday) % 2 else "#07111F")
        cells.append(f'<rect x="{32 + week * 13}" y="{85 + weekday * 13}" width="9" height="9" rx="2" fill="{fill}"/>')
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 235" role="img" aria-labelledby="title desc">
<title id="title">Learning log streak</title><desc id="desc">{current} day current streak, {longest} day longest streak, {total} journal entries. Calendar shows journal days over the last twelve weeks. Layer counts: {', '.join(f'{k} {v}' for k,v in sorted(layers.items())) or 'none'}.</desc>
<style>text{{font-family:Arial,sans-serif;fill:#e2e8f0}} .muted{{fill:#a5b4c8}} @media(prefers-color-scheme:light){{rect.bg{{fill:#f8fafc}} text{{fill:#0f172a}} .muted{{fill:#475569}}}}</style>
<rect class="bg" width="1200" height="235" rx="18" fill="{palette['#07111F']}"/><rect x="1" y="1" width="1198" height="233" rx="17" fill="none" stroke="#312E81"/>
<text x="30" y="38" font-size="17" font-weight="700">LEARNING LOG / LAST 12 WEEKS</text>
<text x="32" y="67" class="muted" font-size="12">{start.isoformat()} — {today.isoformat()}</text>{''.join(cells)}
<text x="750" y="90" font-size="15" class="muted">CURRENT STREAK</text><text x="750" y="132" font-size="38" font-weight="700">{current} days</text>
<text x="970" y="90" font-size="15" class="muted">LONGEST STREAK</text><text x="970" y="132" font-size="38" font-weight="700">{longest} days</text>
<text x="750" y="183" font-size="15" class="muted">{total} real entries · timezone Asia/Kolkata</text></svg>'''
    return svg


def main():
    today = datetime.now(ZONE).date()
    entries = parse_entries()
    days = {item["date"] for item in entries}
    current, longest = streaks(days, today)
    layers = {}
    for item in entries:
        layers[item["layer"]] = layers.get(item["layer"], 0) + 1
    new_svg = make_svg(days, current, longest, len(entries), layers, today)
    marker = re.compile(r"<!-- JOURNAL:START -->.*?<!-- JOURNAL:END -->", re.S)
    lines = ["<!-- JOURNAL:START -->"]
    if entries:
        for entry in entries[:5]:
            learned = entry["learned"].replace("|", "\\|")
            lines.append(f"- **{entry['date']} · {entry['title']}** · {entry['layer']} · {entry['status']} — {learned}")
    else:
        lines.append("_No journal entries yet. Add a dated file in `journal/` to start the log._")
    lines.append("<!-- JOURNAL:END -->")
    readme_text = README.read_text(encoding="utf-8")
    new_readme = marker.sub("\n".join(lines), readme_text)
    changed = False
    for path, value in ((SVG, new_svg), (README, new_readme)):
        if not path.exists() or path.read_text(encoding="utf-8") != value:
            path.write_text(value, encoding="utf-8")
            changed = True
    print(f"Date: {today} (Asia/Kolkata)")
    print(f"Entries: {len(entries)}; current streak: {current}; longest streak: {longest}")
    print("Layer counts: " + (", ".join(f"{key}={value}" for key, value in sorted(layers.items())) or "none"))
    print("README/SVG: updated" if changed else "README/SVG: already current")


if __name__ == "__main__":
    main()

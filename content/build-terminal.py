#!/usr/bin/env python3
"""Builds the data the terminal page reads (site/terminal/data.js) from data.json.

    python3 content/build-terminal.py

The page itself (terminal/index.html) is hand-written; only the people, companies and firm copy come from here.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
d = json.loads((ROOT / "content" / "data.json").read_text())

# whois <first name>: the investment team and the scouts. Advisors only have a title and a link, so they stay on the web version.
people = [p for p in d["team"] if p["group"] != "Advisors"]
team = [{"key": p["name"].split()[0].lower(), "name": p["name"], "title": p["title"], "url": p["linkedin"], "bio": p["bio"]}
        for p in people]
assert len({p["key"] for p in team}) == len(team), "two people share a first name: give one of them a longer key"

# whatis <company name, lowercase, no spaces>. The fund's companies only: the partners' own angel investments are on the
# web portfolio page but were never in the terminal, and would double the list.
cos = sorted(({"key": re.sub(r"[^a-z0-9]", "", c["name"].lower()), "name": c["name"], "url": c["website"],
               "desc": c["description"], "late": c["section"] == "Late Stage",
               "status": c["status_terminal"] if c["status_terminal"] != "Active" else None,
               "news": c["news"], "git": c["github"]} for c in d["companies"] if c["section"] != "Angel"), key=lambda c: c["key"])
assert len({c["key"] for c in cos}) == len(cos), "two companies end up with the same key"

firm = {"welcome": d["firm"]["terminal_welcome"], "about": d["firm"]["about_terminal"],
        "labs": d["labs"]["about"], "fir": d["labs"]["founders_in_residence"],
        "investors": d["contact"]["investors_email"], "linkedin": d["contact"]["linkedin"],
        "substack": d["contact"]["substack"], "newsletter": d["contact"]["newsletter"]}

dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
out = ROOT / "site" / "terminal" / "data.js"
out.parent.mkdir(exist_ok=True)
out.write_text("// Built by content/build-terminal.py from content/data.json. Edit data.json and rebuild, not this file.\n"
               f"const TEAM = {dump(team)};\nconst COS = {dump(cos)};\nconst FIRM = {dump(firm)};\n")
print(f"terminal/data.js: {len(team)} people, {len(cos)} companies, {out.stat().st_size // 1024} KB")

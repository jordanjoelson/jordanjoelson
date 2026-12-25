"""Builds profile.svg: a neofetch-style card (ASCII art left, info right)."""
import json
import os
import urllib.request
from datetime import date
from html import escape

USER = "jordan@joelson"
BORN = 2005, 10  # year and month only; this file is public
GITHUB_USER = "jordanjoelson"


def github_stats(user):
    """Public commits and merged pull requests via GitHub's search API (works without a token)."""
    def get(path):
        req = urllib.request.Request("https://api.github.com/" + path, headers={"Accept": "application/vnd.github+json"})
        if os.environ.get("GITHUB_TOKEN"):  # set in GitHub Actions; raises the rate limit
            req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)
    commits = get(f"search/commits?q=author:{user}&per_page=1")["total_count"]
    merged = get(f"search/issues?q=author:{user}+type:pr+is:merged&per_page=1")["total_count"]
    return f"{commits:,}", f"{merged:,}"


try:
    COMMITS, MERGED = github_stats(GITHUB_USER)
except Exception as e:  # offline or rate-limited: still build the card
    print("warning: couldn't fetch GitHub stats:", e)
    COMMITS = MERGED = "?"


def uptime(born, today):
    """'21 years': whole years, turning over on the 1st of the birth month."""
    year, month = born
    return f"{today.year - year - (today.month < month)} years"


assert uptime((2000, 6), date(2026, 5, 31)) == "25 years"
assert uptime((2000, 6), date(2026, 6, 1)) == "26 years"
WIDTH = 60  # characters per info line

# ASCII art comes from face.txt (made by: python ascii.py face.png 46 > face.txt)
ASCII = open("face.txt", encoding="utf-8").read().rstrip("\n").splitlines()

# ("key", "value") rows; ("-", "Title") makes a section header; None makes a blank line
INFO = [
    ("Uptime", uptime(BORN, date.today())),
    ("Education", "UT Dallas"),
    ("Education.Major", "Computer Science"),
    ("Location", "Dallas, TX"),
    None,
    ("Languages.Programming", "Python, Java, C"),
    ("Stack.Frontend", "React, Angular"),
    ("Stack.Database", "PostgreSQL, MongoDB"),
    ("Stack.ML", "PyTorch, scikit-learn"),
    None,
    ("Agents", "Claude Code, Codex"),
    ("Agents.Harness", "Pi"),
    None,
    ("Hobbies.Software", "Random evals"),
    ("Hobbies.Hardware", "Homelab"),
    None,
    ("-", "Contact"),
    ("Website", "jordanjoelson.com"),
    ("Email", "jordan@jordanjoelson.com"),
    ("LinkedIn", "jordanjoelson"),
    ("X", "jordan_joelson"),
    ("Discord", "jor.007"),
    None,
    ("-", "GitHub Stats"),
    ("Commits", COMMITS),
    ("PRs.Merged", MERGED),
]

BG, KEY, VAL, TXT, DOT = "#161b22", "#ffa657", "#a5d6ff", "#c9d1d9", "#616e7f"
CW = 9.6  # approx char width (px) at 16px monospace
ART_W = 430  # px the portrait gets; its font shrinks to fit, so more chars = more detail


def info_line(row):
    if row is None:
        return f'<tspan fill="{TXT}">.</tspan>'
    key, val = row
    if key == "-":  # section header: "- Contact ———"
        return f'<tspan fill="{TXT}">- {escape(val)} {"—" * (WIDTH - len(val) - 3)}</tspan>'
    dots = WIDTH - len(key) - len(val) - 5
    assert dots > 0, f"line too long: {key}: {val}"
    return (f'<tspan fill="{TXT}">. </tspan><tspan fill="{KEY}">{escape(key)}</tspan>'
            f'<tspan fill="{TXT}">:</tspan><tspan fill="{DOT}"> {"." * dots} </tspan>'
            f'<tspan fill="{VAL}">{escape(val)}</tspan>')


art_fs = 16 * ART_W / (max(len(l) for l in ASCII) * CW)
art_lh = art_fs * 1.25
art_w = ART_W + 30
lines = [f'<tspan fill="{TXT}">{escape(USER)} {"—" * (WIDTH - len(USER) - 1)}</tspan>']
lines += [info_line(r) for r in INFO]
LH = art_lh * (len(ASCII) - 1) / (len(lines) - 1)  # spaces the rows so both sides start and end together
w, h = art_w + WIDTH * CW + 15, max(len(ASCII) * art_lh, len(lines) * LH) + 40

svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" '
       f'font-family="Card, \'Courier New\', monospace" font-size="16">',
       # Consolas is narrower than CW; widened to match, so lines reach the right edge
       "<style>@font-face{font-family:Card;src:local('Consolas');size-adjust:109.15%}</style>",
       f'<rect width="100%" height="100%" rx="15" fill="{BG}"/>',
       f'<text x="15" y="30" fill="{TXT}" font-size="{art_fs:.2f}" xml:space="preserve">']
svg += [f'<tspan x="15" dy="{0 if i == 0 else art_lh:.2f}">{escape(l)}</tspan>' for i, l in enumerate(ASCII)]
svg.append(f'</text><text x="{art_w:.0f}" y="30" xml:space="preserve">')
svg += [f'<tspan x="{art_w:.0f}" dy="{0 if i == 0 else LH:.2f}">{l}</tspan>' for i, l in enumerate(lines)]
svg.append("</text></svg>")

open("profile.svg", "w", encoding="utf-8").write("\n".join(svg))
print("wrote profile.svg")

# --- Markdown version: one code block (GitHub Markdown can't color text, so it's all one color) ---
MD_WIDTH = 44  # info column chars; GitHub's profile column fits ~105 chars before scrolling


def plain_line(row, width=MD_WIDTH):
    if row is None:
        return "."
    key, val = row
    if key == "-":
        return f"- {val} {'—' * (width - len(val) - 3)}"
    dots = width - len(key) - len(val) - 5
    assert dots > 0, f"line too long for MD_WIDTH: {key}: {val}"
    return f". {key}: {'.' * dots} {val}"


info = [f"{USER} {'—' * (MD_WIDTH - len(USER) - 1)}"] + [plain_line(r) for r in INFO]
art_cols = max(len(l) for l in ASCII)
top = max(0, (len(ASCII) - len(info)) // 2)  # center the info next to the face
rows = []
for i in range(max(len(ASCII), len(info) + top)):
    art = ASCII[i] if i < len(ASCII) else ""
    j = i - top
    rows.append((art.ljust(art_cols) + "  " + (info[j] if 0 <= j < len(info) else "")).rstrip())
open("README_md_only.md", "w", encoding="utf-8").write("```text\n" + "\n".join(rows) + "\n```\n")
print("wrote README_md_only.md, widest line:", max(map(len, rows)), "chars")

#!/usr/bin/env python3
"""Build the contribution-square GitHub profile SVGs from live GitHub data.

Everything here is drawn as red squares on a near-black card, in the style of
a self-updating terminal profile. Run by .github/workflows/profile.yml.
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import urllib.request
from datetime import date, timedelta
from html import escape
from pathlib import Path

OWNER = os.environ.get("PROFILE_USER", "yusuf-mohamed0")
BASE = Path(__file__).resolve().parent.parent
ASSETS = BASE / "assets"
ASSETS.mkdir(exist_ok=True)

# Palette
BG = "#0b0606"
CARD = "#100909"
LINE = "#2a1112"
RED = "#ff3b30"
RED2 = "#e02422"
RED3 = "#b81a1c"
RED4 = "#7a1214"
RED5 = "#3a0b0c"
GRID = "#1c0c0d"
TEXT = "#f4e8e8"
MUTED = "#b39393"
DIM = "#806666"

FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"

TITLE = "Software Engineer · AI & Automation"
TAGLINE = "I build AI platforms, automation systems & fast web apps."

# Repo that is a third-party framework copy; keep language stats to original work.
EXCLUDE_FROM_LANGS = {"ECC"}

# Pinned projects shown in the projects card (order matters).
PINNED = [
    "myfinance",
    "tds-ads-reporting-automation",
    "skydive-pharaohs-preview",
    "razways-preview",
]
PROJECT_INFO = {
    "myfinance": {
        "desc": "Local-first finance system. Parses bank SMS and builds an exact EGP monthly budget dashboard.",
        "tags": ["Python", "HTML", "Shell"],
    },
    "tds-ads-reporting-automation": {
        "desc": "Monthly Meta Ads client PDF reports. Pulls Ads, Page and Instagram data automatically.",
        "tags": ["Python", "Jinja", "Meta API"],
    },
    "skydive-pharaohs-preview": {
        "desc": "Bilingual cinematic preview site for a flight brand, built by Traffic Digital.",
        "tags": ["HTML", "CSS", "JS"],
    },
    "razways-preview": {
        "desc": "English-first client preview for RazWays. A demonstration build.",
        "tags": ["HTML", "CSS", "JS"],
    },
}

LANG_NAMES = {
    "Batchfile": "Batch",
    "Jupyter Notebook": "Jupyter",
    "Dockerfile": "Docker",
}

PIXEL_FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10011", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    " ": ["00000"] * 7,
}


# --------------------------------------------------------------------------
# GitHub data
# --------------------------------------------------------------------------
def get_token() -> str | None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token
    try:
        return subprocess.check_output(["gh", "auth", "token"], text=True).strip() or None
    except Exception:
        return None


def http_get(url: str, token: str | None, accept: str = "application/vnd.github+json") -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-builder"})
    if accept:
        req.add_header("Accept", accept)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def graphql(query: str, variables: dict, token: str) -> dict:
    body = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "User-Agent": "profile-readme-builder",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read())
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    return payload["data"]


QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    name
    bio
    location
    company
    url
    avatarUrl(size: 460)
    createdAt
    followers { totalCount }
    repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER) {
      totalCount
      nodes {
        name
        description
        stargazerCount
        forkCount
        isFork
        pushedAt
        primaryLanguage { name }
        repositoryTopics(first: 10) { nodes { topic { name } } }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
    }
  }
}
"""


ALL_TIME_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { totalContributions }
    }
  }
}
"""


def fetch_all_time(token: str, created_at: str) -> int:
    start = date.fromisoformat(created_at[:10])
    end = date.today() + timedelta(days=1)
    total, cur = 0, start
    while cur < end:
        try:
            nxt = cur.replace(year=cur.year + 1)
        except ValueError:
            nxt = cur.replace(year=cur.year + 1, day=28)
        nxt = min(nxt, end)
        data = graphql(
            ALL_TIME_QUERY,
            {
                "login": OWNER,
                "from": f"{cur.isoformat()}T00:00:00Z",
                "to": f"{nxt.isoformat()}T00:00:00Z",
            },
            token,
        )
        total += data["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
        cur = nxt
    return total


def fetch_data(token: str) -> dict:
    data = graphql(QUERY, {"login": OWNER}, token)["user"]
    repos = [r for r in data["repositories"]["nodes"] if not r["isFork"]]

    languages: dict[str, int] = {}
    for repo in repos:
        if repo["name"] in EXCLUDE_FROM_LANGS:
            continue
        try:
            raw = http_get(
                f"https://api.github.com/repos/{OWNER}/{repo['name']}/languages", token
            )
            for lang, size in json.loads(raw).items():
                languages[lang] = languages.get(lang, 0) + int(size)
        except Exception as exc:  # keep going with the repos that answer
            print(f"warn: languages for {repo['name']}: {exc}", file=sys.stderr)

    weeks = [w["contributionDays"] for w in data["contributionsCollection"]["contributionCalendar"]["weeks"]]
    days = [d for w in weeks for d in w]

    return {
        "user": data,
        "repos": repos,
        "repo_map": {r["name"]: r for r in repos},
        "languages": languages,
        "weeks": weeks,
        "days": days,
        "contributions": data["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "prs": data["contributionsCollection"]["totalPullRequestContributions"],
        "issues": data["contributionsCollection"]["totalIssueContributions"],
        "commits": data["contributionsCollection"]["totalCommitContributions"],
        "all_time": fetch_all_time(token, data["createdAt"]),
        "created_at": data["createdAt"][:10],
        "stars": sum(r["stargazerCount"] for r in repos),
        "repo_count": data["repositories"]["totalCount"],
    }


# --------------------------------------------------------------------------
# SVG helpers
# --------------------------------------------------------------------------
def text(x, y, s, size=13, fill=TEXT, weight="normal", anchor="start", extra="") -> str:
    return (
        f'<text x="{x:.0f}" y="{y:.0f}" font-family="{FONT}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{escape(str(s))}</text>'
    )


def rect(x, y, w, h, fill, rx=0, stroke=None, extra="") -> str:
    st = f' stroke="{stroke}" stroke-width="1"' if stroke else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}"{st} {extra}/>'


def card(w: int, h: int, inner: str, label: str = "") -> str:
    head = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">'
    )
    body = rect(0.5, 0.5, w - 1, h - 1, BG, rx=18, stroke=LINE)
    return f"{head}{body}{inner}</svg>\n"


def section_head(x, y, title, cmd) -> str:
    return (
        rect(x, y - 10, 10, 10, RED, rx=2)
        + text(x + 18, y, title, 14, TEXT, "bold")
        + text(x + 24 + len(title) * 9, y, cmd, 14, MUTED)
    )


def wrap_words(s: str, max_chars: int) -> list[str]:
    words, lines, cur = s.split(), [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= max_chars:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# --------------------------------------------------------------------------
# Hero: pixel portrait + pixel name
# --------------------------------------------------------------------------
def build_portrait(avatar_bytes: bytes, cells: int = 27, px: int = 8, gap: int = 1) -> tuple[list[tuple], int]:
    from PIL import Image

    img = Image.open(io.BytesIO(avatar_bytes)).convert("RGB")
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    img = img.crop((left, 0, left + side, side)).resize((cells, cells), Image.LANCZOS)

    levels = [
        (0.86, None),
        (0.68, "#ff4a3f"),
        (0.52, "#e62a25"),
        (0.36, "#b01c1e"),
        (0.20, "#701214"),
        (0.00, "#3a0b0c"),
    ]
    out = []
    for r in range(cells):
        for c in range(cells):
            R, G, B = img.getpixel((c, r))
            lum = (0.2126 * R + 0.7152 * G + 0.0722 * B) / 255
            col = next(color for limit, color in levels if lum >= limit)
            if col is None:
                continue
            out.append((c * (px + gap), r * (px + gap), col))
    return out, cells * (px + gap) - gap


def build_hero(data: dict, avatar_bytes: bytes) -> str:
    W, H = 880, 280
    parts = []

    cells, side = build_portrait(avatar_bytes)
    ox, oy = 34, (H - side) // 2
    parts.append(f'<g transform="translate({ox},{oy})">')
    for x, y, col in cells:
        parts.append(rect(x, y, 8, 8, col, rx=1))
    parts.append("</g>")

    name = (data["user"]["name"] or OWNER).split()[0].upper()
    cell, gap = 13, 2
    step = cell + gap
    nx, ny = 312, 46
    for li, ch in enumerate(name):
        pattern = PIXEL_FONT.get(ch, PIXEL_FONT[" "])
        for r, row in enumerate(pattern):
            for c, bit in enumerate(row):
                if bit != "1":
                    continue
                col = "#ff4d42" if r <= 1 else ("#e62624" if r <= 5 else "#c41a1c")
                parts.append(rect(nx + li * 90 + c * step, ny + r * step, cell, cell, col, rx=2))

    parts.append(text(nx, 196, TITLE, 16, TEXT, "bold"))
    parts.append(text(nx, 218, TAGLINE, 14, MUTED))
    parts.append(rect(nx, 240, 8, 8, RED, rx=1))
    parts.append(text(nx + 16, 249, "Cairo, Egypt  ·  Traffic Digital Solutions", 13, MUTED))
    return card(W, H, "".join(parts), f"{data['user']['name']} — web developer profile")


# --------------------------------------------------------------------------
# About: git log --graph
# --------------------------------------------------------------------------
ABOUT_LOG = [
    ("c3a9e21", True, "shipping tds-geo, an AI search & content platform", "Dec 2026"),
    ("4e9b7c3", False, "built MyFinance, a local-first EGP budget dashboard", "Oct 2026"),
    ("8d1c4a2", False, "shipping the RazWays English-first client preview", "Oct 2026"),
    ("a2f6d10", False, "shipped a bilingual cinematic site for a flight brand", "Oct 2026"),
    ("1d5a9e4", False, "automated monthly Meta Ads client PDF reports", "Aug 2026"),
    ("6f2b9e0", False, "init: software engineer, Cairo", "2022"),
]


def build_about() -> str:
    W, H = 880, 340
    parts = [section_head(30, 46, "about", "git log --graph")]
    x_line = 37
    y0, step = 86, 40
    parts.append(f'<line x1="{x_line}" y1="{y0}" x2="{x_line}" y2="{y0 + step * (len(ABOUT_LOG) - 1)}" stroke="{RED3}" stroke-width="2"/>')
    for i, (sha, head, msg, when) in enumerate(ABOUT_LOG):
        y = y0 + i * step
        parts.append(rect(x_line - 4, y - 5, 9, 9, RED if head else RED2, rx=2, stroke=BG))
        parts.append(text(x_line + 22, y, sha, 13, RED, "bold"))
        msg_x = x_line + 22 + len(sha) * 8 + 10
        if head:
            ref = "HEAD -> main"
            parts.append(text(msg_x, y, ref, 13, "#ff6b61", "bold"))
            msg_x += len(ref) * 8 + 10
        parts.append(text(msg_x, y, msg, 13, TEXT))
        parts.append(text(W - 30, y, when, 12, DIM, anchor="end"))
    return card(W, H, "".join(parts), "about — git log")


# --------------------------------------------------------------------------
# Stack
# --------------------------------------------------------------------------
STACK = [
    ("TS", "TypeScript"),
    ("JS", "JavaScript"),
    ("Re", "React"),
    ("Nd", "Node.js"),
    ("Py", "Python"),
    ("PG", "Postgres"),
    ("AI", "OpenAI"),
    ("Dk", "Docker"),
    ("Git", "Git"),
    (">_", "Linux"),
]


def build_stack() -> str:
    W, H = 880, 185
    parts = [section_head(30, 46, "stack", f"ls ~/stack | wc -l {len(STACK)}")]
    tile, gap = 68, 14
    total = len(STACK) * tile + (len(STACK) - 1) * gap
    x0 = (W - total) // 2
    y0 = 76
    for i, (glyph, label) in enumerate(STACK):
        x = x0 + i * (tile + gap)
        parts.append(rect(x, y0, tile, tile, "#170b0c", rx=12, stroke="#341416"))
        parts.append(rect(x + 4, y0 + 4, tile - 8, tile - 8, "#1f0d0e", rx=9))
        parts.append(text(x + tile / 2, y0 + tile / 2 + 7, glyph, 21, "#ff5a50", "bold", "middle"))
        parts.append(text(x + tile / 2, y0 + tile + 24, label, 11, MUTED, anchor="middle"))
    return card(W, H, "".join(parts), "tech stack")


# --------------------------------------------------------------------------
# Stats + languages
# --------------------------------------------------------------------------
def build_stats(data: dict) -> str:
    W, H = 880, 330
    parts = [section_head(30, 46, "stats", "gh api /user")]

    items = [
        (data["contributions"], "contribs"),
        (data["prs"], "PRs"),
        (data["issues"], "issues"),
        (data["stars"], "stars"),
        (data["repo_count"], "repos"),
    ]
    bar_w, cell_h, cell_gap = 40, 10, 2
    max_cells, max_val = 14, max(v for v, _ in items) or 1
    base_y = 256
    bx = 52
    for value, label in items:
        cells_n = 0 if value <= 0 else max(1, round(max_cells * (value / max_val) ** 0.5))
        for c in range(cells_n):
            frac = c / max(1, max_cells - 1)
            col = "#5a0f11" if frac < 0.25 else ("#7a1214" if frac < 0.5 else ("#a8181a" if frac < 0.7 else ("#d82020" if frac < 0.9 else "#ff3b30")))
            y = base_y - (c + 1) * (cell_h + cell_gap)
            parts.append(rect(bx, y, bar_w, cell_h, col, rx=2))
        if cells_n == 0:
            parts.append(rect(bx, base_y - (cell_h + cell_gap), bar_w, cell_h, "#2a1012", rx=2))
        parts.append(text(bx + bar_w / 2, base_y - cells_n * (cell_h + cell_gap) - 10, f"{value:,}", 16, TEXT, "bold", "middle"))
        parts.append(text(bx + bar_w / 2, base_y + 20, label, 11, MUTED, anchor="middle"))
        bx += bar_w + 22
    parts.append(f'<line x1="40" y1="{base_y + 2}" x2="350" y2="{base_y + 2}" stroke="{LINE}" stroke-width="1"/>')

    # Languages panel
    lx = 430
    parts.append(section_head(lx, 46, "languages", "bytes per repo"))
    langs = sorted(data["languages"].items(), key=lambda kv: -kv[1])[:5]
    total = sum(v for _, v in langs) or 1
    shares = [((k, v / total), round(v * 100 / total, 1)) for k, v in langs]
    cols, rows, cell, gap = 15, 9, 13, 3
    grid_x, grid_y = lx, 76
    total_cells = cols * rows
    lang_colors = ["#ff3b30", "#e02422", "#b81a1c", "#7a1214", "#4a0e10"]
    cursor = 0
    for li, ((_, share), _) in enumerate(shares):
        n = max(1, round(share * total_cells))
        if li == len(shares) - 1:
            n = total_cells - cursor
        for _ in range(n):
            if cursor >= total_cells:
                break
            c, r = cursor % cols, cursor // cols
            parts.append(rect(grid_x + c * (cell + gap), grid_y + r * (cell + gap), cell, cell, lang_colors[li], rx=2))
            cursor += 1
    while cursor < total_cells:
        c, r = cursor % cols, cursor // cols
        parts.append(rect(grid_x + c * (cell + gap), grid_y + r * (cell + gap), cell, cell, GRID, rx=2))
        cursor += 1

    lgx = 690
    for i, ((lang, _), pct) in enumerate(shares):
        y = grid_y + 14 + i * 26
        parts.append(rect(lgx, y - 10, 10, 10, lang_colors[i], rx=2))
        parts.append(text(lgx + 18, y, LANG_NAMES.get(lang, lang), 13, TEXT))
        parts.append(text(W - 30, y, f"{pct}%", 13, MUTED, anchor="end"))
    return card(W, H, "".join(parts), "GitHub stats and language share")


# --------------------------------------------------------------------------
# Contribution calendar
# --------------------------------------------------------------------------
def build_calendar(data: dict) -> str:
    W, H = 880, 372
    parts = [section_head(30, 46, "streak", "contributions · last 365 days")]
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    days = data["days"]
    active = [d for d in days if d["contributionCount"] > 0]
    total = data["contributions"]
    all_time = data.get("all_time", total)
    since_year = data.get("created_at", "2022")[:4]

    best_streak = cur = 0
    for d in days:
        if d["contributionCount"] > 0:
            cur += 1
            best_streak = max(best_streak, cur)
        else:
            cur = 0
    counts: dict[str, int] = {}
    for d in active:
        counts[d["date"][:7]] = counts.get(d["date"][:7], 0) + d["contributionCount"]
    top_month = ""
    if counts:
        ym = max(counts, key=counts.get)
        top_month = f"{months[int(ym[5:7]) - 1]} {ym[:4]} ({counts[ym]})"

    # Left: big real total and key facts
    parts.append(text(34, 150, f"{total}", 66, RED, "bold"))
    parts.append(text(36, 178, "contributions", 14, TEXT, "bold"))
    parts.append(text(36, 202, f"across {len(active)} active days", 12, MUTED))
    parts.append(text(36, 224, f"longest streak {best_streak} days", 12, MUTED))
    if top_month:
        parts.append(text(36, 246, f"top month {top_month}", 12, MUTED))
    parts.append(f'<line x1="392" y1="88" x2="392" y2="258" stroke="{LINE}" stroke-width="1"/>')

    # Right: one bright square per contribution (all time)
    parts.append(text(430, 98, "1 square = 1 contribution", 12, MUTED))
    cols, rows, cell, gap = 20, 4, 13, 3
    gx, gy = 430, 112
    shown = min(all_time, cols * rows)
    for i in range(cols * rows):
        c, r = i % cols, i // cols
        if i < shown:
            col = "#ff3b30" if r % 2 == 0 else "#e02422"
        else:
            col = GRID
        parts.append(rect(gx + c * (cell + gap), gy + r * (cell + gap), cell, cell, col, rx=2))
    parts.append(text(430, gy + rows * (cell + gap) + 14, f"{all_time:,} all-time contributions · since {since_year}", 12, MUTED))

    # Bottom: real 53-week calendar
    weeks = data["weeks"]
    cell2, gap2 = 9, 3
    step2 = cell2 + gap2
    x0, y0 = 122, 272
    last_month = None
    for wi, wk in enumerate(weeks):
        if not wk:
            continue
        first = wk[0]
        m = int(first["date"][5:7]) - 1
        if m != last_month and (wi == 0 or int(first["date"][8:10]) <= 7):
            parts.append(text(x0 + wi * step2, y0 - 10, months[m], 10, MUTED))
            last_month = m
        for di, day in enumerate(wk):
            n = day["contributionCount"]
            if n <= 0:
                col = GRID
            elif n <= 2:
                col = "#7a1214"
            elif n <= 5:
                col = "#d92626"
            else:
                col = "#ff4a3f"
            parts.append(rect(x0 + wi * step2, y0 + di * step2, cell2, cell2, col, rx=2))
    for di, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        parts.append(text(112, y0 + di * step2 + 9, label, 10, DIM, anchor="end"))
    # Legend at right
    lx, ly = 774, 272
    for i, col in enumerate([GRID, "#7a1214", "#d92626", "#ff4a3f"]):
        parts.append(rect(lx + i * 15, ly, 11, 11, col, rx=2))
    parts.append(text(lx, ly + 28, "less", 10, DIM))
    parts.append(text(lx + 56, ly + 28, "more", 10, DIM, anchor="end"))
    return card(W, H, "".join(parts), "Contribution calendar")


# --------------------------------------------------------------------------
# Pinned projects: one linked card per repo
# --------------------------------------------------------------------------
def build_projects_head() -> str:
    W, H = 880, 74
    return card(W, H, section_head(30, 46, "projects", "gh repo list --pinned  ·  click a card to open the repo"), "Pinned projects")


def build_project_card(name: str, repo: dict) -> str:
    info = PROJECT_INFO.get(name, {})
    cw, ch = 408, 132
    parts = [rect(0.5, 0.5, cw - 1, ch - 1, "#120909", rx=12, stroke=LINE)]
    parts.append(rect(18, 20, 22, 22, "#241011", rx=5, stroke="#3a1618"))
    parts.append(text(29, 35, name[0].upper(), 12, RED, "bold", "middle"))
    parts.append(text(50, 36, name, 14, TEXT, "bold"))
    pill_x = cw - 66
    parts.append(rect(pill_x, 22, 48, 18, "#1a0e0e", rx=9, stroke="#33161a"))
    parts.append(text(pill_x + 24, 35, "Public", 10, MUTED, anchor="middle"))
    desc = info.get("desc") or repo.get("description") or "No description."
    lines = wrap_words(desc, 52)
    if len(lines) > 2:
        lines = lines[:2]
        lines[1] = lines[1].rstrip("., ") + "…"
    for li, line in enumerate(lines):
        parts.append(text(18, 66 + li * 17, line, 12, MUTED))
    tx = 18
    for tag in info.get("tags", []):
        tw = len(tag) * 7 + 14
        parts.append(rect(tx, ch - 36, tw, 20, "#1c0e0f", rx=5, stroke="#34161a"))
        parts.append(text(tx + tw / 2, ch - 22, tag, 10, "#e7b3b0", anchor="middle"))
        tx += tw + 7
    parts.append(text(cw - 18, ch - 22, f"★ {repo['stargazerCount']}  ↗", 11, RED, "bold", anchor="end"))
    return card(cw, ch, "".join(parts), f"{name} — open repository")


# --------------------------------------------------------------------------
def main() -> None:
    token = get_token()
    if not token:
        raise SystemExit("No GitHub token. Set GITHUB_TOKEN or log in with gh.")
    data = fetch_data(token)
    avatar = http_get(data["user"]["avatarUrl"], None, accept="image/*")

    outputs = {
        "hero.svg": build_hero(data, avatar),
        "about.svg": build_about(),
        "stack.svg": build_stack(),
        "stats.svg": build_stats(data),
        "calendar.svg": build_calendar(data),
        "projects.svg": build_projects_head(),
    }
    for name, svg in outputs.items():
        (ASSETS / name).write_text(svg, encoding="utf-8")
        print(f"wrote assets/{name} ({len(svg):,} bytes)")

    proj_dir = ASSETS / "projects"
    proj_dir.mkdir(exist_ok=True)
    for name in PINNED:
        repo = data["repo_map"].get(name)
        if not repo:
            continue
        svg = build_project_card(name, repo)
        (proj_dir / f"{name}.svg").write_text(svg, encoding="utf-8")
        print(f"wrote assets/projects/{name}.svg ({len(svg):,} bytes)")
    print(
        f"data: {data['contributions']} contributions, {data['prs']} PRs, "
        f"{data['stars']} stars, {data['repo_count']} repos, "
        f"{len(data['languages'])} languages"
    )


if __name__ == "__main__":
    main()

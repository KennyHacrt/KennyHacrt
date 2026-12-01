"""Refresh the profile illustrations from the same public sources as the original README."""
import argparse
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html import escape
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"
OWNER = "KennyHacrt"
STATS = "https://github-readme-stats-salesp07.vercel.app/api"
NS = "{http://www.w3.org/2000/svg}"
BG, INK, BLUE, MUTED, LINE = "#F7F7F2", "#171C22", "#254FE4", "#505963", "#DCE0DB"


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "KennyHacrt-profile"})
    with urllib.request.urlopen(request, timeout=40) as response:
        return response.read().decode()


def label(x, y, value, size=18, color=INK, bold=False, anchor="start"):
    weight = 700 if bold else 400
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(str(value))}</text>'


def dashboard(data, compact):
    width = 500 if compact else 1000
    margin = 24 if compact else 34
    height = 658 if compact else 492
    col = (width - 2 * margin) / 3
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">',
             '<title id="title">GitHub activity and language usage</title>',
             f'<rect width="{width}" height="{height}" rx="12" fill="{BG}"/><g font-family="Segoe UI,Arial,sans-serif">']
    parts.append(label(margin, 37, "GitHub activity", 22, INK, True))
    parts.append(label(width-margin, 36, data["date"], 16, MUTED, anchor="end"))
    for i, (name, value, period) in enumerate(data["streaks"]):
        x = margin + round(col*i)
        parts += [label(x, 110, value, 54 if compact else 66, BLUE if i==0 else INK, True),
                  label(x, 138, name, 16 if compact else 20),
                  label(x, 163, period, 13 if compact else 16, MUTED)]
    def rule(y):
        return f'<path d="M{margin} {y}H{width-margin}" stroke="{LINE}"/>'
    parts.append(rule(185))
    for i, (name, value) in enumerate(data["activity"]):
        cols = 3 if compact else 5
        x = margin + round((width-2*margin)/cols*(i%cols))
        y = 231 + (i//cols)*70
        parts += [label(x, y, value, 32, INK, True), label(x, y+24, name, 15, MUTED)]
    base = 356 if compact else 289
    parts += [rule(base-7), label(margin, base+31, "Most used languages", 22, INK, True)]
    langs = data["languages"]
    rows = (len(langs)+1)//2
    for i, (name, pct) in enumerate(langs):
        c, r = divmod(i, rows)
        half = (width-2*margin)//2
        x = margin + c*(half+9)
        end = x+half-22
        y = base+67+r*(52 if compact else 33)
        parts += [label(x,y,name,16),label(end,y,f"{pct:.2f}%",15,MUTED,anchor="end")]
        bar_width = (end-x)*pct/100
        parts.append(f'<path d="M{x} {y+9}H{end}" stroke="{LINE}" stroke-width="3"/><path d="M{x} {y+9}h{bar_width:.2f}" stroke="{BLUE}" stroke-width="3"/>')
    parts += ['</g></svg>']
    return "\n".join(parts)


def datespan(streak):
    dates = [datetime.fromisoformat(streak[key][:10]).strftime("%b %d").replace(" 0"," ") for key in ("start", "end")]
    return " – ".join(dates) if dates[0] != dates[1] else dates[0]


def live_stats():
    streak = json.loads(fetch(f"https://streak-stats.demolab.com/?user={OWNER}&type=json"))
    activity = ET.fromstring(fetch(f"{STATS}?username={OWNER}&count_private=true&show_icons=true"))
    languages = ET.fromstring(fetch(f"{STATS}/top-langs/?username={OWNER}&hide=HTML&langs_count=8&layout=compact&size_weight=0.5&count_weight=0.5&exclude_repo=github-readme-stats"))
    today = datetime.now(timezone.utc).date()
    ids = ["stars","commits","prs","issues","contribs"]
    names = ["Stars earned",f"Commits · {today.year}","Pull requests","Issues","Repos · past year"]
    activity_rows = []
    for key, name in zip(ids,names):
        node = activity.find(f".//*[@data-testid='{key}']")
        if node is None or not node.text:
            raise ValueError(f"Missing metric: {key}")
        activity_rows.append([name,node.text.strip()])
    language_rows = []
    for node in languages.iter(NS+"text"):
        match = re.fullmatch(r"(.+?)\s+([\d.]+)%", "".join(node.itertext()).strip())
        if match:
            language_rows.append([match[1].rstrip(" :"),float(match[2])])
    if not language_rows:
        raise ValueError("Missing language data")
    first = datetime.fromisoformat(streak["firstContribution"][:10]).strftime("%b %Y")
    return {"date":today.isoformat(), "activity":activity_rows, "languages":language_rows,
            "streaks":[["Contributions",streak["totalContributions"],f"Since {first}"],
                       ["Current streak",streak["currentStreak"]["length"],datespan(streak["currentStreak"])],
                       ["Longest streak",streak["longestStreak"]["length"],datespan(streak["longestStreak"])]]}


def dragon(source):
    root = ET.fromstring(source)
    css = root.find(NS+"style").text
    duration = re.search(r"animation:none (\d+ms)",css)[1]
    css += ":root{--ce:#E2E5E4;--cb:transparent;--c1:#B3C2EF;--c2:#849DE9;--c3:#5275EB;--c4:#254FE4;--cs:#254FE4}.c{stroke:none}.pulse{fill:none;stroke:#254FE4;stroke-width:1.6;opacity:0;transform-box:fill-box;transform-origin:center}"
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-16 -32 880 196" width="880" height="196" role="img" aria-labelledby="title"><title id="title">A little cobalt dragon follows the contribution trail</title>',
             '<rect x="-16" y="-32" width="880" height="196" rx="10" fill="#F7F7F2"/>']
    pulses = []
    for rect in root.findall(NS+"rect"):
        cls = rect.get("class","")
        attrs = " ".join(f'{k}="{escape(v)}"' for k,v in rect.attrib.items())
        if cls=="s s0":
            continue
        parts.append(f"<rect {attrs}/>")
        if cls.startswith("c "):
            key = cls.split()[1]
            timing = re.search(r"@keyframes "+key+r"\{([\d.]+)%",css)
            if timing:
                hit = float(timing[1])
                finish = min(hit+1.7,99.99)
                css += f"@keyframes p{key}{{0%,{hit}%{{opacity:0;transform:scale(.5)}}{min(hit+.14,finish):.2f}%{{opacity:.72}}{finish:.2f}%,100%{{opacity:0;transform:scale(1.35)}}}}"
                pulses.append(f'<circle class="pulse" cx="{float(rect.get("x"))+6:g}" cy="{float(rect.get("y"))+6:g}" r="9" style="animation:p{key} {duration} linear infinite"/>')
    parts += pulses
    parts.append('<g class="s s0"><path fill="#254FE4" d="M1 6 0 0l5 3 5-1 5-4-1 7 4 3v4l-5 3H5Q0 15 0 10Z"/><circle cx="11" cy="6" r="2.4" fill="white"/><circle cx="12" cy="6" r="1.2" fill="#171C22"/><path d="M13 11h4" stroke="white" stroke-linecap="round"/></g>')
    css += "@media(prefers-reduced-motion:reduce){.c,.s,.u,.pulse{animation:none!important}.pulse{display:none}}"
    return parts[0]+"<style>"+css+"</style>"+"".join(parts[1:])+"</svg>"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("section",choices=["dashboard","dragon"])
    parser.add_argument("--source",type=Path,help="Use a saved source for offline rendering")
    args = parser.parse_args()
    if args.section == "dragon":
        source = args.source.read_text(encoding="utf-8") if args.source else fetch(f"https://raw.githubusercontent.com/{OWNER}/{OWNER}/output/github-contribution-grid-snake.svg")
        (ASSETS/"contribution-dragon.svg").write_text(dragon(source),encoding="utf-8")
    else:
        data = json.loads(args.source.read_text(encoding="utf-8")) if args.source else live_stats()
        for compact in (False,True):
            name = "dashboard-mobile.svg" if compact else "dashboard.svg"
            (ASSETS/name).write_text(dashboard(data,compact),encoding="utf-8")

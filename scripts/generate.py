#!/usr/bin/env python3
"""Draws the profile graphics. Standard library only.

With GITHUB_TOKEN set: real stats + project list. Without: placeholders.
Edit HERO_NAME or HIDE below to customise.
"""
import json, os, re, sys, urllib.request
from html import escape

LOGIN = os.environ.get("GH_LOGIN", "CmdMayank")
HERO_NAME = "MAYANK"
HIDE = set()          # repo names to keep out of "projects"
MAX_PROJECTS = 4
TAGLINES = ["building AI-powered products", "full-stack by day, model tinkerer by night",
            "currently shipping something new"]
W = 620
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
STYLE = ("<style>.i{fill:#424a53}.m{fill:#6e7681}.s{stroke:#6e7681}.r{stroke:#d0d7de}"
         "@media(prefers-color-scheme:dark){.i{fill:#f0f6fc}.m{fill:#9da7b3}"
         ".s{stroke:#9da7b3}.r{stroke:#30363d}}</style>")

def svg(h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" '
            f'viewBox="0 0 {W} {h}" font-family="{FONT}">{STYLE}{body}</svg>')

def text(x, y, s, size=11, cls="m", extra=""):
    return (f'<text xml:space="preserve" x="{x}" y="{y}" class="{cls}" '
            f'font-size="{size}" {extra}>{escape(str(s), quote=False)}</text>')

def typed(uid, x, y, line, size, delay, cls="m", dur=0.35):
    """One row of monospace text, revealed left to right. textLength pins the width."""
    w = len(line) * size * 0.6
    return (f'<clipPath id="{uid}"><rect x="{x}" y="{y - size}" width="0" height="{size * 1.3:.1f}">'
            f'<animate attributeName="width" from="0" to="{w:.1f}" begin="{delay:.2f}s" dur="{dur}s" '
            f'fill="freeze"/></rect></clipPath><g clip-path="url(#{uid})">'
            + text(x, y, line, size, cls, f'textLength="{w:.1f}" lengthAdjust="spacingAndGlyphs"')
            + "</g>")

GLYPHS = {
 "M": ["10001","11011","10101","10101","10001","10001","10001"],
 "A": ["01110","10001","10001","11111","10001","10001","10001"],
 "Y": ["10001","10001","01010","00100","00100","00100","00100"],
 "N": ["10001","11001","11001","10101","10011","10011","10001"],
 "K": ["10001","10010","10100","11000","10100","10010","10001"],
}

def banner():
    """Name in character art. Replaced by an ASCII portrait once there is a photo."""
    rows = []
    for r in range(7):
        line = "  ".join("".join("##" if b == "1" else "  " for b in GLYPHS[c][r])
                         for c in HERO_NAME)
        rows += [line, line.replace("#", ":")]
    size = min(12, W / (len(rows[0]) * 0.6))
    x = (W - len(rows[0]) * size * 0.6) / 2
    body = "".join(typed(f"b{i}", x, 16 + i * size, l, size, i * 0.08, "i")
                   for i, l in enumerate(rows) if l.strip())
    return svg(int(24 + len(rows) * size), body)

def heading(word):
    start = len(word) * 16 * 0.6 + 18
    return svg(26, text(0, 18, word, 16, "i", 'font-weight="600"')
               + f'<line x1="{start:.0f}" y1="13" x2="{W}" y2="13" class="r"/>')

def tagline():
    """Lines that type themselves one after another, on a loop."""
    total, body = len(TAGLINES) * 4, ""
    for i, line in enumerate(TAGLINES):
        line = "> " + line + "_"
        w = len(line) * 15 * 0.6
        x, a = (W - w) / 2, i * 4 / total
        times = [0, a, a + 1.6 / total, a + 3.6 / total, a + 3.6 / total, 1]
        widths = [0, 0, w, w, 0, 0]
        body += (f'<clipPath id="t{i}"><rect x="{x:.1f}" y="4" width="0" height="24">'
                 f'<animate attributeName="width" values="{";".join(f"{v:.1f}" for v in widths)}" '
                 f'keyTimes="{";".join(f"{t:.4f}" for t in times)}" dur="{total}s" repeatCount="indefinite"/>'
                 f'</rect></clipPath><g clip-path="url(#t{i})">'
                 + text(f"{x:.1f}", 22, line, 15, "i", f'textLength="{w:.1f}"') + "</g>")
    return svg(32, body)

def extras(user, weeks):
    repos = user["repositories"]["nodes"]
    cells = [(len(repos), "public repos"),
             (sum(r["stargazerCount"] for r in repos), "stars earned"),
             (user["followers"]["totalCount"], "followers")]
    body = "".join(
        text(103 + i * 207, 38, v, 30, "i", 'font-weight="600" text-anchor="middle"')
        + text(103 + i * 207, 58, label, 11, "m", 'text-anchor="middle"')
        for i, (v, label) in enumerate(cells))
    body += "".join(f'<line x1="{x}" y1="10" x2="{x}" y2="62" class="r"/>' for x in (207, 413))
    out = {"numbers.svg": svg(70, body)}

    days = [0] * 7
    for w in weeks:
        for d in w:
            days[d["weekday"]] += d["contributionCount"]
    peak = max(days) or 1
    body = text(0, 14, "when I commit", 11)
    for i, name in enumerate("sun mon tue wed thu fri sat".split()):
        y = 38 + i * 20
        n = round(days[i] / peak * 40)
        body += (text(0, y, name, 12, "i")
                 + typed(f"w{i}", 60, y, "|" * n or ".", 12, 0.2 + i * 0.08)
                 + text(W, y, days[i], 12, "m", 'text-anchor="end"'))
    out["week.svg"] = svg(166, body)
    return out

QUERY = """query($login:String!){user(login:$login){
 followers{totalCount}
 contributionsCollection{contributionCalendar{totalContributions
   weeks{contributionDays{contributionCount weekday}}}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,
   orderBy:{field:PUSHED_AT,direction:DESC}){nodes{
     name url description stargazerCount isArchived
     languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}"""

def fetch(token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-readme"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors") or not (data.get("data") or {}).get("user"):
        sys.exit(f"GitHub API error: {data.get('errors')}")
    return data["data"]["user"]

def streaks(counts):
    best = run = 0
    for c in counts:
        run = run + 1 if c else 0
        best = max(best, run)
    tail = counts[:-1] if counts and not counts[-1] else counts  # today may still be empty
    cur = 0
    for c in reversed(tail):
        if not c:
            break
        cur += 1
    return cur, best

def graphics(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = [w["contributionDays"] for w in cal["weeks"]]
    counts = [d["contributionCount"] for w in weeks for d in w]
    weekly = [sum(d["contributionCount"] for d in w) for w in weeks]
    out = extras(user, weeks)

    peak = max(weekly) or 1
    step = W / max(len(weekly) - 1, 1)
    pts = " ".join(f"{i * step:.1f},{130 - v / peak * 45:.1f}" for i, v in enumerate(weekly))
    out["stats.svg"] = svg(140,
        text(0, 48, cal["totalContributions"], 48, "i", 'font-weight="600"')
        + text(0, 68, "contributions in the last year", 12)
        + text(W, 30, f"{sum(1 for c in counts if c)} active days", 14, "i", 'text-anchor="end"')
        + text(W, 52, f"best week {max(weekly)}", 14, "i", 'text-anchor="end"')
        + '<clipPath id="g"><rect x="0" y="78" height="60" width="0">'
          f'<animate attributeName="width" from="0" to="{W}" begin="0.3s" dur="1.4s" fill="freeze"/>'
          '</rect></clipPath>'
        + f'<polyline clip-path="url(#g)" points="{pts}" fill="none" class="s" stroke-width="2"/>')

    cur, best = streaks(counts)
    out["streak.svg"] = svg(70,
        text(30, 36, cur, 34, "i", 'font-weight="600"') + text(30, 58, "current streak (days)")
        + f'<line x1="310" y1="8" x2="310" y2="62" class="r"/>'
        + text(340, 36, best, 34, "i", 'font-weight="600"') + text(340, 58, "longest streak this year"))

    sizes = {}
    for repo in user["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    body = ""
    for i, (name, n) in enumerate(sorted(sizes.items(), key=lambda kv: (-kv[1], kv[0]))[:5]):
        pct, y = n / total, 16 + i * 22
        cells = round(pct * 40)
        body += (text(0, y, name[:18].lower(), 12, "i")
                 + typed(f"l{i}", 150, y, "#" * cells + "." * (40 - cells), 12, 0.2 + i * 0.1)
                 + text(W, y, f"{pct:.0%}", 12, "m", 'text-anchor="end"'))
    out["langs.svg"] = svg(max(min(len(sizes), 5), 1) * 22 + 6,
                           body or text(0, 16, "no public code yet"))

    ramp = [" .", "::", "++", "##", "@@"]
    body = text(30, 14, "the year, one character block per day", 11)
    for r in range(7):
        line = ""
        for w in weeks:
            v = next((d["contributionCount"] for d in w if d["weekday"] == r), 0)
            line += ramp[0 if v == 0 else 1 if v <= 2 else 2 if v <= 5 else 3 if v <= 9 else 4]
        body += typed(f"y{r}", 30, 36 + r * 11, line, 9, 0.2 + r * 0.08)
    out["year.svg"] = svg(112, body)
    return out

def projects(user):
    repos = [r for r in user["repositories"]["nodes"]
             if r["name"].lower() != LOGIN.lower() and r["name"] not in HIDE and not r["isArchived"]]
    # stars first; ties keep the API's most-recently-pushed order
    repos.sort(key=lambda r: -r["stargazerCount"])
    blocks = []
    for r in repos[:MAX_PROJECTS]:
        langs = ", ".join(e["node"]["name"].lower() for e in r["languages"]["edges"][:3])
        desc = escape(" ".join((r["description"] or "").split()))
        blocks.append(f'<b><a href="{escape(r["url"])}">{escape(r["name"])}</a></b>'
                      + (f' &nbsp;·&nbsp; <samp>{escape(langs)}</samp>' if langs else "")
                      + (f"<br>\n{desc}" if desc else ""))
    return "\n\n".join(blocks) or "Projects coming soon."

def save(name, content):
    with open(name, "w", encoding="utf-8") as f:
        f.write(content)

def main():
    save("ascii.svg", banner()) if not os.path.exists("portrait.lock") else None
    for word in ("about", "stack", "projects", "stats"):
        save(f"hd-{word}.svg", heading(word))
    save("tagline.svg", tagline())
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        for n in ("stats", "streak", "langs", "year", "numbers", "week"):
            save(f"{n}.svg", svg(40, text(0, 24, f"{n}: waiting for the first workflow run", 12)))
        return
    user = fetch(token)
    for name, content in graphics(user).items():
        save(name, content)
    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    block = f"<!-- projects:start -->\n{projects(user)}\n<!-- projects:end -->"
    save("README.md", re.sub(r"<!-- projects:start -->.*?<!-- projects:end -->",
                             lambda _: block, readme, flags=re.S))

if __name__ == "__main__":
    main()

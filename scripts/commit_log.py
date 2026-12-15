"""Draws cards/commit-log-{dark,light}.svg: real contribution squares (fixed)
with a pink snake slithering across them. Stdlib only, so the Action needs no installs."""
import datetime as dt, json, os, re, urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "Deva9102")
OUT = os.environ.get("OUT_DIR", "cards")


def fetch_graphql(token):
    q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"u": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "commit-log"})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    lv = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(d["date"], d["contributionCount"], lv[d["contributionLevel"]])
            for w in weeks for d in w["contributionDays"]]


def fetch_html():
    req = urllib.request.Request(f"https://github.com/users/{USER}/contributions",
                                 headers={"User-Agent": "commit-log"})
    html = urllib.request.urlopen(req, timeout=30).read().decode()
    cells = re.findall(r'data-date="([\d-]+)" id="([^"]+)" data-level="(\d)"', html)
    tips = dict(re.findall(r'for="([^"]+)"[^>]*>(\d+|No) contribution', html))
    return sorted((d, 0 if tips.get(i, "No") == "No" else int(tips[i]), int(l)) for d, i, l in cells)


def stats(days):
    total = sum(c for _, c, _ in days)
    active = sum(1 for _, c, _ in days if c)
    best = run = 0
    for _, c, _ in days:
        run = run + 1 if c else 0
        best = max(best, run)
    busiest = max(days, key=lambda d: d[1])
    return total, active, best, busiest


THEMES = {
    "dark": dict(bg1="#2a1230", bg2="#160b1f", bg3="#0c0712", line="#3a2142", label="#ff5fa8",
                 title="#fbeaf3", sub="#b79bb8", cells=["#221829", "#3b2d5c", "#5a43a0", "#8466d8", "#b8a2ff"],
                 snake="#ff4fa3", head="#ff9ccb", glow="#ff4fa3"),
    "light": dict(bg1="#fff0f7", bg2="#fbf3fa", bg3="#ffffff", line="#ecd3e3", label="#d6246e",
                  title="#2a1230", sub="#7a5f78", cells=["#efe6f2", "#d9ccf2", "#b3a0e8", "#8a6fd6", "#5b3fb0"],
                  snake="#e0287d", head="#ff6fae", glow="#e0287d"),
}
SERIF = "Georgia,'Times New Roman',serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


def render(days, t):
    c = THEMES[t]
    first = dt.date.fromisoformat(days[0][0])
    offset = (first.weekday() + 1) % 7  # Sunday-first rows
    grid = {}
    for i, (d, n, l) in enumerate(days):
        k = i + offset
        grid[(k // 7, k % 7)] = (d, n, l)
    cols = max(x for x, _ in grid) + 1
    S, G = 13, 3; P = S + G
    W = 1000; gx = (W - (cols * P - G)) / 2; gy = 232
    H = gy + 7 * P + 66
    total, active, best, busiest = stats(days)
    bd = dt.date.fromisoformat(busiest[0]).strftime("%b %-d")

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Commit log: {total} contributions">',
         f'<defs><radialGradient id="bg" cx="0.15" cy="0" r="1.3"><stop offset="0" stop-color="{c["bg1"]}"/>'
         f'<stop offset="0.55" stop-color="{c["bg2"]}"/><stop offset="1" stop-color="{c["bg3"]}"/></radialGradient>'
         f'<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.5" result="b"/>'
         f'<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>',
         f'<rect width="{W}" height="{H}" rx="30" fill="url(#bg)" stroke="{c["line"]}"/>',
         f'<text x="44" y="58" font-family="{MONO}" font-size="12.5" font-weight="700" letter-spacing="3" fill="{c["label"]}">COMMIT LOG · REAL GITHUB ACTIVITY</text>',
         f'<text x="44" y="104" font-family="{SERIF}" font-size="34" fill="{c["title"]}">A year of building, <tspan font-style="italic" fill="{c["label"]}">one square at a time.</tspan></text>',
         f'<line x1="44" y1="128" x2="{W-44}" y2="128" stroke="{c["line"]}"/>']
    sx = 44
    for big, small in [(f"{total:,}", "CONTRIBUTIONS"), (str(active), "ACTIVE DAYS"),
                       (f"{best}", "LONGEST STREAK · DAYS"), (bd, f"BUSIEST DAY · {busiest[1]}")]:
        o.append(f'<text x="{sx}" y="164" font-family="{SERIF}" font-size="24" fill="{c["title"]}">{escape(big)}</text>'
                 f'<text x="{sx}" y="180" font-family="{MONO}" font-size="9.5" letter-spacing="1.5" fill="{c["sub"]}">{small}</text>')
        sx += 230
    seen = set()
    for (x, y), (d, n, l) in sorted(grid.items()):
        m = d[:7]
        if y == 0 and m not in seen and x < cols - 2:
            seen.add(m)
            o.append(f'<text x="{gx+x*P:.1f}" y="{gy-10}" font-family="{MONO}" font-size="10" fill="{c["sub"]}">{dt.date.fromisoformat(d):%b}</text>')
    for (x, y), (d, n, l) in grid.items():
        o.append(f'<rect x="{gx+x*P:.1f}" y="{gy+y*P}" width="{S}" height="{S}" rx="4" fill="{c["cells"][l]}"><title>{d}: {n}</title></rect>')

    # snake route: sweep the columns, but only through EMPTY squares,
    # steering around every square that has contributions
    from collections import deque
    free = {k for k, v in grid.items() if v[2] == 0}
    order = [(x, y) for x in range(cols) for y in (range(7) if x % 2 == 0 else range(6, -1, -1)) if (x, y) in free]

    def bfs(a, b):
        prev = {a: None}; q = deque([a])
        while q:
            cur = q.popleft()
            if cur == b:
                out = []
                while cur != a:
                    out.append(cur); cur = prev[cur]
                return out[::-1]
            for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                n = (cur[0] + dx, cur[1] + dy)
                if n in free and n not in prev:
                    prev[n] = cur; q.append(n)
        return None

    route = [order[0]]; seen = {order[0]}
    for tgt in order[1:]:
        if tgt in seen:
            continue
        leg = bfs(route[-1], tgt)
        if leg is None:            # walled in by filled squares: skip it
            continue
        route += leg; seen.update(leg)
    leg = bfs(route[-1], route[0])  # head back to the start so the loop is seamless
    if leg:
        route += leg[:-1]
    pts = [(gx + x * P + S / 2, gy + y * P + S / 2) for x, y in route]
    path = "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    step = 0.09                       # seconds per cell
    dur = len(pts) * step
    seg = 11
    for k in range(seg - 1, -1, -1):
        size = 15 if k == 0 else 14 - k * 0.45
        fill = c["head"] if k == 0 else c["snake"]
        op = 1 - k * 0.045
        o.append(f'<rect x="{-size/2:.1f}" y="{-size/2:.1f}" width="{size:.1f}" height="{size:.1f}" rx="{size/2.4:.1f}" '
                 f'fill="{fill}" opacity="{op:.2f}" filter="url(#glow)">'
                 f'<animateMotion dur="{dur:.2f}s" repeatCount="indefinite" begin="-{(seg-k)*step*0.62+5:.2f}s" path="{path}"/></rect>')
    o.append(f'<text x="44" y="{H-30}" font-family="{MONO}" font-size="10" letter-spacing="1.5" fill="{c["sub"]}">'
             f'LAST 12 MONTHS · REDRAWN DAILY · {dt.date.today():%b %-d, %Y}</text>')
    o.append('</svg>')
    return "\n".join(o)


if __name__ == "__main__":
    tok = os.environ.get("GITHUB_TOKEN")
    try:
        days = fetch_graphql(tok) if tok else fetch_html()
    except Exception:
        days = fetch_html()
    os.makedirs(OUT, exist_ok=True)
    for t in THEMES:
        open(f"{OUT}/commit-log-{t}.svg", "w").write(render(days, t))
    print(f"{len(days)} days, {sum(d[1] for d in days)} contributions")

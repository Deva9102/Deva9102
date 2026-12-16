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
    # navy + mint to match the GitSkins cards, red squares, purple snake
    "dark": dict(h1="#182d42", h2="#0f1d2b", h3="#0b1622", bg1="#1f3d55", bg2="#0f1d2b", bg3="#09131c", line="#22384f", label="#9be8c4",
                 accent="#ffa53d", title="#f2f5f9", sub="#8fa3b8",
                 cells=["#15273a", "#4a1f2b", "#8c2a36", "#d9434d", "#ff7b7b"],
                 snake="#a77bff", head="#e2d2ff", glow="#a77bff",
                 petA="#a77bff", petB="#7c55e0", belly="#d9c8ff", eye="#0d1520", cheek="#ff9fc2", nub="#ffb45c"),
    "light": dict(h1="#eef4fa", h2="#f6f9fc", h3="#ffffff", bg1="#e6f0f8", bg2="#f5f8fb", bg3="#ffffff", line="#d6e1ec", label="#0f8a62",
                  accent="#e8730c", title="#13202d", sub="#5b6b7c",
                  cells=["#e8eef4", "#ffd3d3", "#ff9a9a", "#e8484f", "#a51d26"],
                  snake="#7c4dff", head="#b89cff", glow="#7c4dff",
                  petA="#8f63ff", petB="#6a42e0", belly="#e4d9ff", eye="#1b2230", cheek="#ff8fb8", nub="#f08a24"),
}
SERIF = "Georgia,'Times New Roman',serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


EASE = 'calcMode="spline" keySplines="0.45 0 0.55 1;0.45 0 0.55 1"'


def pet(c, cx, cy, s=0.75, mode="watch"):
    """Our purple pet, drawn at (cx, cy). mode: wave | type | watch"""
    o = [f'<g transform="translate({cx},{cy}) scale({s})">',
         f'<defs><radialGradient id="pb" cx="0.35" cy="0.3" r="0.8"><stop offset="0" stop-color="{c["petA"]}"/>'
         f'<stop offset="1" stop-color="{c["petB"]}"/></radialGradient></defs>',
         '<ellipse cx="0" cy="50" rx="34" ry="6" fill="#000" opacity="0.22"/>',
         f'<g><animateTransform attributeName="transform" type="translate" values="0,0;0,-3;0,0" keyTimes="0;0.5;1" {EASE} dur="2.2s" repeatCount="indefinite"/>',
         f'<path d="M4,-40 q6,-16 18,-14" stroke="{c["petB"]}" stroke-width="3" fill="none" stroke-linecap="round"/><circle cx="23" cy="-54" r="5" fill="{c["nub"]}"/>',
         f'<ellipse cx="-18" cy="44" rx="9" ry="5" fill="{c["petB"]}"/><ellipse cx="18" cy="44" rx="9" ry="5" fill="{c["petB"]}"/>',
         '<ellipse cx="0" cy="0" rx="42" ry="44" fill="url(#pb)"/>',
         f'<ellipse cx="4" cy="20" rx="24" ry="18" fill="{c["belly"]}" opacity="0.3"/>']
    look = {"wave": (0, 0), "type": (0, 3), "watch": (-2.5, 2)}[mode]
    for ex in (-14, 10):
        o.append(f'<ellipse cx="{ex}" cy="-12" rx="8" ry="9" fill="#fff"/>')
        pupil = f'<circle cx="{ex+look[0]}" cy="{-11+look[1]}" r="4.6" fill="{c["eye"]}"/><circle cx="{ex+look[0]-1.5}" cy="{-13+look[1]}" r="1.6" fill="#fff"/>'
        if mode == "watch":   # eyes follow the snake left and right
            pupil = (f'<g><animateTransform attributeName="transform" type="translate" values="-3,0;3,0;-3,0" keyTimes="0;0.5;1" {EASE} dur="5s" repeatCount="indefinite"/>'
                     + pupil + '</g>')
        o.append(pupil)
    o.append(f'<ellipse cx="-24" cy="4" rx="6.5" ry="3.8" fill="{c["cheek"]}" opacity="0.75"/><ellipse cx="22" cy="4" rx="6.5" ry="3.8" fill="{c["cheek"]}" opacity="0.75"/>')
    if mode == "type":
        o.append(f'<path d="M-6,10 q6,4 12,0" stroke="{c["eye"]}" stroke-width="2.4" fill="none" stroke-linecap="round"/>')
    else:
        o.append(f'<path d="M-9,8 q9,9 18,0" stroke="{c["eye"]}" stroke-width="2.6" fill="none" stroke-linecap="round"/>')
    if mode == "wave":        # one arm waving hello
        o.append(f'<ellipse cx="-38" cy="14" rx="8" ry="6" fill="{c["petB"]}"/>')
        o.append(f'<g transform="translate(36,4)"><g><animateTransform attributeName="transform" type="rotate" values="-10;28;-10" keyTimes="0;0.5;1" {EASE} dur="1.1s" repeatCount="indefinite"/>'
                 f'<ellipse cx="10" cy="-12" rx="7" ry="12" fill="{c["petA"]}" transform="rotate(30 10 -12)"/></g></g>')
    o.append('</g>')
    if mode == "type":        # laptop in front, paws tapping the keys
        o.append(f'<rect x="-40" y="14" width="80" height="44" rx="6" fill="{c["line"]}" stroke="{c["sub"]}" stroke-width="1.5"/>'
                 f'<text x="0" y="42" text-anchor="middle" font-family="{MONO}" font-size="15" font-weight="700" fill="{c["label"]}">&lt;/&gt;</text>'
                 f'<rect x="-50" y="56" width="100" height="7" rx="3.5" fill="{c["sub"]}"/>')
        for i, px in enumerate((-22, 22)):
            o.append(f'<ellipse cx="{px}" cy="10" rx="9" ry="6" fill="{c["petA"]}"><animate attributeName="cy" values="10;5;10" keyTimes="0;0.5;1" {EASE} dur="0.45s" begin="{i*0.22}s" repeatCount="indefinite"/></ellipse>')
    o.append('</g>')
    return o


# ---------------- original pixel pets ----------------
PIX = {
 "hamster": ["..kk........kk..",
             ".kppk......kppk.",
             ".kpokkkkkkkkopk.",
             ".koooooooooooook",
             "kooooooooooooook",
             "kooewooooooewook",
             "kooeeooooooeeook",
             "kpoolllnnllloopk",
             "koolllllllllllok",
             "koolllllllllllok",
             ".kollllllllllok.",
             "..kooollllooook.",
             "...kkkkkkkkkk...",
             "..kok......kok.."],
 "rabbit":  ["..kk......kk..",
             ".kwpk....kpwk.",
             ".kwpk....kpwk.",
             ".kwpk....kpwk.",
             ".kwpk....kpwk.",
             ".kwwkkkkkkwwk.",
             "kwwwwwwwwwwwwk",
             "kwwewwwwwwewwk",
             "kwweewwwwweewk",
             "kppwwwnnwwwppk",
             "kwwwwwkkwwwwwk",
             "kwwwwwwwwwwwwk",
             ".kwwwwwwwwwwk.",
             ".kwwwwwwwwwwk.",
             "..kkkkkkkkkk..",
             "..kwk....kwk.."],
 "capy":    [".....kk.kk..........",
             "....kbbkbbkkkkkk....",
             "..kkbbbbbbbbbbbbkk..",
             ".kbbbbbbbbbbbbbbbbk.",
             "kbbebbbbbbbbbbbbbbbk",
             "kbbbbbbbbbbbbbbbbbbk",
             "kdbbbbbbbbbbbbbbbbbk",
             "kddbbbbbbbbbbbbbbbbk",
             ".kbbbbbbbbbbbbbbbbk.",
             "..kkbbbbbbbbbbbbbk..",
             "...kbk.kbk..kbk.kbk.",
             "...kk..kk...kk..kk.."],
 "ghost":   ["....kkkkkk....",
             "..kkwwwwwwkk..",
             ".kwwwwwwwwwwk.",
             "kwwwwwwwwwwwwk",
             "kwwkkwwwwkkwwk",
             "kwwkewwwwkewwk",
             "kwppwwwwwwppwk",
             "kwwwwwkkwwwwwk",
             "kwwwwwwwwwwwwk",
             "kwwwwwwwwwwwwk",
             "kwwwwwwwwwwwwk",
             "kwwkwwkkwwkwwk",
             "kwk.kk..kk.kwk",
             "kk..........kk"],
}
PAL = {"hamster": dict(k="#2a1d17", o="#e8a15a", l="#f8dcb4", p="#ff9fb0", e="#1b1b2a", w="#ffffff", n="#d9667a"),
       "rabbit":  dict(k="#2b2b3a", w="#f4f1ff", p="#ffb3c7", e="#1b1b2a", n="#e8708a"),
       "capy":    dict(k="#3a2416", b="#b9824f", d="#7a5034", e="#1b1b2a"),
       "ghost":   dict(k="#3b3f63", w="#eef0ff", p="#ffb3c7", e="#ffffff")}


def sprite(name, x, y, px=4, grid=None, pal=None):
    """Pixel sprite as merged <rect> runs (crisp edges)."""
    grid = grid or PIX[name]; pal = pal or PAL[name]
    o = ['<g shape-rendering="crispEdges">']
    for r, row in enumerate(grid):
        c = 0
        while c < len(row):
            ch = row[c]
            if ch == ".":
                c += 1; continue
            run = 1
            while c + run < len(row) and row[c + run] == ch:
                run += 1
            o.append(f'<rect x="{x + c*px}" y="{y + r*px}" width="{run*px}" height="{px}" fill="{pal[ch]}"/>')
            c += run
    o.append('</g>')
    return o


def bob(inner, dy=3, dur=1.8):
    E = 'calcMode="spline" keySplines="0.45 0 0.55 1;0.45 0 0.55 1"'
    return [f'<g><animateTransform attributeName="transform" type="translate" values="0,0;0,-{dy};0,0" keyTimes="0;0.5;1" {E} dur="{dur}s" repeatCount="indefinite"/>'] + inner + ['</g>']


def frames(a, b, dur=0.6):
    """Swap between two pixel layers (frame animation)."""
    return ([f'<g><animate attributeName="opacity" values="1;0;1" keyTimes="0;0.5;1" calcMode="discrete" dur="{dur}s" repeatCount="indefinite"/>'] + a + ['</g>']
            + [f'<g opacity="0"><animate attributeName="opacity" values="0;1;0" keyTimes="0;0.5;1" calcMode="discrete" dur="{dur}s" repeatCount="indefinite"/>'] + b + ['</g>'])


def ghost_pet(x, y):
    """Ghost floating gently above the commit squares."""
    E = 'calcMode="spline" keySplines="0.45 0 0.55 1;0.45 0 0.55 1"'
    g = [f'<g><animateTransform attributeName="transform" type="translate" values="0,0;-14,-6;0,0" keyTimes="0;0.5;1" {E} dur="4.8s" repeatCount="indefinite"/>',
         f'<ellipse cx="{x+28}" cy="{y+70}" rx="20" ry="3.5" fill="#000" opacity="0.22"/>']
    g += bob(sprite("ghost", x, y), dy=6, dur=2.4)
    g.append('</g>')
    return g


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
         f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{c["h1"]}"/>'
         f'<stop offset="0.55" stop-color="{c["h2"]}"/><stop offset="1" stop-color="{c["h3"]}"/></linearGradient></defs>',
         f'<rect width="{W}" height="{H}" rx="30" fill="url(#bg)"/>',
         f'<text x="44" y="58" font-family="{MONO}" font-size="12.5" font-weight="700" letter-spacing="3" fill="{c["label"]}">COMMIT LOG · REAL GITHUB ACTIVITY</text>',
         f'<text x="44" y="104" font-family="{SERIF}" font-size="34" fill="{c["title"]}">A year of building, <tspan font-style="italic" fill="{c["accent"]}">one square at a time.</tspan></text>',
         f'<line x1="44" y1="128" x2="{W-120}" y2="128" stroke="{c["line"]}"/>']
    o += ghost_pet(W - 110, 46)
    sx = 44
    for big, small in [(f"{total:,}", "CONTRIBUTIONS"), (str(active), "ACTIVE DAYS"),
                       (f"{best}", "LONGEST STREAK · DAYS"), (bd, f"BUSIEST DAY · {busiest[1]}")]:
        o.append(f'<text x="{sx}" y="164" font-family="{SERIF}" font-size="24" fill="{c["title"]}">{escape(big)}</text>'
                 f'<text x="{sx}" y="180" font-family="{MONO}" font-size="9.5" letter-spacing="1.5" fill="{c["sub"]}">{small}</text>')
        sx += 230
    seen = set()
    for (x, y), (d, n, l) in sorted(grid.items()):
        m = d[:7]
        if y == 0 and m not in seen and x <= cols - 2:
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
    route.append(route[0])          # close the loop so it never jumps
    pts = [(gx + x * P + S / 2, gy + y * P + S / 2) for x, y in route]
    path = "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    step = 0.09                       # seconds per cell
    dur = (len(pts) - 1) * step
    seg = 8                           # shorter body = less to animate
    def mover(shape, k):
        return (shape + f'<animateMotion dur="{dur:.2f}s" repeatCount="indefinite" calcMode="linear" '
                f'begin="-{(seg-k)*step*0.62+5:.2f}s" path="{path}"/></rect>')
    # soft halo around the head (a translucent shape, no blur filter, so it stays smooth)
    o.append(mover(f'<rect x="-12" y="-12" width="24" height="24" rx="10" fill="{c["glow"]}" opacity="0.22">', 0))
    for k in range(seg - 1, -1, -1):
        size = 15 if k == 0 else 14 - k * 0.55
        fill = c["head"] if k == 0 else c["snake"]
        op = 1 - k * 0.06
        o.append(mover(f'<rect x="{-size/2:.1f}" y="{-size/2:.1f}" width="{size:.1f}" height="{size:.1f}" rx="{size/2.4:.1f}" '
                       f'fill="{fill}" opacity="{op:.2f}">', k))
    o.append(f'<text x="44" y="{H-30}" font-family="{MONO}" font-size="10" letter-spacing="1.5" fill="{c["sub"]}">'
             f'LAST 12 MONTHS · REDRAWN EVERY 12 HOURS · {dt.date.today():%b %-d, %Y}</text>')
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

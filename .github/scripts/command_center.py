"""Command Center v2 — renders every panel of the profile from public GitHub data.
  python command_center.py data.json assets/ [accent]
accent: amber (default) | green | cyan | red | violet | mono — or set ACCENT in the workflow.
All panels come in -dark and -light versions; animation is subtle and never hides content if it doesn't play."""
import datetime as dt, json, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from livekit import stats, embed, amp  # noqa: E402

SANS, MONO = "'Inter',Helvetica,Arial,sans-serif", "'IBM Plex Mono',Menlo,Consolas,monospace"
ICONS = json.load(open(Path(__file__).parent / "icons.json"))
ACCENTS = {  # (dark mode, light mode)
    "amber": ("#FFB224", "#B86E00"), "green": ("#3DDC84", "#14803F"), "cyan": ("#4CC9F0", "#0A78A0"),
    "red": ("#FF5A52", "#C42B24"), "violet": ("#B794FF", "#6B3FD0"), "mono": ("#F2F2F2", "#111111"),
}
BASE = {
    "dark": dict(panel="#0E1114", bg="#0A0C0F", line="#22272E", line2="#2F353E", text="#E8EAED", muted="#8B929C", faint="#4A515B", cell="#161A1F"),
    "light": dict(panel="#FFFFFF", bg="#FAFAF8", line="#DADDE2", line2="#C5CAD2", text="#101318", muted="#5A626D", faint="#A7AEB8", cell="#EEF0F2"),
}
W = 1000
CSS = ("<style>"
       ".led{animation:led 2.4s ease-in-out infinite}@keyframes led{50%{opacity:.3}}"
       ".blink{animation:bl 1.1s steps(1) infinite}@keyframes bl{50%{opacity:0}}"
       ".rise{animation:rise .7s cubic-bezier(.2,.8,.2,1) backwards}@keyframes rise{from{opacity:0;transform:translateY(8px)}}"
       ".fade{animation:fade .5s ease-out backwards}@keyframes fade{from{opacity:0}}"
       ".grow{animation:grow 1.1s cubic-bezier(.2,.8,.2,1) backwards;transform-box:fill-box;transform-origin:left}@keyframes grow{from{transform:scaleX(0)}}"
       "</style>")


def theme(mode, accent):
    t = dict(BASE[mode])
    t["accent"] = ACCENTS[accent][0 if mode == "dark" else 1]
    t["on_accent"] = "#0A0C0F" if mode == "dark" else "#FFFFFF"
    return t


def T(x, y, s, t, size=12, w=500, fill=None, anchor="start", fam=MONO, ls=0, cls=""):
    c = f' class="{cls}"' if cls else ""
    return (f'<text{c} x="{x}" y="{y}" font-family="{fam}" font-size="{size}" font-weight="{w}" fill="{fill or t["text"]}" '
            f'text-anchor="{anchor}" letter-spacing="{ls}">{amp(s)}</text>')


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{CSS}{body}</svg>'


def frame(w, h, t, title, right="", led=True):
    return (f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="10" fill="{t["panel"]}" stroke="{t["line2"]}" stroke-width="1.2"/>'
            f'<path d="M1 40H{w-1}" stroke="{t["line"]}"/>'
            f'<rect{" class=\"led\"" if led else ""} x="20" y="16" width="8" height="8" fill="{t["accent"]}"/>' + T(38, 25, title, t, 11.5, 600, ls=1.6) +
            (T(w - 20, 25, right, t, 11, 500, fill=t["muted"], anchor="end", ls=1) if right else ""))


MONOGRAM = {"csharp": "C#", "groq": "GQ", "linkedin": "in", "mitre": "ATT"}


def icon(slug, x, y, s, t, label=None, hl=False):
    """Square tile with a monochrome brand glyph (Simple Icons, CC0) or a lettered tile when no logo exists."""
    o = f'<rect x="{x}" y="{y}" width="{s}" height="{s}" rx="{s*.22:.1f}" fill="{t["cell"]}" stroke="{t["accent"] if hl else t["line2"]}"/>'
    fill = t["accent"] if hl else t["text"]
    if slug == "globe":                       # portfolio: a simple drawn globe
        cx, cy, r = x + s / 2, y + s / 2, s * .28
        o += (f'<g fill="none" stroke="{fill}" stroke-width="{s*.06:.2f}"><circle cx="{cx}" cy="{cy}" r="{r:.2f}"/>'
              f'<ellipse cx="{cx}" cy="{cy}" rx="{r*.45:.2f}" ry="{r:.2f}"/><path d="M{cx-r:.2f} {cy}H{cx+r:.2f}"/></g>')
    elif slug in ICONS:
        k = s * .56 / 24
        o += f'<path transform="translate({x + s*.22:.2f} {y + s*.22:.2f}) scale({k:.4f})" d="{ICONS[slug]["d"]}" fill="{fill}"/>'
    else:
        m = MONOGRAM.get(slug, slug[:2].upper())
        o += T(x + s / 2, y + s / 2 + s * .14, m, t, s * (.36 if len(m) < 3 else .27), 700, fill=fill, anchor="middle", fam=SANS)
    if label:
        o += T(x + s / 2, y + s + 15, label, t, 9.5, 500, fill=t["muted"], anchor="middle", ls=.6)
    return o


def ago(day, today):
    n = (today - dt.date.fromisoformat(day)).days
    return "today" if n == 0 else "1 day ago" if n == 1 else f"{n} days ago" if n < 60 else f"{n // 30} months ago" if n < 730 else f"{n // 365} years ago"


# ---------------------------------------------------------------------------------------------- header
def header(d, t):
    H = 440
    o = [f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="10" fill="{t["panel"]}" stroke="{t["line2"]}" stroke-width="1.2"/>',
         f'<path d="M1 44H{W-1}M1 {H-40}H{W-1}" stroke="{t["line"]}"/>',
         f'<rect x="20" y="17" width="10" height="10" fill="{t["accent"]}"/>' + T(40, 27, "JCG/OPS", t, 12, 700, ls=1.6)]
    x = 190
    for i, tab in enumerate(["OVERVIEW", "MODULES", "TELEMETRY", "LOADOUT", "CHANNEL"]):
        o.append(T(x, 27, tab, t, 11, 600 if i == 0 else 500, fill=t["text"] if i == 0 else t["muted"], ls=1.2))
        if i == 0:
            o.append(f'<rect class="grow" x="{x}" y="41" width="{len(tab)*8.1:.0f}" height="3" fill="{t["accent"]}"/>')
        x += len(tab) * 8.1 + 34
    o.append(f'<circle class="led" cx="{W-196}" cy="23" r="4" fill="{t["accent"]}"/>' + T(W - 186, 27, "ONLINE · BEIRUT UTC+02", t, 11, 500, fill=t["muted"], ls=1))
    o += [T(32, 92, "OPERATOR", t, 11, 600, fill=t["muted"], ls=2, cls="fade"),
          f'<g class="rise">{T(30, 150, "Jean Claude Geagea", t, 54, 800, fam=SANS, ls=-1.6)}</g>',
          f'<g class="rise" style="animation-delay:.12s">{T(32, 186, "Software & Security Engineer", t, 20, 500, fam=SANS, fill=t["muted"])}</g>']
    lines = ["builds web apps, then tries to break them,", "then ships the tools that catch the problems:", "security tooling · AI agents · automation."]
    for i, line in enumerate(lines):
        o.append(f'<g class="rise" style="animation-delay:{.25 + i*.12:.2f}s">' + T(32, 232 + i * 24, ">", t, 14, 600, fill=t["accent"]) + T(50, 232 + i * 24, line, t, 14, 500) + "</g>")
    o.append(f'<rect class="blink" x="{50 + len(lines[-1]) * 8.4 + 4:.0f}" y="{232 + 2*24 - 12}" width="8" height="15" fill="{t["accent"]}"/>')
    s = stats(d)
    since = d.get("created", "2021")[:4]
    for i, (num, lab) in enumerate([(f"{len(MODULES):02d}", "FLAGSHIP PROJECTS"), ("~2K", "PYPI DOWNLOADS"), (since, "ON GITHUB SINCE"), (f"{s['total']:,}", "CONTRIBUTIONS · 12 MO")]):
        bx = 32 + i * 150
        o.append(f'<path d="M{bx} 322V366" stroke="{t["accent"] if i == 0 else t["line2"]}" stroke-width="2"/>')
        o.append(f'<g class="rise" style="animation-delay:{.6 + i*.08:.2f}s">' + T(bx + 14, 348, num, t, 25, 800, fam=SANS, ls=-.5) + T(bx + 14, 366, lab, t, 9.5, 600, fill=t["muted"], ls=1.1) + "</g>")
    sx, sy, sw = 652, 72, 316
    o.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="286" rx="6" fill="{t["bg"]}" stroke="{t["line"]}"/>')
    o.append(T(sx + 18, sy + 28, "SYSTEM STATUS", t, 11, 600, ls=1.6) + T(sx + sw - 18, sy + 28, "5/5 OK", t, 11, 600, fill=t["accent"], anchor="end", ls=1))
    o.append(f'<path d="M{sx} {sy+44}H{sx+sw}" stroke="{t["line"]}"/>')
    rows = [("SECURITY TOOLING", "ACTIVE"), ("AI AGENTS", "ACTIVE"), ("WEB APPS", "SHIPPED"), ("AUTOMATION", "RUNNING"), ("COFFEE LEVEL", "NOMINAL")]
    for i, (k, v) in enumerate(rows):
        yy = sy + 82 + i * 40
        on = i < 4
        o.append(f'<circle class="led" style="animation-delay:{i*.45:.2f}s" cx="{sx + 24}" cy="{yy - 4}" r="3.5" fill="{t["accent"]}" fill-opacity="{1 if on else .45}"/>')
        o.append(T(sx + 38, yy, k, t, 12, 600, ls=.6) + T(sx + 38 + len(k) * 7.5 + 6, yy, "." * (22 - len(k)), t, 12, 400, fill=t["faint"]))
        o.append(f'<rect x="{sx + sw - 96}" y="{yy - 15}" width="78" height="21" rx="3" fill="none" stroke="{t["accent"] if on else t["line2"]}"/>'
                 + T(sx + sw - 57, yy, v, t, 10.5, 600, fill=t["accent"] if on else t["muted"], anchor="middle", ls=1))
    fy = H - 15
    for x_, s_ in [(32, "LAT 33.89N · LON 35.50E"), (290, "PUBLIC WORK ONLY"), (500, "SECURITY · AI · WEB · AUTOMATION")]:
        o.append(T(x_, fy, s_, t, 10.5, 500, fill=t["muted"], ls=1))
    o.append(T(W - 32, fy, f"UPDATED {s['updated']}", t, 10.5, 500, fill=t["muted"], anchor="end", ls=1))
    return svg(W, H, "".join(o))


# ---------------------------------------------------------------------------------------------- modules
MODULES = [
    dict(repo="owasp-guard", num="01", name="owasp-guard-cli", status="SHIPPED", lang="Python",
         desc=["A command-line scanner that asks an LLM to check", "code against all 10 OWASP Top 10 (2021) categories", "across 50+ file types, with JSON and Markdown reports."],
         icons=[("python", "PYTHON"), ("owasp", "OWASP"), ("githubactions", "ACTIONS"), ("pypi", "PYPI")], metric="~2K DOWNLOADS ON PYPI"),
    dict(repo="soc_ai_triage_assisstant", num="02", name="SOC AI Triage Assistant", status="ACTIVE", lang="Python",
         desc=["Five AI agents read TXT, LOG and CSV logs, detect", "eight attack types, map them to MITRE ATT&CK and", "explain them for nine roles, from analyst to CISO."],
         icons=[("python", "PYTHON"), ("fastapi", "FASTAPI"), ("langchain", "LANGCHAIN"), ("groq", "GROQ"), ("streamlit", "STREAMLIT")], metric="5 AGENTS · 8 ATTACK TYPES"),
    dict(repo="lendloop", num="03", name="LendLoop", status="SHIPPED", lang="TypeScript",
         desc=["A neighborhood tool-lending board: list tools, request", "them for a date range, approve and track returns,", "live across users, with n8n sending the reminders."],
         icons=[("typescript", "TS"), ("nextdotjs", "NEXT.JS"), ("convex", "CONVEX"), ("clerk", "CLERK"), ("n8n", "N8N")], metric="REAL-TIME · AUTOMATED"),
    dict(repo="HomeServiceDjango", num="04", name="HomeServiceDjango", status="ARCHIVED", lang="Python · HTML",
         desc=["Find and book electricians, plumbers and carpenters:", "browse services, view providers and make bookings", "in one Django app."],
         icons=[("python", "PYTHON"), ("django", "DJANGO"), ("html5", "HTML"), ("css", "CSS")], metric="BOOKING WEB APP"),
]


def module(d, t, m):
    Wc, H = 490, 330
    hl = m["status"] != "ARCHIVED"
    pushed = next((r["pushed"] for r in d["repos"] if r["name"].lower() == m["repo"].lower()), None)
    today = dt.date.today()
    o = [f'<rect x="1" y="1" width="{Wc-2}" height="{H-2}" rx="10" fill="{t["panel"]}" stroke="{t["line2"]}" stroke-width="1.2"/>',
         f'<path d="M1 40H{Wc-1}M1 {H-42}H{Wc-1}" stroke="{t["line"]}"/>',
         f'<rect{" class=\"led\"" if hl else ""} x="20" y="16" width="8" height="8" fill="{t["accent"] if hl else t["faint"]}"/>' + T(38, 25, f"MODULE {m['num']}", t, 11, 600, ls=1.6),
         f'<rect x="{Wc - 112}" y="12" width="92" height="20" rx="3" fill="none" stroke="{t["accent"] if hl else t["line2"]}"/>'
         + T(Wc - 66, 26, m["status"], t, 10.5, 600, fill=t["accent"] if hl else t["muted"], anchor="middle", ls=1),
         T(22, 82, m["name"], t, 25, 700, fam=SANS, ls=-.6),
         T(22, 104, m["metric"], t, 10.5, 600, fill=t["accent"] if hl else t["muted"], ls=1.2)]
    o += [T(22, 136 + i * 21, s, t, 13.5, 400, fam=SANS, fill=t["muted"]) for i, s in enumerate(m["desc"])]
    for i, (slug, lab) in enumerate(m["icons"]):
        o.append(f'<g class="rise" style="animation-delay:{.15 + i*.07:.2f}s">{icon(slug, 22 + i * 66, 206, 34, t, lab)}</g>')
    fy = H - 16
    o.append(T(22, fy, "LANG", t, 10.5, 600, fill=t["muted"], ls=1) + T(66, fy, m["lang"], t, 11.5, 500))
    if pushed:
        o.append(T(200, fy, "PUSHED", t, 10.5, 600, fill=t["muted"], ls=1) + T(258, fy, ago(pushed, today), t, 11.5, 500))
    o.append(T(Wc - 22, fy, "OPEN →", t, 11, 600, fill=t["accent"], anchor="end", ls=1.2))
    return svg(Wc, H, "".join(o))


# ---------------------------------------------------------------------------------------------- heatmap cells
def quartiles(c):
    nz = sorted(x for x in c if x)
    return [nz[int(len(nz) * f)] if nz else 1 for f in (.25, .5, .75)]


def tip(n, day):
    """Tooltip text, as on GitHub: shown on hover when the SVG is opened on its own."""
    what = "No contributions" if n == 0 else "1 contribution" if n == 1 else f"{n:,} contributions"
    return f"{what} on {day:%A, %B} {day.day}, {day.year}"


def cell(x, y, size, n, day, q, t):
    if n == 0:
        fill = f'fill="{t["cell"]}"'
    else:
        op = .3 if n <= q[0] else .5 if n <= q[1] else .75 if n <= q[2] else 1
        fill = f'fill="{t["accent"]}" fill-opacity="{op}"'
    return (f'<rect class="d" x="{x}" y="{y}" width="{size}" height="{size}" rx="2" {fill} data-date="{day.isoformat()}" '
            f'data-count="{n}"><title>{tip(n, day)}</title></rect>')


def hover_css(t):
    return f'<style>.d:hover{{stroke:{t["text"]};stroke-width:1.5}}</style>'


def streak_of(c):
    best = cur = 0
    for x in c:
        cur = cur + 1 if x else 0
        best = max(best, cur)
    return best


# ---------------------------------------------------------------------------------------------- telemetry
def telemetry(d, t):
    s = stats(d)
    H = 340
    o = [frame(W, H, t, "TELEMETRY · LAST 12 MONTHS", "PUBLIC GITHUB DATA")]
    c, start = d["counts"], s["start"]
    q = quartiles(c)
    o.append(hover_css(t))
    size, gap, x0, y0 = 11, 3, 32, 82
    lead = (start.weekday() + 1) % 7
    last_m, cols = None, {}
    for i, n in enumerate(c):
        k = i + lead
        col, row = k // 7, k % 7
        x, y = x0 + col * (size + gap), y0 + row * (size + gap)
        day = start + dt.timedelta(days=i)
        if (row == 0 or i == 0) and day.month != last_m and day.day <= 7:
            o.append(T(x, y0 - 10, day.strftime("%b").upper(), t, 9.5, 500, fill=t["muted"], ls=.6))
            last_m = day.month
        cols.setdefault(col, []).append(cell(x, y, size, n, day, q, t))
    for col, cells in cols.items():   # columns fade in left to right, once
        o.append(f'<g class="fade" style="animation-delay:{col * .025:.3f}s">{"".join(cells)}</g>')
    ly = y0 + 7 * (size + gap) + 14
    o.append(T(x0, ly + 8, "LESS", t, 9.5, 500, fill=t["muted"], ls=.6))
    for j, op in enumerate([0, .3, .5, .75, 1]):
        fill = f'fill="{t["cell"]}"' if op == 0 else f'fill="{t["accent"]}" fill-opacity="{op}"'
        o.append(f'<rect x="{x0 + 38 + j*15}" y="{ly}" width="11" height="11" rx="2" {fill}/>')
    o.append(T(x0 + 38 + 5 * 15 + 6, ly + 8, "MORE", t, 9.5, 500, fill=t["muted"], ls=.6))
    rx = 812
    o.append(f'<path d="M{rx - 24} 56V{y0 + 7*(size+gap)}" stroke="{t["line"]}"/>')
    o.append(T(rx, 100, f"{s['total']:,}", t, 40, 800, fam=SANS, ls=-1) + T(rx, 120, "CONTRIBUTIONS", t, 10.5, 600, fill=t["muted"], ls=1.4))
    for j, (k, v) in enumerate([("ACTIVE DAYS", f"{s['active']}/{s['days']}"), ("LONGEST STREAK", f"{s['streak']} DAYS"), ("BUSIEST DAY", f"{s['best']}")]):
        yy = 152 + j * 22
        o.append(T(rx, yy, k, t, 10.5, 500, fill=t["muted"], ls=.8) + T(W - 32, yy, v, t, 11.5, 600, anchor="end"))
    by = 262
    o.append(f'<path d="M20 {by - 26}H{W-20}" stroke="{t["line"]}"/>')
    o.append(T(32, by - 8, "LANGUAGE MIX · PUBLIC REPOS", t, 10.5, 600, fill=t["muted"], ls=1.2))
    o.append(T(W - 32, by - 8, f"{s['repos']} PUBLIC REPOSITORIES", t, 10.5, 500, fill=t["muted"], anchor="end", ls=.8))
    x, bw, ops = 32, W - 64, [1, .62, .42, .26, .14]
    for j, (name, pct) in enumerate(s["shares"]):
        w = bw * pct / 100
        fill = f'fill="{t["accent"]}"' if j == 0 else f'fill="{t["text"]}" fill-opacity="{ops[j]}"'
        o.append(f'<rect class="grow" style="animation-delay:{.2 + j*.1:.1f}s" x="{x:.1f}" y="{by}" width="{max(w - 2, 1):.1f}" height="10" rx="2" {fill}/>')
        x += w
    slug = {"Python": "python", "JavaScript": "javascript", "TypeScript": "typescript", "HTML": "html5", "CSS": "css", "Java": "openjdk"}
    lx = 32
    for j, (name, pct) in enumerate(s["shares"]):
        if name in slug:
            o.append(icon(slug[name], lx, by + 22, 20, t, hl=(j == 0)))
            tx = lx + 28
        else:
            fill = f'fill="{t["text"]}" fill-opacity="{ops[j]}"'
            o.append(f'<rect x="{lx + 5}" y="{by + 27}" width="10" height="10" rx="2" {fill}/>')
            tx = lx + 24
        label = f"{name.upper()} {pct:.1f}%"
        o.append(T(tx, by + 36, label, t, 11, 500, ls=.4))
        lx = tx + len(label) * 7 + 30
    return svg(W, H, "".join(o))


# ---------------------------------------------------------------------------------------------- one panel per year
def year_panel(t, year, yd):
    """A GitHub-style calendar for one calendar year: weeks as columns (Sunday on top), month and weekday labels,
    a tooltip with the date on every square, and the year's totals underneath."""
    c, start = yd["counts"], dt.date.fromisoformat(yd["start"])
    total, q = sum(c), quartiles(c)
    size, step, x0, y0 = 13, 16, 64, 84
    lead = (start.weekday() + 1) % 7
    H = y0 + 7 * step + 64
    o = [frame(W, H, t, f"CONTRIBUTIONS · {year}", f"{total:,} CONTRIBUTION{'S' if total != 1 else ''} IN {year}", led=False),
         hover_css(t)]
    for row, lab in ((1, "MON"), (3, "WED"), (5, "FRI")):
        o.append(T(x0 - 10, y0 + row * step + 10, lab, t, 9.5, 500, fill=t["muted"], anchor="end", ls=.6))
    cols, last_m, last_col = {}, None, -9
    for i, n in enumerate(c):
        k = i + lead
        col, row = k // 7, k % 7
        x, y = x0 + col * step, y0 + row * step
        day = start + dt.timedelta(days=i)
        if (row == 0 or i == 0) and day.month != last_m:   # label a month at its first full week, like GitHub
            if col - last_col >= 3:
                o.append(T(x, y0 - 10, day.strftime("%b").upper(), t, 9.5, 500, fill=t["muted"], ls=.6))
                last_col = col
            last_m = day.month
        cols.setdefault(col, []).append(cell(x, y, size, n, day, q, t))
    for col, cells in cols.items():
        o.append(f'<g class="fade" style="animation-delay:{col * .015:.3f}s">{"".join(cells)}</g>')
    fy = y0 + 7 * step + 34
    o.append(f'<path d="M20 {fy - 22}H{W-20}" stroke="{t["line"]}"/>')
    best = max(range(len(c)), key=lambda i: c[i])
    facts = [("ACTIVE DAYS", f"{sum(1 for x in c if x)}/{len(c)}"), ("LONGEST STREAK", f"{streak_of(c)} DAYS")]
    if c[best]:
        bd = start + dt.timedelta(days=best)
        facts.append(("BUSIEST DAY", f"{bd:%b} {bd.day} · {c[best]}".upper()))
    x = 32
    for k_, v in facts:
        o.append(T(x, fy, k_, t, 10, 500, fill=t["muted"], ls=.8) + T(x + len(k_) * 6.6 + 10, fy, v, t, 11, 600))
        x += len(k_) * 6.6 + 10 + len(v) * 7.2 + 34
    lx = W - 32 - (38 + 5 * 15 + 6 + 30)
    o.append(T(lx, fy, "LESS", t, 9.5, 500, fill=t["muted"], ls=.6))
    for j, op in enumerate([0, .3, .5, .75, 1]):
        fill = f'fill="{t["cell"]}"' if op == 0 else f'fill="{t["accent"]}" fill-opacity="{op}"'
        o.append(f'<rect x="{lx + 38 + j*15}" y="{fy - 9}" width="11" height="11" rx="2" {fill}/>')
    o.append(T(lx + 38 + 5 * 15 + 6, fy, "MORE", t, 9.5, 500, fill=t["muted"], ls=.6))
    return svg(W, H, "".join(o))


HISTORY_START, HISTORY_END = "<!-- contribution-history:start -->", "<!-- contribution-history:end -->"


def history_markdown(d):
    """The README block listing every year, newest first, each one a collapsible panel."""
    raw = f"https://raw.githubusercontent.com/{d['login']}/{d['login']}/main/assets"
    out = [HISTORY_START,
           "<p align=\"center\"><sub>CONTRIBUTION HISTORY · OPEN A YEAR · CLICK ITS PANEL, THEN HOVER ANY SQUARE FOR THE DATE</sub></p>"]
    for y in sorted(d.get("years", {}), reverse=True):
        total = sum(d["years"][y]["counts"])
        out.append(f"<details><summary><b>{y}</b> · {total:,} contribution{'s' if total != 1 else ''}</summary>\n\n"
                   f'<a href="{raw}/year-{y}-dark.svg"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/year-{y}-dark.svg" />'
                   f'<source media="(prefers-color-scheme: light)" srcset="./assets/year-{y}-light.svg" />'
                   f'<img src="./assets/year-{y}-dark.svg" alt="Contribution calendar for {y}: {total:,} contributions." width="100%" /></picture></a>\n\n</details>')
    out.append(HISTORY_END)
    return "\n".join(out)


def update_readme(d, path):
    path = Path(path)
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    if HISTORY_START not in text or HISTORY_END not in text:
        return
    a, b = text.index(HISTORY_START), text.index(HISTORY_END) + len(HISTORY_END)
    new = text[:a] + history_markdown(d) + text[b:]
    if new != text:
        path.write_text(new, encoding="utf-8")


# ---------------------------------------------------------------------------------------------- activity log
def activity(d, t):
    repos = sorted(d["repos"], key=lambda r: r["pushed"], reverse=True)[:6]
    H = 60 + len(repos) * 32 + 14
    today = dt.date.today()
    o = [frame(W, H, t, "ACTIVITY LOG", "LATEST PUSH PER PUBLIC REPO")]
    for i, r in enumerate(repos):
        y = 76 + i * 32
        o.append(f'<g class="rise" style="animation-delay:{i*.08:.2f}s">')
        o.append(T(32, y, r["pushed"], t, 12, 500, fill=t["muted"]))
        o.append(f'<circle{" class=\"led\"" if i == 0 else ""} cx="148" cy="{y - 4}" r="3.5" fill="{t["accent"] if i == 0 else t["faint"]}"/>')
        o.append(f'<rect x="164" y="{y - 14}" width="46" height="19" rx="3" fill="none" stroke="{t["line2"]}"/>' + T(187, y, "PUSH", t, 10, 600, fill=t["muted"], anchor="middle", ls=1))
        o.append(T(226, y, r["name"], t, 13, 600))
        if r.get("lang"):
            o.append(T(560, y, r["lang"], t, 12, 500, fill=t["muted"]))
        o.append(T(W - 32, y, ago(r["pushed"], today), t, 12, 500, fill=t["muted"], anchor="end"))
        o.append("</g>")
        if i < len(repos) - 1:
            o.append(f'<path d="M32 {y + 14}H{W-32}" stroke="{t["line"]}" stroke-dasharray="2 3"/>')
    return svg(W, H, "".join(o))


# ---------------------------------------------------------------------------------------------- loadout
LOADOUT = [
    ("SECURITY", [("owasp", "OWASP"), ("mitre", "MITRE"), ("jsonwebtokens", "JWT"), ("splunk", "SPLUNK"), ("selenium", "SELENIUM")]),
    ("AI", [("langchain", "LANGCHAIN"), ("claude", "CLAUDE"), ("groq", "GROQ"), ("streamlit", "STREAMLIT")]),
    ("LANGUAGES", [("python", "PYTHON"), ("typescript", "TS"), ("javascript", "JS"), ("openjdk", "JAVA"), ("cplusplus", "C++"),
                   ("csharp", "C#"), ("gnubash", "BASH"), ("html5", "HTML"), ("css", "CSS")]),
    ("WEB", [("react", "REACT"), ("nextdotjs", "NEXT.JS"), ("nodedotjs", "NODE"), ("express", "EXPRESS"), ("fastapi", "FASTAPI"),
             ("django", "DJANGO"), ("flask", "FLASK"), ("spring", "SPRING"), ("dotnet", ".NET"), ("tailwindcss", "TAILWIND")]),
    ("DATA", [("postgresql", "POSTGRES"), ("mysql", "MYSQL"), ("mongodb", "MONGO"), ("sqlite", "SQLITE"), ("convex", "CONVEX")]),
    ("OPS & TOOLS", [("docker", "DOCKER"), ("n8n", "N8N"), ("githubactions", "ACTIONS"), ("git", "GIT"), ("linux", "LINUX"),
                     ("postman", "POSTMAN"), ("pypi", "PYPI"), ("figma", "FIGMA")]),
]


def loadout(t):
    rowH = 78
    H = 56 + len(LOADOUT) * rowH + 8
    o = [frame(W, H, t, "LOADOUT", "LANGUAGES & TOOLS")]
    k = 0
    for i, (cat, items) in enumerate(LOADOUT):
        y = 58 + i * rowH
        o.append(T(32, y + 26, cat, t, 11.5, 600, fill=t["accent"], ls=1.6) + T(32, y + 44, f"{len(items):02d} ITEMS", t, 9.5, 500, fill=t["muted"], ls=1))
        for j, (slug, lab) in enumerate(items):
            o.append(f'<g class="rise" style="animation-delay:{.05 + k*.025:.3f}s">{icon(slug, 170 + j * 80, y + 6, 36, t, lab)}</g>')
            k += 1
        if i < len(LOADOUT) - 1:
            o.append(f'<path d="M32 {y + rowH - 6}H{W-32}" stroke="{t["line"]}" stroke-dasharray="2 3"/>')
    return svg(W, H, "".join(o))


# ---------------------------------------------------------------------------------------------- channel
def channel(t):
    H = 210
    o = [frame(W, H, t, "OPEN CHANNEL", "NO TICKET REQUIRED"),
         T(32, 86, "EMAIL", t, 11, 600, fill=t["muted"], ls=1.6),
         T(30, 126, "jeanclaude.geagea@gmail.com", t, 32, 700, fam=SANS, ls=-.8),
         T(32, 166, "> say hi — questions, ideas and collaborations welcome.", t, 13, 500, fill=t["muted"])]
    o.append(f'<rect class="blink" x="{32 + 55 * 7.8 + 6:.0f}" y="155" width="8" height="14" fill="{t["accent"]}"/>')
    for i, (slug, k, v) in enumerate([("globe", "PORTFOLIO", "jeanclaude.is-a.dev"), ("linkedin", "LINKEDIN", "in/jeanclaudegeagea"), ("instagram", "INSTAGRAM", "@jeanclaude.geagea")]):
        y = 70 + i * 40
        o.append(icon(slug, 640, y, 26, t) + T(678, y + 17, k, t, 10.5, 600, fill=t["muted"], ls=1.3) + T(W - 32, y + 17, v, t, 13, 600, anchor="end"))
    return svg(W, H, "".join(o))


def render_all(d, out, accent="amber", fonts=None):
    out = Path(out)
    fonts = fonts or out / "fonts"
    for mode in ("dark", "light"):
        t = theme(mode, accent)
        files = {"header": header(d, t), "telemetry": telemetry(d, t), "activity": activity(d, t), "loadout": loadout(t), "channel": channel(t)}
        for m in MODULES:
            files["module-" + m["num"]] = module(d, t, m)
        for y, yd in d.get("years", {}).items():
            files[f"year-{y}"] = year_panel(t, y, yd)
        for n, c in files.items():
            (out / f"{n}-{mode}.svg").write_text(embed(c, fonts), encoding="utf-8")
    update_readme(d, out.resolve().parent / "README.md")


if __name__ == "__main__":
    data = json.load(open(sys.argv[1]))
    accent = (sys.argv[3] if len(sys.argv) > 3 else os.environ.get("ACCENT", "amber")).lower()
    if accent not in ACCENTS:
        sys.exit(f"unknown accent '{accent}', choose from {', '.join(ACCENTS)}")
    render_all(data, sys.argv[2], accent)
    print(f"profile panels rendered ({accent})")

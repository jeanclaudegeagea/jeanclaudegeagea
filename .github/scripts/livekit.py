"""Shared helpers for the live panels: stats from data.json, and font embedding from committed .woff2 files
(so the Action needs no extra packages)."""
import base64, datetime as dt, re
from pathlib import Path


def stats(d):
    c = d["counts"]
    start = dt.date.fromisoformat(d["calendar_start"])
    total, active = sum(c), sum(1 for x in c if x)
    best = max(range(len(c)), key=lambda i: c[i])
    streak = cur = 0
    for x in c:
        cur = cur + 1 if x else 0
        streak = max(streak, cur)
    weeks = [sum(c[i:i + 7]) for i in range(0, len(c), 7)]
    langs = d["languages"]
    lt = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])
    shares = [(k, v / lt * 100) for k, v in top[:4]]
    other = 100 - sum(p for _, p in shares)
    if other > 0.05:
        shares.append(("Other", other))
    last = max(d["repos"], key=lambda r: r["pushed"]) if d["repos"] else None
    return dict(total=total, active=active, days=len(c), best=c[best], best_day=start + dt.timedelta(days=best),
                streak=streak, weeks=weeks, start=start, shares=shares, last=last,
                repos=len(d["repos"]), updated=dt.date.today().isoformat())


def _font_b64(path, chars):
    try:
        import io
        from fontTools import subset
        from fontTools.ttLib import TTFont
        font = TTFont(path)
        opts = subset.Options(); opts.flavor = "woff2"; opts.layout_features = ["*"]
        sub = subset.Subsetter(opts); sub.populate(text=chars); sub.subset(font)
        buf = io.BytesIO(); font.flavor = "woff2"; font.save(buf)
        return base64.b64encode(buf.getvalue()).decode()
    except Exception:                       # fontTools missing: inline the whole file
        return base64.b64encode(Path(path).read_bytes()).decode()


def embed(svg, fonts_dir):
    """Inline every .woff2 in fonts_dir whose family name appears in the SVG. File name: Family_Name-700.woff2"""
    import html as _h
    chars = "".join(sorted(set(_h.unescape(re.sub(r"<[^>]+>", "", "".join(re.findall(r"<text[^>]*>(.*?)</text>", svg, flags=re.S))))))) + " "
    rules = []
    for f in sorted(Path(fonts_dir).glob("*.woff2")):
        fam, _, w = f.stem.rpartition("-")
        fam = fam.replace("_", " ")
        if fam in svg:
            b64 = _font_b64(f, chars)
            rules.append(f"@font-face{{font-family:'{fam}';font-weight:{w};src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
    return re.sub(r"(<svg[^>]*>)", lambda m: m.group(1) + "<style>" + "".join(rules) + "</style>", svg, count=1) if rules else svg


def amp(s):
    return re.sub(r"&(?!amp;|lt;|gt;|#)", "&amp;", str(s))

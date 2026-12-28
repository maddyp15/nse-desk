"""The weekly plan as three phone pictures (1080 wide): the week, the world and the sectors, and the stock screens.

The page is HTML drawn by Chromium (Playwright). Everything shown comes from the published view; a part without data is left out.
"""
import base64
import datetime as dt
import html
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "assets", "SchibstedGrotesk.ttf")
WIDTH, SCALE = 1080, 1.5
SCREENS = (("weekly_volume", "Volume"), ("high52_zone", "52W high"), ("ath_zone", "All-time"), ("monthly_bo", "Month"),
           ("fno_bull_engulf", "Engulf up"), ("fno_bear_engulf", "Engulf down"))
MARK = {"fno_bull_engulf": "g", "fno_bear_engulf": "r"}

CSS = """
@font-face{font-family:"Schibsted Grotesk";src:url(data:font/ttf;base64,FONTDATA);font-weight:400 900}
:root{--mist:#d3e0dd;--card:#eaf1ee;--sea:#1f4a55;--sea2:#2c5f6b;--glass:#2b5964;--sand:#f3c98f;--shell:#faf3e6;--soft:#dfe9e4;--faint:#a9c4c6;--ink:#17363e;--ink2:#45626a;--up:#1f6f50;--down:#a8442f;--upl:#8fcbb0;--downl:#e39a83;--rule:#b4c8c4;--f:"Schibsted Grotesk",sans-serif}
*{box-sizing:border-box;margin:0;padding:0}ul{list-style:none}
body{width:1080px;background:var(--mist);color:var(--ink);font:500 25px/1.3 var(--f)}
.hero{background:var(--sea);color:var(--shell);padding:30px 44px 24px;border-radius:0 0 44px 44px}
.top{display:flex;justify-content:space-between;font-size:25px;color:var(--sand);font-weight:600}
h1{font-size:56px;line-height:1.05;font-weight:800;letter-spacing:-.02em;margin:12px 0 8px;text-wrap:balance}.lead{font-size:27px;color:var(--soft)}
main{padding:22px 44px 0}h2{font-size:30px;font-weight:800;letter-spacing:-.01em;margin-bottom:10px}section+h2,div+h2,ul+h2,table+h2{margin-top:22px}
footer{padding:16px 44px 24px;font-size:24px;color:var(--ink2)}.up{color:var(--up)}.down{color:var(--down)}
.card{background:var(--card);border-radius:22px;padding:16px 22px}.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}.three{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.row{display:flex;justify-content:space-between;gap:12px;padding:4px 0}.row b{font-weight:700;white-space:nowrap}
"""
WEEK = """
svg{display:block;width:100%;margin-top:8px}.f1{fill:var(--sand)}.f2{fill:var(--sand);opacity:.3}.ln{fill:none;stroke:var(--shell);stroke-width:5;stroke-linejoin:round;stroke-linecap:round}.dot{fill:var(--shell);stroke:var(--sea);stroke-width:4}
.lv{stroke:var(--shell);stroke-width:2;stroke-dasharray:3 8;stroke-linecap:round;opacity:.8}.t{fill:var(--shell);font:600 25px var(--f)}.big{font-size:33px;font-weight:800;fill:var(--sand)}.dim{fill:var(--faint)}.end{text-anchor:end}
.key{display:flex;gap:32px;font-size:24px;margin-top:4px;color:var(--soft)}.key i{display:inline-block;width:28px;height:18px;border-radius:5px;background:var(--sand);margin-right:10px;vertical-align:-1px}.key .o{opacity:.4}
.chance b{display:block;font-size:40px;font-weight:800;line-height:1.1}.chance .dots{display:flex;gap:5px;margin:8px 0 6px}.dots i{width:21px;height:21px;border-radius:50%;border:3px solid var(--sea2)}.dots .on{background:var(--sea2)}.chance p{font-size:24px;line-height:1.25}
.card h2{font-size:27px;margin-bottom:4px}
.wk{display:flex;gap:10px;margin-top:16px}.wk li{flex:1 1 0;border-radius:16px;padding:11px 14px;font-size:24px;line-height:1.2;background:var(--card);color:var(--ink2)}.wk .hot{flex:2 1 0;background:var(--sand);color:var(--ink)}.wk b{display:block;color:var(--ink)}
table{width:100%;border-collapse:collapse;font-size:25px}td,th{padding:6px 0;text-align:right;font-weight:600}th{font-weight:500;color:var(--ink2);font-size:24px}td:first-child,th:first-child{text-align:left}tr+tr td{border-top:2px solid var(--rule)}
.ok{margin-top:14px;font-size:25px}.ok b{font-weight:700}
"""
WORLD = """
.now div{background:var(--glass);border-radius:20px;padding:14px 20px}.now{margin-top:14px}.now h3{font-size:24px;font-weight:600;color:var(--sand)}.now b{display:block;font-size:32px;font-weight:800}.now p{font-size:24px;color:var(--soft);line-height:1.25}
.if li{display:grid;grid-template-columns:190px 1fr 1fr;gap:20px;align-items:center;padding:9px 0;border-top:2px solid var(--rule)}.if li:first-child{border:0}.if h3{font-size:27px;font-weight:800}.if small{display:block;font-size:24px;font-weight:500;color:var(--ink2)}
.meter{height:16px;border-radius:8px;background:var(--card);overflow:hidden;margin-top:5px}.meter i{display:block;height:100%;border-radius:8px;background:var(--ink2)}.good .meter i{background:var(--up)}.bad .meter i{background:var(--down)}.if p{display:flex;justify-content:space-between;font-size:24px}.if p b{font-weight:800}
.quiet{margin-top:12px;font-size:25px}.px{display:grid;grid-template-columns:repeat(5,1fr);gap:10px 12px;margin-top:14px}.px li{font-size:24px;color:var(--ink2);white-space:nowrap}.px b{display:block;font-size:26px;color:var(--ink);font-weight:700}
.sec,.mv{gap:40px}.sec li{display:grid;white-space:nowrap;grid-template-columns:192px 1fr 88px;gap:10px;align-items:center;padding:4px 0}.sec i{height:17px;border-radius:0 5px 5px 0;width:var(--w)}.sec .u{background:var(--up)}.sec .d{background:var(--down)}.sec b{text-align:right;font-weight:700}h3.h{font-size:25px;font-weight:700;color:var(--ink2)}
.split{height:20px;border-radius:10px;display:flex;overflow:hidden;gap:4px;margin:4px 0 6px}.split .a{background:var(--up)}.split .b{background:var(--down)}
"""
STOCKS = """
table{width:100%;border-collapse:collapse;font-size:25px}td{padding:6px 0;text-align:right;font-weight:600}th{padding:2px 0 8px;text-align:center;font-weight:600;font-size:24px;color:var(--ink2);line-height:1.1}td:first-child,th:first-child{text-align:left}tr+tr td{border-top:2px solid var(--rule)}td:first-child{font-weight:800}
td.m{text-align:center;width:104px}.m i{display:inline-block;width:20px;height:20px;border-radius:50%;background:var(--sea2)}.m .g{background:var(--up)}.m .r{background:var(--down)}th.r{text-align:right}
dl{display:grid;grid-template-columns:130px 1fr;gap:6px 16px;font-size:25px}dt{font-weight:700;color:var(--ink2)}dd{font-weight:600;line-height:1.35}
"""

esc = html.escape
DOT = ("<i></i>", '<i class="on"></i>')


def num(v, d=0):
    return f"{v:,.{d}f}"


def signed(v, d=1):
    return f"{'+' if v >= 0 else '−'}{abs(v):.{d}f}%"


def tone(v):
    return "up" if v > 0 else "down" if v < 0 else ""


def tens(odds):
    """A share as "8 in 10"; 97% and 3% are not rounded to always and never."""
    return min(max(round(odds["p"] / 10), 1), 9)


def span(week):
    a, b = (dt.date.fromisoformat(week[k]) for k in ("from", "to"))
    return f"{a.day} {a:%b} to {b.day} {b:%b}"


def shell(css, name, week, h1, lead, hero, body, foot):
    with open(FONT, "rb") as fh:
        font = base64.b64encode(fh.read()).decode()
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><style>{(CSS + css).replace("FONTDATA", font)}</style><section class="hero"><div class="top"><span>Maddy Desk, {name}</span>'
            f'<span>{span(week)}</span></div><h1>{esc(h1)}</h1><p class="lead">{esc(lead)}</p>{hero}</section><main>{body}</main><footer>{esc(foot)}</footer></html>')


# ------------------------------------------------------------------ picture 1: the week

def fan(n):
    """The last closes and the likely range opening out of them, as time does: with the square root."""
    w, h, x0, xn, x1 = 992, 392, 6, 440, 800
    ys, now = [c for _, c in n["line"]], n["close"]
    marks = [n["wide"][1], n["band"][1], now, n["band"][0], n["wide"][0]]
    lo, hi = min(ys + marks + [n["lo"]]), max(ys + marks)
    y = lambda v: round(h - 46 - (v - lo) / (hi - lo) * (h - 66), 1)
    x = lambda i: round(x0 + (xn - x0) * i / (len(ys) - 1), 1)

    def cone(b):
        t = [k / 24 for k in range(25)]
        top = [f"{xn + (x1 - xn) * k:.1f} {y(now + (b[1] - now) * k ** .5)}" for k in t]
        low = [f"{xn + (x1 - xn) * k:.1f} {y(now - (now - b[0]) * k ** .5)}" for k in reversed(t)]
        return "M" + " L".join(top + low) + "Z"
    line = " ".join(f"{'M' if i == 0 else 'L'}{x(i)} {y(v)}" for i, v in enumerate(ys))
    at = [y(v) + 8 for v in marks]                       # the price labels, kept a line apart
    at[1] = max(at[1], at[0] + 32)
    at[2] = max(at[2], at[1] + 32)
    at[3] = max(at[3], at[2] + 32)
    at[4] = max(at[4], at[3] + 32)
    label = "".join(f'<text x="{x1 + 14}" y="{at[i]}" class="t {c}">{num(v)}{s}</text>' for i, (v, c, s) in
                    enumerate(zip(marks, ("dim", "big", "", "big", "dim"), ("", "", " close", "", ""))))
    first = dt.date.fromisoformat(n["line"][0][0])
    level, name = (n["hi"], "high") if n["fifth"] >= 3 else (n["lo"], "low")
    above = min(ys[:7], key=lambda v: abs(v - level))    # the label goes on the side of the line where the price is not
    ly = y(level) + (30 if above > level else -12)
    return (f'<svg viewBox="0 0 {w} {h}"><path d="{cone(n["wide"])}" class="f2"/><path d="{cone(n["band"])}" class="f1"/><path d="M{x0} {y(level)}H{x1}" class="lv"/>'
            f'<path d="{line}" class="ln"/><circle cx="{xn}" cy="{y(now)}" r="9" class="dot"/><text x="{x0}" y="{ly}" class="t">Last week\'s {name} {num(level)}</text>{label}'
            f'<text x="{x0}" y="{h - 6}" class="t dim">From {first.day} {first:%b}</text><text x="{x1}" y="{h - 6}" class="t end">Friday</text></svg>')


def chance(odds, text):
    if not odds:
        return ""
    k = tens(odds)
    return f'<div class="chance"><b>{k} in 10</b><div class="dots">{"".join(DOT[i < k] for i in range(10))}</div><p>{text}</p></div>'


def day_strip(days):
    out = []
    for d in days:
        x = dt.date.fromisoformat(d["date"])
        out.append(f'<li class="{"hot" if d["notes"] else ""}"><b>{x:%a} {x.day}</b>{esc(", ".join(d["notes"]))}</li>')
    return f'<ul class="wk">{"".join(out)}</ul>'


def week_page(view):
    w, br = view["week"], view.get("breadth")
    n, b = w["nifty"], w["bank"]
    hero = fan(n)
    if n["hold"] and n["hold_wide"]:
        hero += f'<div class="key"><span><i></i>closes here {tens(n["hold"])} weeks in 10</span><span><i class="o"></i>{tens(n["hold_wide"])} weeks in 10</span></div>'
    up = "Nifty closed the week higher" + (", the usual rate" if n["up"] == n["usual"] else f'; usually {tens(n["usual"])} in 10' if n["up"] and n["usual"] else "")
    told = chance(n["low"], "broke below " + num(n["lo"])) + chance(n["high"], "broke above " + num(n["hi"])) + chance(n["up"], up)
    body = f'<h2>What past weeks like this did</h2><div class="three">{told}</div>'
    push = "".join(f'<div class="row"><span>{esc(p["name"])}</span><b class="{p["tone"]}">{p["state"]}</b></div>' for p in w["push"])
    if br:
        push += f'<div class="row"><span>Stocks over 200-day average</span><b>{br["a200"]:.0f}%</b></div>'
    push += f'<div class="row"><span>India VIX</span><b>{w["vix"]:.1f}</b></div>'
    bank = f'<div class="row"><span>Closes in, {tens(b["hold"])} in 10</span><b>{num(b["band"][0])} to {num(b["band"][1])}</b></div>' if b["hold"] else ""
    for key, word, level in (("high", "above", b["hi"]), ("low", "below", b["lo"])):
        if b[key]:
            bank += f'<div class="row"><span>Breaks {word} {num(level)}</span><b>{tens(b[key])} in 10</b></div>'
    body += f'<div class="two" style="margin-top:18px"><div class="card"><h2>What is pushing</h2>{push}</div><div class="card"><h2>Bank Nifty {num(b["close"])}</h2>{bank}</div></div>{day_strip(w["calendar"])}'
    rows = "".join(f'<tr><td>{esc(i["name"].title() if i["name"] != "SENSEX" else "Sensex")}</td>' + "".join(f'<td>{num(i["levels"][k])}</td>' for k in ("S2", "S1", "P", "R1", "R2")) + "</tr>" for i in view["indices"])
    body += f'<h2>Levels for the week</h2><table><tr><th></th><th>Support 2</th><th>Support 1</th><th>Pivot</th><th>Resist 1</th><th>Resist 2</th></tr>{rows}</table>'
    if w.get("last"):
        body += '<p class="ok"><b>Last week\'s plan:</b> ' + "; ".join(f'{esc(x["text"])}, {"right" if x["ok"] else "wrong"}' for x in w["last"]) + ".</p>"
    return shell(WEEK, "the week", w, w["headline"], w["lead"], hero, body, f'Counted from {w["weeks"]} weeks since {w["since"]}. A chance, not a promise.')


# ------------------------------------------------------------------ picture 2: the world and the sectors

def world_words(w):
    """The headline of the second picture."""
    s = w.get("sectors") or []
    h = [a for a in w["world"]["ahead"] if a["about"] == "nifty"]
    first = {"Helping": "US bonds help.", "Hurting": "US bonds hurt.", "Neutral": "US bonds are neutral."}[h[0]["state"]] if h else ""
    second = f"{s[0][0]} and {s[1][0] if s[1][0].isupper() or s[1][0][:2].isupper() else s[1][0].lower()} lead." if len(s) > 1 else ""
    return f"{first} {second}".strip() or "The world this week"


def world_page(view):
    w, br = view["week"], view.get("breadth")
    world, s = w["world"], w.get("sectors") or []
    cards = ""
    for a in world["ahead"]:
        told = (f'After weeks like this Nifty rose {tens(a["odds"])} times in\u00a010' if a["about"] == "nifty" else f'After weeks like this metal stocks beat Nifty {tens(a["odds"])} times in 10') if a["odds"] else ""
        cards += f'<div><h3>{esc(a["name"])}, last week</h3><b>{signed(a["chg"])}, {a["state"].lower()}</b><p>{told}</p></div>'
    side = lambda o: f'<div class="{"good" if o["p"] >= 65 else "bad" if o["p"] <= 40 else ""}"><p><span>{esc(o["text"])}</span><b>{tens(o)} in 10</b></p><div class="meter"><i style="width:{o["p"]}%"></i></div></div>'
    body = ""
    if world["ifs"]:
        body = "<h2>If this happens, how often Nifty rose that week</h2><ul class=\"if\">"
        for i in world["ifs"]:
            bad, good = (i["down"], i["up"]) if i["down"]["p"] <= i["up"]["p"] else (i["up"], i["down"])
            body += f'<li><h3>{esc(i["name"])}<small>{num(i["now"], 2 if i["now"] < 1000 else 0)}</small></h3>{side(bad)}{side(good)}</li>'
        body += "</ul>"
    pharma = f' A weak rupee favours pharma: it beat Nifty {tens(world["pharma"])} weeks in 10.' if world.get("pharma") and world["pharma"]["p"] >= 55 else ""
    body += f'<div class="card quiet"><b>Little steady effect on Nifty\'s week:</b> crude, gold, China, US 10-year yield.{pharma}</div>'
    body += '<ul class="px">' + "".join(f'<li>{esc(g["name"])}<b>{num(g["close"], 2 if g["close"] < 1000 else 0)}</b></li>' for g in view["globals"]) + "</ul>"
    if len(s) >= 10:
        most = max(abs(v) for _, v in s) or 1
        bar = lambda r: f'<li><span>{esc(r[0])}</span><i class="{"u" if r[1] >= 0 else "d"}" style="--w:{max(abs(r[1]) / most * 100, 2):.0f}%"></i><b>{signed(r[1])}</b></li>'
        body += f'<h2>Sectors against Nifty 500, four weeks</h2><div class="two sec"><ul>{"".join(map(bar, s[:5]))}</ul><ul>{"".join(map(bar, s[-5:]))}</ul></div>'
    if br:
        last = dt.date.fromisoformat(view["indices"][0]["date"])
        movers = lambda rows: "".join(f'<div class="row"><span>{esc(r["s"])}</span><b class="{tone(r["chg"])}">{signed(r["chg"])}</b></div>' for r in rows[:4])
        body += (f'<h2>{last:%A}\'s breadth: {br["adv"]} up, {br["dec"]} down</h2><div class="split"><span class="a" style="flex:{br["adv"]}"></span><span class="b" style="flex:{br["dec"]}"></span></div>'
                 f'<div class="two mv"><div>{movers(br["gainers"])}</div><div>{movers(br["losers"])}</div></div>')
    return shell(WORLD, "world and sectors", w, world_words(w), "Only what moved Nifty in both halves of a 14-year test.", f'<div class="two now">{cards}</div>' if cards else "", body, "Prices: Yahoo. Sectors: NSE. Not investment advice.")


# ------------------------------------------------------------------ picture 3: the stock screens

def merged(lists):
    """Every screened stock once, with the screens it is on; the most repeated first, then by RSI."""
    out = {}
    for key, _ in SCREENS:
        for r in (lists.get(key) or {}).get("rows", []):
            row = out.setdefault(r["s"], {"s": r["s"], "c": r["c"], "on": [], "x": None, "rsi": None})
            row["on"].append(key)
            row["x"] = r.get("x") if key == "weekly_volume" else row["x"]
            row["rsi"] = r.get("rsi") or row["rsi"]
    return sorted(out.values(), key=lambda r: (-len(r["on"]), -(r["rsi"] or 0), r["s"]))


def stocks_page(view):
    """Repeated stocks as a table of dots; the others as one line of names a list, so every screened stock is on the picture."""
    rows = merged(view["lists"])
    if not rows:
        return None
    used = [(k, n) for k, n in SCREENS if (view["lists"].get(k) or {}).get("rows")]
    many, single = [r for r in rows if len(r["on"]) > 1], [r for r in rows if len(r["on"]) == 1]
    body = ""
    if many:
        body = '<table><tr><th>Stock</th><th class="r">Close</th><th class="r">RSI</th>' + "".join(f"<th>{n}</th>" for _, n in used) + "</tr>"
        for r in many:
            rsi = f'{r["rsi"]:.0f}' if r["rsi"] else ""
            body += f'<tr><td>{esc(r["s"])}</td><td>{num(r["c"], 0 if r["c"] >= 1000 else 1)}</td><td>{rsi}</td>' + "".join(
                '<td class="m">' + (f'<i class="{MARK.get(k, "")}"></i>' if k in r["on"] else "") + "</td>" for k, _ in used) + "</tr>"
        body += "</table>"
    if single:
        body += "<h2>On one list</h2><dl>"
        for k, n in used:
            names = [esc(r["s"]) + (f' {r["x"]:.0f}x' if k == "weekly_volume" and r["x"] else "") for r in single if k in r["on"]]
            if names:
                body += f"<dt>{n}</dt><dd>{', '.join(names)}</dd>"
        body += "</dl>"
    return shell(STOCKS, "stock screens", view["week"], f"{len(rows)} stocks screened, {len(many)} on more than one list.", "The most repeated come first. A dot marks each list a stock is on.", "", body,
                 "A screen is a place to look, not a buy.")


def pages(view):
    return [p for p in (week_page(view), world_page(view), stocks_page(view)) if p]


def render(view, folder, slot="weekly"):
    """Draw the pictures and the PDF. Returns the picture paths."""
    from playwright.sync_api import sync_playwright
    os.makedirs(folder, exist_ok=True)
    paths, docs = [], pages(view)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for i, doc in enumerate(docs, 1):
            page = browser.new_page(viewport={"width": WIDTH, "height": 800}, device_scale_factor=SCALE)
            page.set_content(doc)
            page.evaluate("document.fonts.ready")
            path = os.path.join(folder, f"{slot}_{i}.png")
            page.screenshot(path=path, full_page=True)
            paths.append(path)
        sheets = "".join(f'<img src="data:image/png;base64,{base64.b64encode(open(p, "rb").read()).decode()}">' for p in paths)
        page = browser.new_page()
        page.set_content(f"<style>@page{{size:270mm 460mm;margin:0}}body{{margin:0}}img{{display:block;width:270mm;max-height:460mm;object-fit:contain;object-position:top;page-break-after:always}}</style>{sheets}")
        page.pdf(path=os.path.join(folder, f"{slot}.pdf"), prefer_css_page_size=True, print_background=True)
        browser.close()
    k = len(paths) + 1
    while os.path.exists(os.path.join(folder, f"{slot}_{k}.png")):        # a week with fewer pictures leaves no old ones behind
        os.remove(os.path.join(folder, f"{slot}_{k}.png"))
        k += 1
    return paths


def caption(view, url):
    """The words under the first picture (Telegram allows 1,024 characters)."""
    w, b = view["week"], lambda s: f"<b>{esc(s)}</b>"
    n, k = w["nifty"], w["bank"]
    out = [b(f"Weekly plan, {span(w)}"), b(w["headline"]), esc(w["lead"]), ""]
    if n["hold"]:
        out.append(f'Nifty {num(n["close"])}: likely {num(n["band"][0])} to {num(n["band"][1])} ({tens(n["hold"])} in 10)')
    if k["hold"]:
        out.append(f'Bank Nifty {num(k["close"])}: likely {num(k["band"][0])} to {num(k["band"][1])} ({tens(k["hold"])} in 10)')
    s = w.get("sectors") or []
    if len(s) >= 6:
        out.append(f'Strong: {esc(", ".join(x[0] for x in s[:3]))}. Weak: {esc(", ".join(x[0] for x in s[:-4:-1]))}')
    if w.get("gaps"):
        out.append("Not read: " + esc(", ".join(w["gaps"])))
    if url:
        out.append(f'<a href="{url}?only=weekly">All the data</a>')
    return "\n".join(out)

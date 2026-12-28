"""The weekly plan's numbers: how often Nifty did what, counted afresh every Saturday from about 15 years of weeks.

Only statements that held in both halves of a test (2012-19 and 2020-26) are here: the range India VIX implies, whether last week's high and low
break, US high-yield bonds and the put-call ratio for the week ahead, and what the S&P 500, the rupee and the Hang Seng do in the same week.
The desk's old "history odds" are not: replayed week by week they told nothing. Every number is counted from the data, none is written in by hand.
"""
import csv
import datetime as dt
import io
import json
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCR_FILE = os.path.join(ROOT, "data", "pcr.json")
CALENDAR = os.path.join(ROOT, "config", "calendar.json")
NSE = "https://nsearchives.nseindia.com/content/"
TICKERS = {"nifty": "^NSEI", "bank": "^NSEBANK", "vix": "^INDIAVIX", "hyg": "HYG", "copper": "HG=F", "spx": "^GSPC", "inr": "INR=X",
           "hsi": "^HSI", "metal": "^CNXMETAL", "pharma": "^CNXPHARMA"}
NEEDED = ("nifty", "bank", "vix")
NARROW, WIDE, BANK_WIDTH = 1.0, 1.5, 1.5          # ranges in units of the week India VIX implies; Bank Nifty moves more than Nifty's VIX says
EDGES = (0, 0.2, 0.4, 0.6, 0.8, 1.0001)            # where the week closed in its own range
STRONG = 0.4                                       # a week's change this many deviations from its three-year normal counts
MEMORY = 156                                       # weeks in "normal"
MIN_WEEKS = 30                                     # fewer than this and a count is not shown
IFS = (("S&P 500", "spx", 2, "falls 2% or more", "rises 2% or more"), ("Rupee", "inr", 1, "strengthens 1% or more", "weakens 1% or more"),
       ("Hang Seng", "hsi", 3, "falls 3% or more", "rises 3% or more"))
SECTORS = {
    "Nifty Pharma": "Pharma", "Nifty Healthcare Index": "Healthcare", "Nifty Private Bank": "Private banks", "Nifty Capital Markets": "Capital markets",
    "Nifty PSU Bank": "PSU banks", "Nifty Realty": "Realty", "Nifty Auto": "Auto", "Nifty Consumer Durables": "Durables", "Nifty FMCG": "FMCG",
    "Nifty Core Housing": "Core housing", "Nifty IT": "IT", "Nifty Metal": "Metal", "Nifty Energy": "Energy", "Nifty Oil & Gas": "Oil and gas",
    "Nifty Power": "Power", "Nifty Infrastructure": "Infra", "Nifty India Defence": "Defence", "Nifty India Railways PSU": "Railways PSU",
    "Nifty Capital Goods": "Capital goods", "Nifty Chemicals": "Chemicals", "Nifty Cement": "Cement", "Nifty Telecommunications": "Telecom",
    "Nifty Media": "Media", "Nifty NBFC": "NBFC", "Nifty India Tourism": "Tourism",
}


def last_week(today):
    """(first day, last day) of the last finished market week, as calendar Monday and Sunday."""
    monday = today - dt.timedelta(days=today.weekday())
    if today.weekday() < 5:
        monday -= dt.timedelta(days=7)
    return monday, monday + dt.timedelta(days=6)


def share(flags):
    """{p, n}: how often the flags are true, or None on too few weeks."""
    flags = pd.Series(flags).dropna()
    return {"p": round(float(flags.mean()) * 100), "n": int(len(flags))} if len(flags) >= MIN_WEEKS else None


def bars(d):
    k = d.index.to_period("W-SUN")
    g = d.groupby(k)
    return pd.DataFrame({"h": g.High.max(), "l": g.Low.min(), "c": g.Close.last(), "day": g.Close.apply(lambda x: x.index[-1])})


def level_on(d, days):
    """A series' close on each of Nifty's week-end days (the last one known by then)."""
    s = d.Close[~d.index.duplicated(keep="last")]
    return s.reindex(s.index.union(days)).ffill().reindex(days).to_numpy()


def table(hist):
    """One row a week: Nifty and Bank Nifty bars, next week's bars, and every reading's weekly change."""
    w = bars(hist["nifty"])
    days = pd.DatetimeIndex(w.day)
    w["ret"] = w.c.pct_change() * 100
    w["pos"] = (w.c - w.l) / (w.h - w.l)
    b = bars(hist["bank"]).reindex(w.index)
    for name, x in (("", w), ("b", b)):
        for f in "hlc":
            w[f"{name}{f}"] = x[f]
            w[f"{name}n{f}"] = x[f].shift(-1)
    w["bpos"] = (w.bc - w.bl) / (w.bh - w.bl)
    w["up"] = np.where(w.nc.isna(), np.nan, w.nc > w.c)
    w["vix"] = level_on(hist["vix"], days)
    w["move"] = w.vix * np.sqrt(5 / 252) / 100
    for k in ("hyg", "copper", "spx", "inr", "hsi", "metal", "pharma"):
        if k in hist:
            x = pd.Series(level_on(hist[k], days), index=w.index)
            w[k + "_now"], w[k] = x, (x / x.shift() - 1) * 100
        else:
            w[k + "_now"] = w[k] = np.nan
    for k in ("hyg", "copper"):
        past = w[k].rolling(MEMORY, min_periods=60)
        z = (w[k] - past.mean()) / past.std()
        w[k + "_s"] = np.where(z.isna(), np.nan, np.where(z > STRONG, 1, np.where(z < -STRONG, -1, 0)))
    return w.iloc[45:]                              # the first year only fills the averages


def add_pcr(w, pcr):
    """The put-call ratio of index options and its state against its own last three years."""
    s = pd.Series({pd.Timestamp(k): v for k, v in pcr.items()}).sort_index()
    x = pd.Series([s.get(d, np.nan) for d in w.day], index=w.index, dtype=float)
    lo = x.shift().rolling(MEMORY, min_periods=52).quantile(1 / 3)
    hi = x.shift().rolling(MEMORY, min_periods=52).quantile(2 / 3)
    w["pcr"] = x
    w["pcr_s"] = np.where(x.isna() | lo.isna(), np.nan, np.where(x >= hi, 1, np.where(x <= lo, -1, 0)))


def held(w, name, width):
    """How often the next week closed inside `width` times the VIX range."""
    known = w[w[name + "nc"].notna()]
    return share((known[name + "nc"] / known[name + "c"] - 1).abs() <= width * known.move)


def breaks(w, name):
    """How often the next week broke this one's low and high, counting weeks that closed in the same fifth of their range."""
    at = w[name + "pos"].iloc[-1]
    k = min(max(int(np.searchsorted(EDGES, at, side="right")) - 1, 0), 4)
    x = w[w[name + "nc"].notna() & (w[name + "pos"] >= EDGES[k]) & (w[name + "pos"] < EDGES[k + 1])]
    return k, share(x[name + "nl"] < x[name + "l"]), share(x[name + "nh"] > x[name + "h"])


def band(price, move, width):
    return [round(price * (1 - width * move)), round(price * (1 + width * move))]


def view_of(w, name, width):
    now = w.iloc[-1]
    k, low, high = breaks(w, name)
    return {"close": round(float(now[name + "c"]), 2), "lo": round(float(now[name + "l"]), 2), "hi": round(float(now[name + "h"]), 2), "fifth": k,
            "band": band(now[name + "c"], now.move, width), "hold": held(w, name, width), "low": low, "high": high}


def lean_of(row):
    known = [x for x in (row.hyg_s, row.pcr_s) if x == x]
    return int(np.sign(sum(known))) if known else 0


def words(lean, fifth, states):
    """The headline and the line under it: only what the counts support."""
    first = {1: "A slight lean up.", 0: "No clear direction.", -1: "A slight lean down."}[lean]
    second = {0: "Last week's low is likely to break.", 1: "Last week's low is at risk.", 2: "Both sides are open.", 3: "Last week's high is in reach.", 4: "Last week's high is likely to break."}[fifth]
    place = ("at the bottom", "in the lower part", "in the middle", "in the upper part", "at the top")[fifth]
    said = {1: "help", 0: "are neutral", -1: "hurt"}
    parts = [f"{name} {said[int(s)]}" for name, s in states if s == s]
    joined = f" {parts[0]}{', and ' if len(parts) == 2 and states[0][1] == states[1][1] else ', but ' if len(parts) == 2 else ''}{parts[1] if len(parts) == 2 else ''}." if parts else ""
    return f"{first} {second}", f"Closed {place} of its range.{joined}"


STATE = {1: ("Helping", "up"), 0: ("Neutral", ""), -1: ("Hurting", "down")}


def world(w):
    now, out = w.iloc[-1], {"ahead": [], "ifs": []}
    if now.hyg_s == now.hyg_s:
        s = int(now.hyg_s)
        out["ahead"].append({"name": "US high-yield bonds", "chg": round(float(now.hyg), 1), "state": STATE[s][0], "odds": share(w.up[w.hyg_s == s]), "about": "nifty"})
    if now.copper_s == now.copper_s and w.metal.notna().any():
        s = int(now.copper_s)
        beat = (w.metal - w.ret).shift(-1)
        out["ahead"].append({"name": "Copper", "chg": round(float(now.copper), 1), "state": STATE[s][0], "odds": share((beat > 0)[(w.copper_s == s) & beat.notna()]), "about": "metal"})
    for name, k, step, down, up in IFS:
        x = w[w[k].notna() & w.ret.notna()]
        a, b = share(x.ret[x[k] <= -step] > 0), share(x.ret[x[k] >= step] > 0)
        if a and b:
            out["ifs"].append({"name": name, "now": round(float(now[k + "_now"]), 2), "chg": round(float(now[k]), 1), "down": {"text": down, **a}, "up": {"text": up, **b}})
    weak = w[(w.inr >= 0.75) & w.pharma.notna()]
    out["pharma"] = share(weak.pharma > weak.ret)
    return out


def calendar(first, cfg):
    """The coming week's five days with what happens on them. Expiries move to the trading day before when theirs is a holiday."""
    shut, days = cfg.get("holidays", {}), []

    def trading(d):
        return d.weekday() < 5 and str(d) not in shut

    def expiry(d):
        while not trading(d):
            d -= dt.timedelta(days=1)
        return d
    notes = {}
    for weekday, name in ((1, "Nifty"), (3, "Sensex")):
        d = first + dt.timedelta(days=weekday)
        month_end = (d + dt.timedelta(days=7)).month != d.month
        notes.setdefault(expiry(d), []).append(f"{name} {'monthly ' if month_end else ''}expiry")
    for e in cfg.get("events", []):
        notes.setdefault(dt.date.fromisoformat(e["date"]), []).append(e["label"])
    for n in range(5):
        d = first + dt.timedelta(days=n)
        days.append({"date": str(d), "notes": [f"NSE shut: {shut[str(d)]}"] if str(d) in shut else notes.get(d, []), "shut": str(d) in shut})
    return days


def score(before, w):
    """Whether last week's plan came true: {range, low, high}, or None when there is no plan for that week."""
    now = w.iloc[-1]
    if not before or before.get("to") != str(now.name.end_time.date() - dt.timedelta(days=2)):
        return None
    n = before["nifty"]
    out = [{"text": f"closed inside {n['band'][0]:,} to {n['band'][1]:,}", "ok": bool(n["band"][0] <= now.c <= n["band"][1])}]
    for side, word, hit in (("low", "low", now.l < n["lo"]), ("high", "high", now.h > n["hi"])):
        odds = n.get(side)
        if odds and (odds["p"] >= 65 or odds["p"] <= 35):
            likely = odds["p"] >= 65
            out.append({"text": f"the {word} {'broke' if likely else 'held'}", "ok": bool(hit == likely)})
    return out


# ------------------------------------------------------------------ reading

def nse(path):
    import requests
    r = requests.get(NSE + path, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return r.text


def parse_pcr(text):
    """Puts over calls in open interest, all index options (the TOTAL row of NSE's participant file)."""
    for row in csv.reader(io.StringIO(text or "")):
        if row and row[0].strip().upper() == "TOTAL":
            call, put = float(row[5].replace(",", "")), float(row[6].replace(",", ""))
            return round(put / call, 3) if call else None
    return None


def read_pcr(day):
    """data/pcr.json with this week's reading added. A day NSE has no file for is left out."""
    with open(PCR_FILE, encoding="utf-8") as fh:
        pcr = json.load(fh)
    if str(day) not in pcr:
        value = parse_pcr(nse(f"nsccl/fao_participant_oi_{day:%d%m%Y}.csv"))
        if value:
            pcr[str(day)] = value
            with open(PCR_FILE, "w", encoding="utf-8") as fh:
                json.dump(dict(sorted(pcr.items())), fh, separators=(",", ":"))
    return pcr


def parse_closes(text):
    out = {}
    for r in csv.DictReader(io.StringIO(text or "")):
        try:
            out[r["Index Name"].strip()] = float(r["Closing Index Value"])
        except (KeyError, ValueError):
            pass
    return out


def sector_strength(days):
    """[[name, percent]] of every sector against Nifty 500 over four weeks, strongest first. `days`: Nifty's trading days."""
    now, then = (parse_closes(nse(f"indices/ind_close_all_{d:%d%m%Y}.csv")) for d in (days[-1], days[-21]))
    base = now["Nifty 500"] / then["Nifty 500"]
    rows = [[short, round((now[n] / then[n] / base - 1) * 100, 1)] for n, short in SECTORS.items() if now.get(n) and then.get(n)]
    return sorted(rows, key=lambda r: -r[1])


# ------------------------------------------------------------------ the plan

def plan(hist, pcr, today, cfg, before=None):
    """The week's plan from daily histories {name: OHLC frame}. Pure: nothing is fetched here."""
    missing = [k for k in NEEDED if k not in hist]
    if missing:
        raise ValueError("no history for " + ", ".join(missing))
    start, end = last_week(today)
    hist = {k: d[d.index < pd.Timestamp(end) + pd.Timedelta(days=1)] for k, d in hist.items()}
    w = table(hist)
    add_pcr(w, pcr)
    now, lean = w.iloc[-1], lean_of(w.iloc[-1])
    if now.name.start_time.date() != start:
        raise ValueError(f"no prices for the week of {start}")
    nifty = view_of(w, "", NARROW)
    nifty["wide"], nifty["hold_wide"] = band(now.c, now.move, WIDE), held(w, "", WIDE)
    leans = w.apply(lean_of, axis=1)
    nifty["up"] = share(w.up[(leans == lean) & w.pcr_s.notna()]) if lean else share(w.up)
    nifty["usual"] = share(w.up)
    recent = hist["nifty"].Close.iloc[-14:]
    nifty["line"] = [[str(d.date()), round(float(c), 1)] for d, c in recent.items()]
    headline, lead = words(lean, nifty["fifth"], (("US bonds", now.hyg_s), ("Nifty options", now.pcr_s)))
    push = []
    if now.hyg_s == now.hyg_s:
        push.append({"name": "US high-yield bonds", "state": STATE[int(now.hyg_s)][0], "tone": STATE[int(now.hyg_s)][1]})
    if now.pcr_s == now.pcr_s:
        push.append({"name": f"Nifty options (PCR {now.pcr:.2f})", "state": STATE[int(now.pcr_s)][0], "tone": STATE[int(now.pcr_s)][1]})
    first = end + dt.timedelta(days=1)
    return {"from": str(first), "to": str(first + dt.timedelta(days=4)), "headline": headline, "lead": lead, "lean": lean, "vix": round(float(now.vix), 2),
            "nifty": nifty, "bank": view_of(w, "b", BANK_WIDTH), "push": push, "world": world(w), "calendar": calendar(first, cfg),
            "last": score(before, w), "weeks": int(w.up.notna().sum()), "since": int(w.day.iloc[0].year)}


def build(today, before=None):
    """`plan` with everything read: 15 years of prices, NSE's put-call ratio and the sector files."""
    from base_rates import fetch
    hist = {k: d for k, d in ((k, fetch(t)) for k, t in TICKERS.items()) if d is not None}
    for d in hist.values():
        if d.index.tz is not None:
            d.index = d.index.tz_localize(None)
    with open(CALENDAR, encoding="utf-8") as fh:
        cfg = json.load(fh)
    _, end = last_week(today)
    days = [d.date() for d in hist.get("nifty", pd.DataFrame()).index if d.date() <= end]
    gaps = []
    try:
        pcr = read_pcr(days[-1])
    except Exception as exc:  # noqa: BLE001 - the plan stands without it and says so
        with open(PCR_FILE, encoding="utf-8") as fh:
            pcr = json.load(fh)
        gaps.append(f"put-call ratio ({type(exc).__name__})")
    out = plan(hist, pcr, today, cfg, before)
    if not any("PCR" in p["name"] for p in out["push"]) and not gaps:
        gaps.append("put-call ratio")
    gaps += [name for name, k in (("US high-yield bonds", "hyg"), ("copper", "copper"), ("S&P 500", "spx"), ("rupee", "inr"), ("Hang Seng", "hsi")) if k not in hist]
    try:
        out["sectors"] = sector_strength(days)
    except Exception as exc:  # noqa: BLE001
        out["sectors"] = []
        gaps.append(f"sector strength ({type(exc).__name__})")
    out["gaps"] = gaps
    return out

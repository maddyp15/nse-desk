"""python -m pytest tests   (no network: every history is made up)"""
import datetime as dt
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import weekly as W  # noqa: E402
import weekly_page as P  # noqa: E402

SAT = dt.date(2026, 12, 26)
CFG = {"holidays": {"2027-01-26": "Republic Day"}, "events": [{"date": "2027-01-01", "label": "US markets shut"}]}


def walk(seed, start=100.0, vol=0.01, n=2600, end="2026-12-25"):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(end=end, periods=n)
    c = start * np.exp(np.cumsum(rng.normal(0.0002, vol, n)))
    return pd.DataFrame({"Open": c, "High": c * 1.004, "Low": c * 0.996, "Close": c}, index=days)


@pytest.fixture(scope="module")
def hist():
    h = {k: walk(i, vol=0.004 if k == "hyg" else 0.01) for i, k in enumerate(W.TICKERS)}
    h["vix"] = pd.DataFrame({k: 16.0 for k in ("Open", "High", "Low", "Close")}, index=h["nifty"].index)
    return h


@pytest.fixture(scope="module")
def pcr(hist):
    return {str(d.date()): 0.8 + 0.4 * ((i * 7) % 10) / 10 for i, d in enumerate(hist["nifty"].index)}


@pytest.fixture(scope="module")
def plan(hist, pcr):
    return W.plan(hist, pcr, SAT, CFG)


def test_the_week_is_the_last_finished_one():
    assert W.last_week(SAT) == (dt.date(2026, 12, 21), dt.date(2026, 12, 27))
    assert W.last_week(dt.date(2026, 12, 28)) == (dt.date(2026, 12, 21), dt.date(2026, 12, 27))
    assert W.last_week(dt.date(2026, 12, 25)) == (dt.date(2026, 12, 14), dt.date(2026, 12, 20)), "Friday's week is not over"


def test_a_plan_has_ranges_in_order_and_counts_with_their_size(plan):
    n = plan["nifty"]
    assert n["wide"][0] < n["band"][0] < n["close"] < n["band"][1] < n["wide"][1]
    assert n["hold_wide"]["p"] > n["hold"]["p"] and n["hold"]["n"] > 300
    assert (plan["from"], plan["to"]) == ("2026-12-28", "2027-01-01")
    assert plan["nifty"]["line"][-1][0] == "2026-12-25"


def test_nothing_after_the_week_can_change_the_plan(hist, pcr, plan):
    later = {k: pd.concat([d, d.iloc[-3:].set_index(pd.bdate_range("2026-12-28", periods=3)) * 5]) for k, d in hist.items()}
    assert W.plan(later, pcr, dt.date(2026, 12, 30), CFG) == plan


def test_counts_are_right_on_a_known_pattern():
    """Every week closes on its low and the next one goes lower: the low always breaks, the high never does."""
    days = pd.bdate_range(end="2026-12-25", periods=1000)
    c = np.linspace(200, 100, 1000)
    d = pd.DataFrame({"Open": c, "High": c + 0.01, "Low": c - 0.01, "Close": c}, index=days)
    vix = pd.DataFrame({k: 16.0 for k in d}, index=days)
    out = W.plan({"nifty": d, "bank": d, "vix": vix}, {}, SAT, CFG)
    assert out["nifty"]["fifth"] == 0 and out["nifty"]["low"]["p"] == 100 and out["nifty"]["high"]["p"] == 0 and out["nifty"]["up"]["p"] == 0
    assert out["nifty"]["hold"]["p"] == 100 and out["push"] == [] and out["world"] == {"ahead": [], "ifs": [], "pharma": None}


def test_missing_prices_stop_the_plan(hist, pcr):
    with pytest.raises(ValueError, match="vix"):
        W.plan({k: v for k, v in hist.items() if k != "vix"}, pcr, SAT, CFG)
    with pytest.raises(ValueError, match="no prices for the week"):
        W.plan(hist, pcr, dt.date(2027, 1, 9), CFG)


@pytest.mark.parametrize("lean, fifth, states, says", [
    (0, 0, (("US bonds", 1), ("Nifty options", -1)), "but Nifty options hurt"), (1, 4, (("US bonds", 1), ("Nifty options", 1)), "and Nifty options help"), (-1, 2, (("US bonds", -1), ("Nifty options", np.nan)), "US bonds hurt.")])
def test_the_words_follow_the_counts(lean, fifth, states, says):
    head, lead = W.words(lean, fifth, states)
    assert says in lead and head.startswith(("No clear", "A slight lean"))


def test_expiries_move_before_a_holiday():
    days = {d["date"]: d for d in W.calendar(dt.date(2027, 1, 25), CFG)}
    assert days["2027-01-26"]["shut"] and "Nifty monthly expiry" in days["2027-01-25"]["notes"] and days["2027-01-28"]["notes"] == ["Sensex monthly expiry"]
    assert W.calendar(dt.date(2026, 12, 28), CFG)[4]["notes"] == ["US markets shut"]


def test_last_weeks_plan_is_scored(hist, pcr, plan):
    before = W.plan(hist, pcr, dt.date(2026, 12, 19), CFG)
    marks = W.plan(hist, pcr, SAT, CFG, before)["last"]
    close = plan["nifty"]["close"]
    assert marks[0]["ok"] == (before["nifty"]["band"][0] <= close <= before["nifty"]["band"][1])
    assert W.plan(hist, pcr, SAT, CFG, plan)["last"] is None, "a plan for another week is not scored"


def test_nse_files():
    text = 'title\nClient Type,a\nClient,1,1,1,1,50,40,1\nTOTAL,1,1,1,1,"1,000",750,1\n'
    assert W.parse_pcr(text) == 0.75 and W.parse_pcr("") is None and W.parse_pcr(None) is None
    assert W.parse_closes("Index Name,Closing Index Value\nNifty IT,10.5\nNifty X,-\n") == {"Nifty IT": 10.5}


def view(plan, **more):
    rows = [{"s": "A&B", "c": 1200.0, "rsi": 70.0}, {"s": "XYZ", "c": 90.5, "rsi": 60.0}]
    return {"week": {**plan, "sectors": [["Pharma", 5.0], ["IT", 4.0], ["Auto", 3.0], ["Metal", 2.0], ["Media", 1.0], ["FMCG", -1.0], ["Power", -2.0], ["Infra", -3.0], ["Realty", -4.0], ["Cement", -5.0]], "gaps": []},
            "indices": [{"name": "NIFTY 50", "date": "2026-12-24", "levels": {"S2": 1, "S1": 2, "P": 3, "R1": 4, "R2": 5}}], "globals": [{"name": "Brent", "close": 90.8}],
            "breadth": {"adv": 1, "dec": 2, "a200": 43, "gainers": [{"s": "A&B", "chg": 1.0}], "losers": [{"s": "XYZ", "chg": -1.0}]},
            "lists": {"high52_zone": {"rows": rows}, "weekly_volume": {"rows": [{"s": "A&B", "c": 1200.0, "x": 3.0}, {"s": "VOL", "c": 5.0, "x": 9.0}]}}, **more}


def test_pictures_show_every_stock_and_escape_names(plan):
    week, world, stocks = P.pages(view(plan))
    assert "Thursday's breadth" in world and "Pharma and IT lead." in world
    assert "A&amp;B" in stocks and "A&B" not in stocks and "VOL 9x" in stocks and "XYZ" in stocks and "3 stocks screened, 1 on more than one list." in stocks
    assert "Levels for the week" in week and not any("nan" in p.split("</style>")[1].lower() for p in (week, world, stocks))


def test_pictures_stand_without_the_optional_parts(plan):
    v = view(plan, breadth=None, lists={}, globals=[])
    v["week"] = {**v["week"], "sectors": [], "push": [], "world": {"ahead": [], "ifs": [], "pharma": None}}
    assert len(P.pages(v)) == 2


def test_the_caption_fits_telegram(plan):
    text = P.caption(view(plan), "https://example.org/")
    assert len(text) <= 1024 and "Weekly plan, 28 Dec to 1 Jan" in text


def test_a_share_is_never_told_as_always_or_never():
    assert [P.tens({"p": p}) for p in (0, 3, 57, 78, 100)] == [1, 1, 6, 8, 9]

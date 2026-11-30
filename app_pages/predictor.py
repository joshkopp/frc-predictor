"""Match Predictor page: a leakage-safe ML demo. Loaded by streamlit_app.py (the router)."""
import json
import pathlib
import random
from collections import deque

import pandas as pd
import streamlit as st
import xgboost as xgb

import ui
from src.features import _row, TeamState

ROOT = pathlib.Path(__file__).parent.parent
D = ROOT / "deploy"



@st.cache_resource
def load():
    meta = json.loads((D / "app_meta.json").read_text())
    stats = json.loads((D / "stats.json").read_text())
    raw = json.loads((D / "team_ratings.json").read_text())
    states = {}
    for num, r in raw.items():
        s = TeamState()
        s.n, s.rating, s.wins = r["n"], r["rating"], r["wins"]
        s.recent = deque(r["recent"], maxlen=meta["recent_n"])
        s.n_bd, s.comp = r["n_bd"], dict(r["comp"])
        s.end_sum, s.atower_sum = r["end_sum"], r["atower_sum"]
        states[f"frc{num}"] = s
    win, diff = xgb.Booster(), xgb.Booster()
    win.load_model(str(D / "win.json"))
    diff.load_model(str(D / "score_diff.json"))
    return meta, stats, states, win, diff


meta, stats, states, win_model, diff_model = load()
ctx = meta["ctx"]
M = stats["models"]


def predict(red, blue, playoff, pool):
    row = _row([f"frc{t}" for t in red], [f"frc{t}" for t in blue], pool, ctx)
    row["comp_level"] = 3 if playoff else 0
    row["is_playoff"] = int(playoff)
    X = pd.DataFrame([row])[meta["feature_cols"]]
    dm = xgb.DMatrix(X)
    wr, dr = (0, meta["win_best_iteration"] + 1), (0, meta["diff_best_iteration"] + 1)   # trees chosen by early stopping
    p_red = float(win_model.predict(dm, iteration_range=wr)[0])
    gap = float(diff_model.predict(dm, iteration_range=dr)[0])
    contrib = win_model.predict(dm, pred_contribs=True, iteration_range=wr)[0][:-1]
    drivers = sorted(zip(meta["feature_cols"], contrib), key=lambda x: -abs(x[1]))[:5]
    return p_red, gap, drivers


# ===================================================================== top of page
st.html(ui.hero(stats, meta))

# ===================================================================== predictor
st.html(ui.section("Try it", "Predict a match",
                   "Type six team numbers. The model only uses what was known about each team <b>before</b> the match, and it updates as you edit."))
KEYS = [f"r{i}" for i in range(3)] + [f"b{i}" for i in range(3)]
# rated teams with a real track record: the pool for random matchups
POOL = [int(k[3:]) for k, s in sorted(states.items(), key=lambda kv: -kv[1].rating) if s.n >= 15][:160]


def _parse(v):
    try:
        ts = [int(x) for x in str(v).split(",")]
        return ts if len(ts) == 3 and all(0 < x < 100000 for x in ts) else None
    except ValueError:
        return None


# first visit: fill the stations from a shared link (?red=..&blue=..) or the default matchup
shared = False
first = "r0" not in st.session_state
if first:
    qr, qb = _parse(st.query_params.get("red", "")), _parse(st.query_params.get("blue", ""))
    shared = bool(qr and qb)
    if (st.query_params.get("red") or st.query_params.get("blue")) and not shared:
        st.session_state["_badlink"] = True
    for k, v in zip(KEYS, (qr + qb) if shared else (254, 1678, 971, 118, 148, 111)):
        st.session_state[k] = v
    if st.query_params.get("playoff") == "1":
        st.session_state["playoff"] = True


def _random():
    for k, v in zip(KEYS, random.sample(POOL, 6)):
        st.session_state[k] = v
    st.session_state["_auto"] = True


def _load(red_, blue_, po):
    for k, v in zip(KEYS, list(red_) + list(blue_)):
        st.session_state[k] = v
    st.session_state["playoff"] = po


def _swap():
    for i in range(3):
        st.session_state[f"r{i}"], st.session_state[f"b{i}"] = st.session_state[f"b{i}"], st.session_state[f"r{i}"]
    st.session_state["_auto"] = "res" in st.session_state and "p" in st.session_state["res"]


if st.session_state.pop("_badlink", False):
    st.warning("That shared link didn't have three valid team numbers for each alliance, so the default matchup is shown instead.")

with st.container(key="teams"):
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        st.html(ui.alliance_head("Red"))
        red = [st.number_input(f"Station {i + 1}", 1, 99999, key=f"r{i}") for i in range(3)]
    with c2:
        st.html(ui.alliance_head("Blue"))
        blue = [st.number_input(f"Station {i + 1}", 1, 99999, key=f"b{i}") for i in range(3)]
with st.container(horizontal=True, vertical_alignment="center", key="go"):
    go = st.button("Predict the match", type="primary", icon=":material/bolt:")
    with st.container(key="rand", width="content"):
        st.button("Random matchup", icon=":material/casino:", on_click=_random, help="Six random teams from the top-rated pool")
    with st.container(key="swap", width="content"):
        st.button("Swap sides", icon=":material/swap_horiz:", on_click=_swap)
    playoff = st.toggle("Playoff match", key="playoff")

# live mode: once a forecast is on screen, editing a team or the playoff toggle re-runs it automatically.
# The very first visit also forecasts the default matchup so the page never opens empty.
cur = (tuple(int(x) for x in red), tuple(int(x) for x in blue), bool(playoff))
prev = st.session_state.get("res")
live = bool(prev) and prev.get("key") != cur
go = go or shared or first or live or st.session_state.pop("_auto", False)
if go:
    all6 = [int(x) for x in red + blue]
    if len(set(all6)) != 6:
        dup = sorted({t for t in all6 if all6.count(t) > 1})
        st.session_state["res"] = {"key": cur, "error": f"Each of the six teams must be different (team {', '.join(map(str, dup))} is in twice)."}
    else:
        unknown = [t for t in all6 if f"frc{t}" not in states]
        pool = dict(states)
        for t in unknown:
            pool[f"frc{t}"] = TeamState()
        p_red, gap, drivers = predict([int(x) for x in red], [int(x) for x in blue], playoff, pool)
        rows = []
        for side, ts in (("Red", red), ("Blue", blue)):
            for t in ts:
                s = pool[f"frc{int(t)}"]
                rows.append({"side": side, "team": int(t), "n": s.n, "rating": round(s.rating), "auto": round(s.comp["auto"]),
                             "tele": round(s.comp["tele"]), "tower": s.end_sum / max(s.n_bd, 1)})
        top = max(1, max(r["rating"] for r in rows))
        for r in rows:
            r["bar"] = max(0, r["rating"]) / top * 100
        conf = max(p_red, 1 - p_red)
        note = ""
        for b in stats["confidence"]:
            if b["lo"] <= conf < b["hi"] + 1e-9:
                note = (f'In testing, when the model was <b>{b["lo"] * 100:.0f}-{b["hi"] * 100:.0f}% sure</b>, it picked the right winner '
                        f'<b>{b["acc"] * 100:.1f}%</b> of the time ({b["n"]:,} matches).')
        st.session_state["res"] = {"key": cur, "p": p_red, "gap": gap, "rows": rows, "drivers": drivers, "note": note, "unknown": unknown}
        # session history of forecasts, newest first, one entry per matchup
        hist = [h for h in st.session_state.get("hist", []) if h["key"] != cur]
        st.session_state["hist"] = [{"key": cur, "p": p_red}] + hist[:5]
        # make the matchup shareable: the URL now reopens this exact prediction (not for the untouched default)
        if not (first and not shared):
            st.query_params.from_dict({"red": ",".join(str(int(x)) for x in red), "blue": ",".join(str(int(x)) for x in blue),
                                       **({"playoff": "1"} if playoff else {})})

res = st.session_state.get("res")
if res:
    if "error" in res:
        st.error(res["error"])
    else:
        st.html(ui.result(res["p"], res["gap"], meta["score_diff_resid_std"], res["rows"], res["drivers"], res["note"], res["unknown"]))
        try:
            base = st.context.url.split("?")[0]
        except Exception:
            base = "https://frc-predictor-c8bkzggpngxjfjmcdfntmr.streamlit.app/"
        qs = "&".join(f"{k}={v}" for k, v in st.query_params.to_dict().items())
        if qs:
            with st.container(key="share"):
                st.html('<div class="jk"><div class="jk-lbl">Share this matchup</div></div>')
                st.code(f"{base.rstrip('/')}/?{qs}", language=None)
    older = [h for h in st.session_state.get("hist", []) if h["key"] != cur]
    if older:
        st.html('<div class="jk jk-histh"><div class="jk-lbl">Recent forecasts (click to reopen)</div></div>')
        with st.container(horizontal=True, key="hist"):
            for i, h in enumerate(older):
                (r_, b_, po) = h["key"]
                fav = f"Red {h['p'] * 100:.0f}%" if h["p"] >= .5 else f"Blue {(1 - h['p']) * 100:.0f}%"
                st.button(f"{' '.join(map(str, r_))}  vs  {' '.join(map(str, b_))}  ·  {fav}{'  · playoff' if po else ''}",
                          key=f"h{i}", on_click=_load, args=(r_, b_, po))

# ===================================================================== proof: how good
t = M["xgboost"]["test"]
st.html(ui.section("Proof", "How good is it, really?",
                   f"Every number here comes from the <b>latest {stats['n_test_matches']:,} official matches</b>, which the model never saw while "
                   "learning or while choosing its settings. Accuracy is how often it picks the winner; log loss and Brier score judge the quality of the probabilities (lower is better)."))
st.html(ui.facts(stats, meta))
order = [("Coin flip (reference)", None), ("Rating-gap baseline", "baseline_rating_logit"), ("Logistic regression", "logistic_all_features"),
         ("XGBoost (this app)", "xgboost"), ("LightGBM", "lightgbm")]
rows, vals = [], []
for name, key in order:
    if key is None:
        v = (0.5, stats["coin_flip_logloss"], 0.25, 0.5)
    else:
        x = M[key]["test"]
        v = (x["accuracy"], x["log_loss"], x["brier"], x["roc_auc"])
    vals.append(v)
    rows.append([name, ui.pct(v[0]), f"{v[1]:.3f}", f"{v[2]:.3f}", f"{v[3]:.3f}"])
real = list(range(1, len(vals)))
best = {(max(real, key=lambda i: vals[i][0]), 1), (min(real, key=lambda i: vals[i][1]), 2),
        (min(real, key=lambda i: vals[i][2]), 3), (max(real, key=lambda i: vals[i][3]), 4)}
tbl = ui.table(["Model", "Accuracy", "Log loss", "Brier", "ROC-AUC"], [[c for c in r] for r in rows], used=3, best=best)
tbl = tbl + (
    '<div class="jk"><p class="jk-muted" style="font-size:13px;margin-top:12px">Accuracy differences under about 1 point are within noise at this test size. '
    'The tuned XGBoost model\'s clear advantage is probability quality (log loss), meaning its "70%" really means about 70%.</p></div>')
tr_, va_ = M["xgboost"]["train"], M["xgboost"]["val"]
over = ui.hbars([{"label": "Train", "v": tr_["accuracy"], "text": ui.pct(tr_["accuracy"]), "dim": True},
                 {"label": "Validation", "v": va_["accuracy"], "text": ui.pct(va_["accuracy"]), "dim": True},
                 {"label": "Test (final exam)", "v": t["accuracy"], "text": ui.pct(t["accuracy"]), "hot": True}])
sm = stats["score_model"]
score = ui.hbars([{"label": "Guess 'no gap'", "v": sm["baseline_MAE_predict_zero"], "text": f"{sm['baseline_MAE_predict_zero']:.0f} pts", "dim": True},
                  {"label": "This model", "v": sm["test_MAE"], "text": f"{sm['test_MAE']:.0f} pts", "hot": True}], scale=sm["baseline_MAE_predict_zero"])
st.html(ui.grid("2", ui.card(tbl, "Model comparison", "Four models were compared on the same chronological split."),
                ui.card(over + '<div class="jk"><p class="jk-muted" style="font-size:13px;margin:12px 0 22px">Train and test accuracy are close, so it is not just memorizing.</p></div>'
                        + '<div class="jk"><div class="jk-lbl" style="margin:8px 0 4px">Score-gap error (lower is better)</div></div>' + score
                        + f'<div class="jk"><p class="jk-muted" style="font-size:13px;margin-top:10px">R² = {sm["test_R2"]:.2f}. Typical miss on the score gap is about {sm["test_MAE"]:.0f} points.</p></div>',
                        "Overfitting check", "A model that aces practice but flops on new matches is useless.")))

# ===================================================================== calibration + confidence
st.html(ui.section("Trust", "Can you trust the percentages?",
                   "A good forecaster is right about 70% of the time when it says 70%. The line below should hug the dashed diagonal."))
conf_items = [{"label": f"{b['lo'] * 100:.0f}-{b['hi'] * 100:.0f}% sure", "v": b["acc"], "text": ui.pct(b["acc"]), "hot": b["lo"] >= 0.9} for b in stats["confidence"]]
conf_html = ui.hbars(conf_items) + '<div class="jk"><div class="jk-stat" style="margin-top:14px"><span>Matches in each band</span><b>' + \
    " · ".join(f"{b['n']:,}" for b in stats["confidence"]) + '</b></div></div>'
st.html(ui.grid("2", ui.card(ui.calib_svg(stats["calibration"]), "Calibration",
                             "Each dot is 10% of test matches, grouped by predicted win probability. Closer to the diagonal is better."),
                ui.card(conf_html, "Accuracy by confidence", "How often it was right, depending on how sure it was. More confident should mean more accurate.")))

# ===================================================================== leaderboard
st.html(ui.section("Teams", "Team ratings",
                   "Estimated scoring contribution per robot, in points above an average robot, from every official 2026 match. These are estimates inferred from alliance scores."))
board = sorted(((k, s) for k, s in states.items() if s.n >= 15), key=lambda kv: -kv[1].rating)
rank = {k: i + 1 for i, (k, _) in enumerate(board)}
q = st.text_input("Find a team number", key="teamq", placeholder="e.g. 254")
if q.strip().isdigit() and f"frc{int(q)}" in states:
    k = f"frc{int(q)}"
    s = states[k]
    rk = f"#{rank[k]} of {len(board)} teams with 15+ matches" if k in rank else "Not ranked (needs 15+ matches)"
    st.html('<div class="jk"><div class="jk-found jk-glass jk-in"><div class="jk-lbl" style="font-size:20px">Team ' + str(int(q)) + '</div>'
            f'<div class="jk-grid4" style="margin-top:12px"><div><div class="jk-kv">{s.rating:+.0f}</div><div class="jk-kl">Est. points vs avg</div></div>'
            f'<div><div class="jk-kv">{s.n}</div><div class="jk-kl">Matches</div></div>'
            f'<div><div class="jk-kv">{s.wins / max(s.n, 1) * 100:.0f}%</div><div class="jk-kl">Win rate</div></div>'
            f'<div><div class="jk-kv" style="font-size:22px;padding-top:8px">{rk}</div></div></div></div></div>')
elif q.strip():
    st.html('<div class="jk"><div class="jk-warn">No official 2026 data for that team.</div></div>')
top = board[:25]
mxr = max(s.rating for _, s in top)
lb_rows = [[f'<span class="rk">{i + 1}</span>', k[3:], f'{s.rating:+.0f}<span class="jk-mini"><i style="--w:{max(0, s.rating) / mxr * 100:.0f}%"></i></span>',
            f"{s.n}", f"{s.wins / max(s.n, 1) * 100:.0f}%", f"{s.comp['auto']:+.0f}", f"{s.comp['tele']:+.0f}"] for i, (k, s) in enumerate(top)]
st.html(ui.wide(ui.card(ui.table(["#", "Team", "Est. points vs avg", "Matches", "Win rate", "Hub auto", "Hub teleop"], lb_rows),
                        "Top 25 teams", "Minimum 15 matches played.")))


"""HTML builders for the "print" themed page. Everything returns an HTML string for st.html()."""
import base64 as _b64
import html as _h
import re

# JK monogram from joshkoppanalil.com. st.html strips inline <svg>, so it ships as a data URI.
_LOGO_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="10" fill="#131313"/><g transform="translate(32 32) scale(.86) translate(-34 -32)"><path fill="#3a6dff" d="M23 10h8.5v30.5c0 8-5 13.5-13 13.5H10v-8.5h8c3.3 0 5-1.7 5-5z"/><path fill="none" stroke="#f3f4f6" stroke-width="2.4" stroke-linejoin="round" d="M28 10H36.5V34L48 10H57.5L43.92 36.31L58 54H48L36.5 39.52V54H28Z"/></g></svg>'
LOGO = "data:image/svg+xml;base64," + _b64.b64encode(_LOGO_SVG.encode()).decode()

NAMES = {
    "rating_sum": "overall rating (sum of 3 robots)", "rating_max": "best robot's rating",
    "rating_min": "weakest robot's rating", "recent": "recent scoring form", "winrate": "win rate",
    "tele_sum": "teleop (hub) scoring", "auto_sum": "autonomous (hub) scoring", "tower_sum": "tower scoring",
    "end_sum": "measured endgame tower ability", "atower_sum": "measured auto tower ability",
    "n_min": "experience of least-experienced robot", "n_mean": "average experience",
    "recent_mean": "recent scoring form", "bd_n_min": "breakdown history",
}


def esc(x):
    return _h.escape(str(x))


def label(feat):
    if feat == "is_playoff":
        return "playoff match"
    if feat == "comp_level":
        return "match level"
    if feat.startswith("d_"):
        return "Red minus Blue: " + NAMES.get(feat[2:], feat[2:])
    side = "Red" if feat.startswith("a_") else "Blue"
    return f"{side}: " + NAMES.get(feat[2:], feat[2:])


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


# ------------------------------------------------------------------ page chrome
def rich(text):
    """Escape text; *word* becomes a highlighter mark."""
    return re.sub(r"\*(.+?)\*", r"<mark>\1</mark>", esc(text))


def brand():
    return ('<div class="jk"><a class="jk-brand" href="https://joshkoppanalil.com" target="_blank">'
            f'<img src="{LOGO}" alt="JK"><span class="wm">Match Forecast</span></a></div>')


def ext_link():
    return '<div class="jk jk-extw"><a class="jk-pill" href="https://joshkoppanalil.com" target="_blank">joshkoppanalil.com</a></div>'


def hero(stats, meta):
    acc = stats["models"]["xgboost"]["test"]["accuracy"]
    n_test = stats["n_test_matches"]
    return (
        '<div class="jk"><section class="jk-hero">'
        '<h1>Who wins<br>the match?</h1>'
        '<p class="lede">Put six teams on the field and the model calls the winner, the margin, and why. '
        'Tested on the newest matches of the 2026 season, it picked the right winner</p>'
        f'<span class="jk-big"><span>{acc * 100:.1f}%</span></span>'
        f'<p class="after">of the time, across {n_test:,} matches it had never seen.</p>'
        '</section></div>')


def section(eyebrow, title, text=""):
    p = f"<p>{text}</p>" if text else "<p></p>"
    return f'<div class="jk jk-sec jk-rv"><div class="jk-sech"><h2>{rich(title)}</h2>{p}</div></div>'


def facts(stats, meta):
    """The model's report card, shown in the proof section (not the hero)."""
    m = stats["models"]["xgboost"]["test"]
    conf = stats["confidence"][-1]
    cells = [
        (f'{stats["event_holdout"]["accuracy"] * 100:.1f}%', "On brand-new events", "Accuracy on events it never trained on."),
        (f'{conf["acc"] * 100:.1f}%', f'When {int(conf["lo"] * 100)}%+ sure', f'{conf["n"]:,} matches, {conf["share"] * 100:.0f}% of all.'),
        (f'{m["roc_auc"]:.3f}', "ROC-AUC", "0.5 is a coin flip, 1.0 is perfect."),
        (f'{stats["n_test_matches"]:,}', "Test matches", "Held out from training."),
    ]
    src = (f'Trained on {meta["official_matches"]:,} official 2026 matches covering {meta["n_teams"]:,} teams, '
           f'data through {esc(meta["data_through"])}.')
    return ('<div class="jk"><div class="jk-facts">' + "".join(
        f'<div><div class="jk-kv">{v}</div><div class="jk-kl">{esc(l)}</div><div class="jk-ks">{esc(s)}</div></div>'
        for v, l, s in cells) + f'</div><p class="jk-src">{src}</p></div>')


def alliance_head(side):
    cls = "red" if side == "Red" else "blue"
    return f'<div class="jk"><div class="jk-ahead {cls}"><b>{side}</b><span>three robots</span></div></div>'


def label_html(text):
    return f'<div class="jk"><div class="jk-lbl">{esc(text)}</div></div>'


# ------------------------------------------------------------------ charts
def hbars(items, scale=1.0, dim=False):
    """items: dicts with label, v (0..scale), text, optional hot / dim."""
    out = ['<div class="jk">']
    for i, it in enumerate(items):
        w = max(0.0, min(1.0, it["v"] / scale)) * 100
        cls = ("dim " if (dim or it.get("dim")) else "") + ("hot" if it.get("hot") else "")
        out.append(f'<div class="jk-hb {cls}"><span class="t">{esc(it["label"])}</span>'
                   f'<span class="k"><i style="--w:{w:.1f}%;--i:{i}"></i></span><b>{esc(it["text"])}</b></div>')
    out.append("</div>")
    return "".join(out)


def vbars(items, vmax=None, fmt=lambda v: f"{v}"):
    vmax = vmax or max(it["v"] for it in items) or 1
    cols = "".join(
        f'<div class="jk-vb"><span class="v">{esc(fmt(it["v"]))}</span><div class="col"><i style="--h:{it["v"] / vmax * 100:.1f}%"></i></div>'
        f'<span class="l">{esc(it["label"])}</span></div>' for it in items)
    return f'<div class="jk"><div class="jk-vbs">{cols}</div></div>'


def calib_svg(cal):
    """Chart is an SVG embedded as an <img> data URI: Streamlit's st.html strips inline <svg>."""
    P, W = 44, 270
    X = lambda v: P + v * W
    Y = lambda v: P + (1 - v) * W
    g = "".join(f'<line class="grid" x1="{X(t)}" y1="{P}" x2="{X(t)}" y2="{P + W}"/><line class="grid" x1="{P}" y1="{Y(t)}" x2="{P + W}" y2="{Y(t)}"/>'
                f'<text x="{X(t)}" y="{P + W + 18}" text-anchor="middle">{int(t * 100)}%</text><text x="{P - 8}" y="{Y(t) + 4}" text-anchor="end">{int(t * 100)}%</text>'
                for t in (0, .25, .5, .75, 1))
    pts = [(X(c["pred"]), Y(c["actual"])) for c in cal]
    path = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    dots = "".join(f'<rect x="{x - 4:.1f}" y="{y - 4:.1f}" width="8" height="8"/>' for x, y in pts)
    css = ("text{font:12px Archivo,Arial,sans-serif;fill:#6f6b62}.grid{stroke:rgba(19,19,19,.12);stroke-width:1}"
           ".diag{stroke:#d2302a;stroke-width:1.5;stroke-dasharray:6 5;fill:none}"
           ".ln{fill:none;stroke:#131313;stroke-width:2.5;stroke-linejoin:round}rect{fill:#131313}")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {P + W + 16} {P + W + 40}"><style>{css}</style>{g}'
           f'<line class="diag" x1="{X(0)}" y1="{Y(0)}" x2="{X(1)}" y2="{Y(1)}"/><path class="ln" d="{path}"/>{dots}'
           f'<text x="{P + W / 2}" y="{P + W + 36}" text-anchor="middle">Predicted win probability</text>'
           f'<text transform="translate(12 {P + W / 2}) rotate(-90)" text-anchor="middle">Actual win rate</text></svg>')
    uri = "data:image/svg+xml;base64," + _b64.b64encode(svg.encode()).decode()
    return f'<div class="jk"><img class="jk-cal" alt="Calibration chart: predicted vs actual win rate" src="{uri}"></div>'


def table(headers, rows, used=None, best=None):
    """rows: list of lists of cell strings. best: set of (row, col) to highlight."""
    best = best or set()
    th = "".join(f"<th>{esc(h)}</th>" for h in headers)
    body = []
    for r, row in enumerate(rows):
        tds = "".join(f'<td class="{"best" if (r, c) in best else ""}">{cell}</td>' for c, cell in enumerate(row))
        body.append(f'<tr class="{"used" if r == used else ""}">{tds}</tr>')
    return f'<div class="jk"><div class="jk-tw"><table class="jk-tbl"><thead><tr>{th}</tr></thead><tbody>{"".join(body)}</tbody></table></div></div>'


def card(inner, title="", sub=""):
    t = f"<h3>{rich(title)}</h3>" if title else ""
    s = f'<p class="sub">{sub}</p>' if sub else ""
    return f'<div class="jk-card jk-glass">{t}{s}{inner}</div>'


def grid(cols, *cards):
    return f'<div class="jk"><div class="jk-grid{cols} jk-rv">{"".join(cards)}</div></div>'


def wide(inner_card):
    return f'<div class="jk"><div class="jk-rv">{inner_card}</div></div>'


def stat_rows(pairs):
    return "".join(f'<div class="jk-stat"><span>{esc(k)}</span><b>{esc(v)}</b></div>' for k, v in pairs)


# ------------------------------------------------------------------ prediction result
def result(p_red, gap, sd, rows, drivers, conf_note, unknown):
    pr = p_red * 100
    warn = (f'<div class="jk-warn">No official 2026 data for team(s) {", ".join(str(u) for u in unknown)}. '
            'They are treated as average, so this prediction is less reliable.</div>') if unknown else ""
    tr = "".join(
        f'<tr><td><span class="jk-tag {"r" if r["side"] == "Red" else "b"}">{r["side"]}</span> {r["team"]}</td><td>{r["n"]}</td>'
        f'<td>{r["rating"]:+d}<span class="jk-mini"><i style="--w:{r["bar"]:.0f}%"></i></span></td><td>{r["auto"]:+d}</td><td>{r["tele"]:+d}</td><td>{r["tower"]:.1f}</td></tr>'
        for r in rows)
    why = "".join(
        f'<div><span class="jk-tag {"r" if v > 0 else "b"}">{"Red" if v > 0 else "Blue"}</span><b>{esc(label(f))}</b></div>'
        for f, v in drivers)
    note = f'<div class="jk-note">{conf_note}</div>' if conf_note else ""
    w = "r" if pr >= 50 else "b"
    wp = max(pr, 100 - pr)
    side = "Red" if w == "r" else "Blue"
    head = f"{side} leans" if wp < 55 else f"{side} wins" if wp >= 75 else f"{side} favored"
    sub = "Too close to call. The model only leans one way." if wp < 55 else "The model's call for this matchup."
    banner = (f'<div class="jk-win {w}"><div><span class="k">{sub}</span><b>{head}</b></div>'
              f'<div class="p">{wp:.0f}%<span>chance {side} wins</span></div></div>')
    return (
        '<div class="jk"><div class="jk-res jk-in">' + banner + '<div class="jk-resb">' + warn +
        f'<div class="jk-vs" role="img" aria-label="Red {pr:.0f}%, Blue {100 - pr:.0f}%"><i class="r" style="--w:{pr:.1f}%"></i><i class="b"></i></div>'
        f'<div class="jk-vsl"><span class="r">Red {pr:.0f}%</span><span class="mid">50/50 line</span><span class="b">Blue {100 - pr:.0f}%</span></div>'
        f'<div class="jk-tiles"><div class="jk-tile"><div class="v">{gap:+.0f}</div><div class="l">Expected score gap</div><div class="s">Red minus Blue, in points.</div></div>'
        f'<div class="jk-tile"><div class="v sm">{gap - 1.28 * sd:+.0f} to {gap + 1.28 * sd:+.0f}</div><div class="l">Likely range</div>'
        '<div class="s">About 80% of past misses fell inside a range this wide.</div></div>'
        f'<div class="jk-tile"><div class="v">{len(unknown) or "None"}</div><div class="l">Teams with no data</div><div class="s">Unknown teams are treated as average.</div></div></div>'
        + note +
        '<div class="jk-h4">Team estimates</div><div class="jk-tw"><table class="jk-tbl"><thead><tr>'
        '<th>Team</th><th>Matches</th><th>Points vs avg robot</th><th>Hub auto</th><th>Hub teleop</th><th>Endgame tower pts</th></tr></thead>'
        f'<tbody>{tr}</tbody></table></div>'
        '<p class="jk-muted" style="font-size:14px;margin:10px 0 26px">Estimates are inferred from alliance scores, not measured. Only the endgame tower column comes from per-robot data.</p>'
        '<div class="jk-h4">What drove the call</div>'
        f'<div class="jk-why">{why}</div>'
        '<p class="jk-muted" style="font-size:14px;margin-top:12px">This is what the model leaned on, not proof of what causes wins.</p>'
        '</div></div></div>')


def footer():
    return ('<div class="jk"><div class="jk-foot"><span>Built by Josh Koppanalil · <a href="https://joshkoppanalil.com" target="_blank">joshkoppanalil.com</a></span>'
            '<span>Data from The Blue Alliance. Not affiliated with FIRST or TBA.</span></div></div>')


# ------------------------------------------------------------------ alliance recommender
def a_hero(event_name, n_teams, n_played, captain_label):
    where = (f'<p class="fine">{esc(event_name)} · {n_teams} teams · {n_played} matches played</p>') if event_name else ""
    return (
        '<div class="jk"><section class="jk-hero jk-hero-a">'
        '<h1>Who should<br>you pick?</h1>'
        '<p class="lede">Every team at an event, ranked as your alliance partner: by raw points, and by how well they cover what you are weak at.</p>'
        f'{where}</section></div>')


def a_kpis(cards):
    """cards: list of (value_html, label, sub)."""
    return '<div class="jk"><div class="jk-facts">' + "".join(
        f'<div><div class="jk-kv">{v}</div><div class="jk-kl">{esc(l)}</div><div class="jk-ks">{esc(s)}</div></div>'
        for v, l, s in cards) + '</div></div>'


def a_picks(picks):
    """picks: dicts with pick, team, name, score, synergy, points, proj, fit."""
    medal = {1: "gold", 2: "silver", 3: "bronze"}
    cards = []
    for p in picks:
        fit = f'<div class="jk-fit"><span>Covers your weak spot</span><b><mark>{esc(p["fit"])}</mark></b></div>' if p["fit"] else ""
        cards.append(
            f'<div class="jk-card jk-glass jk-pick {medal.get(p["pick"], "")}">'
            f'<div class="jk-pickh"><span class="jk-medal">Pick {p["pick"]}</span><span class="jk-pickscore"><b>{p["score"]:.0f}</b>pick score</span></div>'
            f'<div class="jk-team">{p["team"]}</div><div class="jk-tname">{esc(p["name"]) or "&nbsp;"}</div>'
            + hbars([{"label": "Points", "v": p["points"], "text": f'{p["points"]:.0f}', "hot": True},
                     {"label": "Synergy", "v": p["synergy"], "text": f'{p["synergy"]:.0f}'}], scale=100)
            + f'<div class="jk-stat"><span>Projected alliance</span><b>{p["proj"]:.0f} pts</b></div>{fit}</div>')
    return '<div class="jk"><div class="jk-grid3">' + "".join(cards) + '</div></div>'


def a_compare(rows, you, cand):
    """rows: (category, you_value, cand_value). Paired bars on one shared scale."""
    mx = max([max(a, b, 0) for _, a, b in rows] + [1e-9])
    out = [f'<div class="jk"><div class="jk-leg"><span class="you">{esc(you)}</span><span class="cand">{esc(cand)}</span></div>']
    for c, a, b in rows:
        out.append(f'<div class="jk-cmp"><span class="t">{esc(c)}</span><div class="bb">'
                   f'<div class="k you"><i style="--w:{max(a, 0) / mx * 100:.1f}%"></i><b>{a:.1f}</b></div>'
                   f'<div class="k cand"><i style="--w:{max(b, 0) / mx * 100:.1f}%"></i><b>{b:.1f}</b></div></div></div>')
    out.append("</div>")
    return "".join(out)


def a_how():
    items = [
        ("Points score", "Projected alliance score = your OPR + their OPR + a typical third robot (median OPR of teams still available), scaled 0-100."),
        ("Synergy", "For each scoring category, every team's contribution comes from component OPR on TBA score breakdowns. "
                    "Partners earn synergy for being strong where <b>you</b> are weak, weighted by how many points that category is worth here."),
        ("Pick score", "A blend of the two, set with the Points vs synergy slider."),
        ("Best fit", "The category where they help you most."),
    ]
    return '<div class="jk"><div class="jk-grid2">' + "".join(
        f'<div class="jk-card jk-glass"><h3>{esc(t)}</h3><p class="jk-muted" style="font-size:15px;line-height:1.6;margin-top:6px">{d}</p></div>'
        for t, d in items) + '</div></div>'


def a_empty(title, text):
    return (f'<div class="jk"><div class="jk-card jk-glass jk-empty"><div class="jk-lbl">{esc(title)}</div>'
            f'<p class="jk-muted" style="font-size:15.5px">{text}</p></div></div>')

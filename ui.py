"""HTML builders for the themed page. Everything returns an HTML string for st.html()."""
import base64 as _b64
import html as _h

# JK monogram from joshkoppanalil.com. st.html strips inline <svg>, so it ships as a data URI.
_LOGO_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><defs><linearGradient id="t" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#17181e"/><stop offset=".6" stop-color="#08080a"/></linearGradient></defs><rect width="64" height="64" rx="14" fill="url(#t)"/><rect x=".5" y=".5" width="63" height="63" rx="13.5" fill="none" stroke="#fff" stroke-opacity=".08"/><g transform="translate(32 32) scale(.86) translate(-34 -32)"><path fill="#3a6dff" d="M23 10h8.5v30.5c0 8-5 13.5-13 13.5H10v-8.5h8c3.3 0 5-1.7 5-5z"/><path fill="none" stroke="#f3f4f6" stroke-width="2.4" stroke-linejoin="round" d="M28 10H36.5V34L48 10H57.5L43.92 36.31L58 54H48L36.5 39.52V54H28Z"/></g></svg>'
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


def count(n, suffix=""):
    """Number that counts up from 0 (CSS only; ends on the true value even if unsupported)."""
    return f'<span class="jk-count" style="--to:{int(n)}" data-to="{int(n)}" aria-label="{int(n)}"></span>{suffix}'


# ------------------------------------------------------------------ page chrome
def brand():
    return ('<div class="jk"><a class="jk-brand" href="https://joshkoppanalil.com" target="_blank">'
            f'<img src="{LOGO}" alt="JK"><em>FRC <i>/</i> Toolkit</em></a></div>')


def ext_link():
    return '<div class="jk jk-extw"><a class="jk-pill" href="https://joshkoppanalil.com" target="_blank">joshkoppanalil.com ↗</a></div>'


def scoreboard(left, right, match_label):
    """Broadcast-style scoreboard: red plate | live match clock | blue plate. left/right: (title, caption, number)."""
    def side(cls, s):
        return (f'<div class="sb-side {cls}"><div class="sb-lbl"><b>{esc(s[0])}</b>{esc(s[1])}</div>'
                f'<div class="sb-num">{count(s[2])}</div></div>')
    return ('<div class="jk-board" role="img" aria-label="Scoreboard">' + side("r", left) +
            '<div class="sb-mid"><div class="sb-phase"><span class="tele">TELEOP</span><span class="end">ENDGAME</span></div>'
            '<div class="sb-clock" aria-hidden="true"><span class="m"></span><span class="c">:</span><span class="s"></span></div>'
            f'<div class="sb-match">{esc(match_label)}</div></div>' + side("b", right) + '</div>')


def segments(frac, n=20):
    """LED meter: n skewed segments, lit up to frac (the last one partially)."""
    out = []
    for i in range(n):
        f = max(0.0, min(1.0, frac * n - i))
        if f >= 1:
            out.append(f'<i class="on" style="--i:{i}"></i>')
        elif f > 0:
            out.append(f'<i class="half" style="--f:{f * 100:.0f}%"></i>')
        else:
            out.append("<i></i>")
    return '<div class="jk-seg">' + "".join(out) + "</div>"


def hero(stats, meta):
    m = stats["models"]
    acc = m["xgboost"]["test"]["accuracy"]
    base = m["baseline_rating_logit"]["test"]["accuracy"]
    n_test = stats["n_test_matches"]
    whole, dec = f"{acc * 100:.1f}".split(".")
    bars = hbars([{"label": "Coin flip", "v": 0.5, "text": "50.0%", "dim": True},
                  {"label": "Simple baseline", "v": base, "text": pct(base), "dim": True},
                  {"label": "This model", "v": acc, "text": pct(acc), "hot": True}], scale=1.0)
    board = scoreboard(("Red", "official matches", meta["official_matches"]), ("Blue", "teams rated", meta["n_teams"]),
                       f"FRC 2026 · REBUILT · thru {meta['data_through']}")
    return (
        '<div class="jk"><section class="jk-hero">' + board +
        '<div class="jk-herog"><div>'
        '<div class="jk-in" style="--d:.15"><span class="jk-live"><i class="jk-dot"></i>Match predictor · live model</span></div>'
        f'<h1>{title_words("Who wins the match?")}</h1>'
        '<p class="intro jk-in" style="--d:.55">Put six teams on the field. The model calls the winner, the margin, and why.</p>'
        f'<p class="jk-meta jk-in" style="--d:.7"><span>tested on <b>{n_test:,}</b> matches it never saw</span></p></div>'
        '<div class="jk-led jk-glass jk-in" style="--d:.35">'
        f'<div class="jk-ledv">{count(int(whole))}<small>.{dec}%</small></div>'
        '<div class="jk-ledl">Winner accuracy · unseen matches</div>' + segments(acc) + bars +
        f'<div class="jk-ledl" style="margin-top:10px;text-transform:none;letter-spacing:0">Picks the winner about as often as the baseline, but its percentages are '
        f'more honest: log loss {m["xgboost"]["test"]["log_loss"]:.2f} vs {m["baseline_rating_logit"]["test"]["log_loss"]:.2f} (lower is better).</div>' +
        '</div></div></section></div>')


def title_words(text):
    """Headline whose words blur-rise in one by one; the accent dot sits on the last word."""
    ws = text.split()
    out = []
    for i, w in enumerate(ws):
        dot = '<span class="hd"></span>' if i == len(ws) - 1 else ""
        out.append(f'<span class="w" style="--d:{.15 + i * .09:.2f}">{esc(w)}{dot}</span>')
    return " ".join(out)


def kpis(stats, meta):
    m = stats["models"]["xgboost"]["test"]
    conf = stats["confidence"][-1]
    cards = [
        ("Unseen-event accuracy", f'{stats["event_holdout"]["accuracy"] * 100:.1f}<em>%</em>', "On events it never trained on."),
        (f'Right when {int(conf["lo"] * 100)}%+ sure', f'{conf["acc"] * 100:.1f}<em>%</em>',
         f'{conf["n"]:,} matches, {conf["share"] * 100:.0f}% of all.'),
        ("ROC-AUC", f'{m["roc_auc"]:.3f}', "0.5 is chance, 1.0 is perfect."),
        ("Matches tested", f'{stats["n_test_matches"]:,}', f'Held out from training.'),
    ]
    return '<div class="jk"><div class="jk-grid4" style="margin-top:6px">' + "".join(
        f'<div class="jk-kpi jk-glass jk-hover" style="--i:{i}"><div class="jk-kv">{v}</div><div class="jk-kl">{esc(l)}</div><div class="jk-ks">{esc(s)}</div></div>'
        for i, (l, v, s) in enumerate(cards)) + '</div></div>'


def section(eyebrow, title, text=""):
    p = f"<p>{text}</p>" if text else ""
    return f'<div class="jk jk-sec jk-rv"><div class="jk-sech"><div class="jk-eyebrow">{esc(eyebrow)}</div><h2>{esc(title)}</h2>{p}</div></div>'


def alliance_head(side):
    cls = "red" if side == "Red" else "blue"
    return f'<div class="jk"><div class="jk-ahead {cls}"><b>{side} alliance</b><span>Driver stations 1-3</span></div></div>'


# ------------------------------------------------------------------ charts
def hbars(items, scale=1.0, dim=False):
    """items: dicts with label, v (0..scale), text, optional hot."""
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
        f'<div class="jk-vb"><span class="v">{esc(fmt(it["v"]))}</span><div class="col"><i style="--h:{it["v"] / vmax * 100:.1f}%;--i:{i}"></i></div>'
        f'<span class="l">{esc(it["label"])}</span></div>' for i, it in enumerate(items))
    return f'<div class="jk"><div class="jk-vbs">{cols}</div></div>'


def calib_svg(cal):
    """Chart is an SVG embedded as an <img> data URI: Streamlit's st.html strips inline <svg>."""
    import base64
    P, W = 40, 270
    X = lambda v: P + v * W
    Y = lambda v: P + (1 - v) * W
    g = "".join(f'<line class="grid" x1="{X(t)}" y1="{P}" x2="{X(t)}" y2="{P + W}"/><line class="grid" x1="{P}" y1="{Y(t)}" x2="{P + W}" y2="{Y(t)}"/>'
                f'<text x="{X(t)}" y="{P + W + 16}" text-anchor="middle">{int(t * 100)}%</text><text x="{P - 8}" y="{Y(t) + 4}" text-anchor="end">{int(t * 100)}%</text>'
                for t in (0, .25, .5, .75, 1))
    pts = [(X(c["pred"]), Y(c["actual"])) for c in cal]
    path = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" style="animation-delay:{i * 0.14 + 0.5:.2f}s"/>' for i, (x, y) in enumerate(pts))
    css = ("text{font:10px Martian Mono,ui-monospace,monospace;fill:#858a96}.grid{stroke:rgba(255,255,255,.08);stroke-width:1}"
           ".diag{stroke:rgba(255,255,255,.35);stroke-width:1.5;stroke-dasharray:5 5;fill:none}"
           ".ln{fill:none;stroke:#ffb020;stroke-width:3;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;stroke-dashoffset:1;"
           "animation:d 2s cubic-bezier(.3,.7,.3,1) .3s forwards}"
           "circle{fill:#07080c;stroke:#ffb020;stroke-width:2.5;transform-box:fill-box;transform-origin:center;animation:p .5s cubic-bezier(.3,1.7,.5,1) both}"
           "@keyframes d{to{stroke-dashoffset:0}}@keyframes p{from{transform:scale(0)}}")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {P + W + 14} {P + W + 36}"><style>{css}</style>{g}'
           f'<line class="diag" x1="{X(0)}" y1="{Y(0)}" x2="{X(1)}" y2="{Y(1)}"/><path class="ln" pathLength="1" d="{path}"/>{dots}'
           f'<text x="{P + W / 2}" y="{P + W + 32}" text-anchor="middle">Predicted win probability</text>'
           f'<text transform="translate(12 {P + W / 2}) rotate(-90)" text-anchor="middle">Actual win rate</text></svg>')
    uri = "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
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
    t = f"<h3>{esc(title)}</h3>" if title else ""
    s = f'<p class="sub">{sub}</p>' if sub else ""
    return f'<div class="jk-card jk-glass jk-hover">{t}{s}{inner}</div>'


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
        f'<tr style="--r:{i}"><td><span class="jk-tag {"r" if r["side"] == "Red" else "b"}">{r["side"]}</span> {r["team"]}</td><td>{r["n"]}</td>'
        f'<td>{r["rating"]:+d}<span class="jk-mini"><i style="--w:{r["bar"]:.0f}%"></i></span></td><td>{r["auto"]:+d}</td><td>{r["tele"]:+d}</td><td>{r["tower"]:.1f}</td></tr>'
        for i, r in enumerate(rows))
    why = "".join(
        f'<div style="--r:{i}"><span class="jk-tag {"r" if v > 0 else "b"}">{"RED" if v > 0 else "BLUE"}</span><span><b>{esc(label(f))}</b></span></div>'
        for i, (f, v) in enumerate(drivers))
    note = f'<div class="jk-note">{conf_note}</div>' if conf_note else ""
    w = "r" if pr >= 50 else "b"
    wp = max(pr, 100 - pr)
    who = ("Red" if w == "r" else "Blue") + " alliance"
    call = "Too close to call · leaning" if wp < 55 else "Predicted winner"
    banner = (f'<div class="jk-win {w}"><div><span class="k">{call}</span><b>{who}</b></div>'
              f'<div class="p">{wp:.0f}<small>%</small></div></div>')
    return (
        '<div class="jk"><div class="jk-res jk-glass jk-in">' + banner + '<div class="jk-resb">' + warn +
        '<div class="jk-eyebrow">Win probability</div>'
        f'<div class="jk-vs"><i class="r" style="--w:{pr:.1f}%">Red {pr:.0f}%</i><i class="b">Blue {100 - pr:.0f}%</i></div>'
        '<div class="jk-vsl"><span>Red alliance</span><span>Blue alliance</span></div>'
        f'<div class="jk-tiles"><div class="jk-tile"><div class="v">{pr:.0f}%</div><div class="l">Red win chance</div></div>'
        f'<div class="jk-tile"><div class="v">{100 - pr:.0f}%</div><div class="l">Blue win chance</div></div>'
        f'<div class="jk-tile"><div class="v">{gap:+.0f}</div><div class="l">Score gap (Red − Blue)</div>'
        f'<div class="s">Rough range {gap - 1.28 * sd:+.0f} to {gap + 1.28 * sd:+.0f}; about 80% of past errors were this small. Not a guarantee.</div></div></div>'
        + note +
        '<div class="jk-eyebrow" style="margin-bottom:8px">Team estimates</div><div class="jk-tw"><table class="jk-tbl"><thead><tr>'
        '<th>Team</th><th>Matches</th><th>Est. points vs avg robot</th><th>Est. hub auto</th><th>Est. hub teleop</th><th>Measured endgame tower pts</th></tr></thead>'
        f'<tbody>{tr}</tbody></table></div>'
        '<p class="jk-muted" style="font-size:12.5px;margin:10px 0 22px">Estimates are inferred from alliance scores, not measured. Only the endgame tower column comes from per-robot data.</p>'
        '<div class="jk-eyebrow" style="margin-bottom:6px">What drove this prediction</div>'
        f'<div class="jk-why">{why}</div>'
        '<p class="jk-muted" style="font-size:12.5px;margin-top:12px">This shows what the model leaned on. It is not proof of what causes wins.</p>'
        '</div></div></div>')


def footer():
    return ('<div class="jk"><div class="jk-foot"><span>Built by Josh Koppanalil · <a href="https://joshkoppanalil.com" target="_blank">joshkoppanalil.com</a></span>'
            '<span>Data: The Blue Alliance. Not affiliated with FIRST or TBA.</span></div></div>')


# ------------------------------------------------------------------ alliance recommender
def a_hero(event_name, n_teams, n_played, captain_label):
    meta = (f'<span><b>{esc(event_name)}</b></span><i></i><span><b>{n_teams}</b> teams</span><i></i>'
            f'<span><b>{n_played}</b> matches played</span>') if event_name else ""
    return (
        '<div class="jk"><section class="jk-hero jk-hero-a"><div>'
        '<div class="jk-in" style="--d:.05"><span class="jk-live"><i class="jk-dot"></i>FRC · Alliance selection</span></div>'
        f'<h1>{title_words("Who should you pick?")}</h1>'
        '<p class="intro jk-in" style="--d:.55">Ranks every team at an event as your partner, by raw points and by how well they cover your weak spots.</p>'
        f'<p class="jk-meta jk-in" style="--d:.7">{meta}</p></div></section></div>')


def a_kpis(cards):
    """cards: list of (value_html, label, sub)."""
    return '<div class="jk"><div class="jk-grid4">' + "".join(
        f'<div class="jk-kpi jk-glass jk-hover" style="--i:{i}"><div class="jk-kv">{v}</div><div class="jk-kl">{esc(l)}</div><div class="jk-ks">{esc(s)}</div></div>'
        for i, (v, l, s) in enumerate(cards)) + '</div></div>'


def a_picks(picks):
    """picks: dicts with pick, team, name, score, synergy, points, proj, fit."""
    medal = {1: "gold", 2: "silver", 3: "bronze"}
    cards = []
    for i, p in enumerate(picks):
        fit = f'<div class="jk-fit"><span>Covers your weak spot</span><b>{esc(p["fit"])}</b></div>' if p["fit"] else ""
        cards.append(
            f'<div class="jk-card jk-glass jk-hover jk-pick {medal.get(p["pick"], "")}" style="--i:{i}">'
            f'<div class="jk-pickh"><span class="jk-medal">#{p["pick"]}</span><span class="jk-pickscore"><b>{p["score"]:.0f}</b>pick score</span></div>'
            f'<div class="jk-team">{p["team"]}</div><div class="jk-tname">{esc(p["name"]) or "&nbsp;"}</div>'
            + hbars([{"label": "Points", "v": p["points"], "text": f'{p["points"]:.0f}', "hot": True},
                     {"label": "Synergy", "v": p["synergy"], "text": f'{p["synergy"]:.0f}'}], scale=100)
            + f'<div class="jk-stat"><span>Projected alliance</span><b>{p["proj"]:.0f} pts</b></div>{fit}</div>')
    return '<div class="jk"><div class="jk-grid3">' + "".join(cards) + '</div></div>'


def a_compare(rows, you, cand):
    """rows: (category, you_value, cand_value). Paired bars on one shared scale."""
    mx = max([max(a, b, 0) for _, a, b in rows] + [1e-9])
    out = [f'<div class="jk"><div class="jk-leg"><span class="you">{esc(you)}</span><span class="cand">{esc(cand)}</span></div>']
    for i, (c, a, b) in enumerate(rows):
        out.append(f'<div class="jk-cmp"><span class="t">{esc(c)}</span><div class="bb">'
                   f'<div class="k you"><i style="--w:{max(a, 0) / mx * 100:.1f}%;--i:{i}"></i><b>{a:.1f}</b></div>'
                   f'<div class="k cand"><i style="--w:{max(b, 0) / mx * 100:.1f}%;--i:{i}"></i><b>{b:.1f}</b></div></div></div>')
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
        f'<div class="jk-card jk-glass jk-hover"><h3>{esc(t)}</h3><p class="jk-muted" style="font-size:14px;line-height:1.6;margin-top:6px">{d}</p></div>'
        for t, d in items) + '</div></div>'


def a_empty(title, text):
    return (f'<div class="jk"><div class="jk-card jk-glass jk-empty jk-in"><div class="jk-eyebrow">{esc(title)}</div>'
            f'<p class="jk-muted" style="margin-top:8px;font-size:15px">{text}</p></div></div>')

# FRC 2026 (REBUILT) Match Predictor

Streamlit demo of a leakage-safe machine-learning model that predicts FRC match winners from
pre-match team history. Trained on official 2026 matches from The Blue Alliance.

- Winner accuracy on held-out (latest 20%) official matches: ~77%
- Run locally: `pip install -r requirements.txt` then `streamlit run streamlit_app.py`
- Design: "print" theme, built like a sports page rather than a dashboard: off-white paper, black ink, heavy
  Archivo headlines, hard rules, flat red/blue for the alliances and no gradients or glow. The hero is just the
  question and the model's accuracy; the full report card lives in the proof section.
  Styles live in `assets/style.css`, HTML builders in `ui.py`.
- Live mode: the default matchup is forecast on first load, and after that any edit to a team or the playoff toggle
  re-runs the forecast automatically. Recent forecasts in the session show up as chips you can click to reopen.
- Matchups are shareable: `?red=254,1678,971&blue=118,148,111` (add `&playoff=1`) opens pre-filled and auto-predicts.
- `streamlit_app.py` is the router and themed nav bar; the two pages live in `app_pages/` (Match Predictor, Alliance Recommender).
- The Alliance Recommender needs a TBA read key: set `TBA_API_KEY` in Streamlit secrets, or paste one on the page.
- `deploy/` holds the exported model (native XGBoost JSON) and per-team ratings. No API keys, no raw data.
- `src/` is just the feature code the app needs. The full training pipeline (validation, leakage
  tests, model comparison) lives in the main project, `frc_ml`.

Data: The Blue Alliance (thebluealliance.com). Not affiliated with FIRST or TBA.

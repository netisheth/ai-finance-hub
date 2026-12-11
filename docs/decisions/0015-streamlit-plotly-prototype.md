# 0015. Prototype stack: Streamlit + Plotly, reading the CSVs directly

- Status: Accepted (Neti asked about Streamlit; chosen for speed)
- Date: 2026-12-11
- Source: [architecture.md](../architecture.md), [dashboard-design.md](../dashboard-design.md) "Prototype stack"

## Context
Phase 1 needs a working dashboard on ~5,800 sample rows quickly, with hover tooltips, click-to-filter,
page navigation, a household switcher and rule-based insights. No database, accounts or network calls.

## Options considered
- **Streamlit + Plotly (chosen):** pure Python, same pandas code as the data generator and insight rules;
  built-in page navigation, widgets, tables with sparklines, and Plotly click selection.
- Dash + Plotly: finer control of callbacks and layout, but roughly twice the code for the same pages.
- React + a chart library: best polish and full control, but a second language and a build step; premature for a prototype.

## Decision
- `app/` holds a Streamlit app (`app.py` + one file per page in `app/views/`), Plotly charts, pandas.
- Insight rules live in `app/insights.py` with no Streamlit dependency, so `tests/validate_insights.py`
  checks them against `answer_key.csv`.
- Filters are kept in session state and mirrored to the URL query string.

## Consequences
- Fast to change; runs locally with `pip install -r app/requirements.txt` and `streamlit run app/app.py`.
- Limits accepted for now: Streamlit reruns the page on each click (fine at this size); treemap blocks
  are not clickable in Streamlit, so the Overview uses clickable ranked bars instead (see ADR 0018);
  styling is constrained compared with a custom front end. Revisit if the product moves past the prototype.

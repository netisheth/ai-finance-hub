# Architecture

_Living document. Update it whenever a decision record changes the design._

## In one picture

```mermaid
flowchart LR
    G[scripts/generate_sample_data.py] --> S[(data/sample/*.csv)]
    R[(data/rewards/*.csv)] --> RW
    S --> D[data.py<br/>load + derived columns]
    D --> I[insights.py<br/>insight rules]
    D --> RW[rewards.py<br/>card rewards]
    D --> RC[recurring_calc.py<br/>price history, next charges]
    I --> F[findings.py<br/>one ranked to-do list]
    RW --> F
    F --> UI[ui.py<br/>selection, filters, theme]
    RC --> UI
    UI --> P[views/<br/>Home, Explore, Recurring,<br/>Card rewards, Recap, Transactions]
```

The app is small on purpose: CSV files in, plain pandas logic in the middle, Streamlit pages on top. There is
no database and no server besides Streamlit ([decision 0015](decisions/0015-streamlit-plotly-prototype.md)).
About 5,800 transactions load in well under a second.

## Layers

| Layer | Files | What it does | Uses Streamlit? |
| --- | --- | --- | --- |
| Data | `data/sample/*.csv`, `data/rewards/*.csv` | Generated transactions, cards and answer key; editable card reward rules | No |
| Loading | `app/data.py` | Reads the CSVs, adds derived columns (month, card label, is spend) | No |
| Rules | `app/insights.py` | Every insight rule: duplicates, overlaps, price rises, new and forgotten plans, fees, double charges, suspicious charges, unusual purchases, travel spikes, creep, category movers | No |
| | `app/rewards.py` | Values every purchase on every family card, counting caps and rotating categories | No |
| | `app/recurring_calc.py` | Price changes and the next expected charge of each plan | No |
| | `app/findings.py` | Turns insights and card switches into one list of to-dos (ranked by dollars a year) and one list of one-off checks, plus the money-leaks total | No |
| Shared UI | `app/ui.py` | The shared selection and sidebar filters, the URL, colours, cards, tiles, page headers, links between pages | Yes |
| | `app/yearly_recap.py` | The year in review text and charts | Yes |
| Pages | `app/views/*.py` | One file per page | Yes |
| Entry | `app/app.py` | Theme CSS, navigation, aliases for old links, then runs the page | Yes |

**Why the split matters:** everything in the *Rules* layer is plain pandas with no Streamlit, so the four
test scripts in `tests/` can import and check it directly, without starting the app.

## How a page is drawn

Each time the user clicks anything, Streamlit runs the script from the top:

1. `app.py` sets the theme and the navigation (pages in a top bar).
2. `ui.init_state()` reads the URL the first time (`?hh=H2&range=…&cat=Groceries`) into the session.
3. `ui.filter_bar()` draws the left sidebar and returns a **`View`**: the household's rows, the filtered
   spending, the period's first and last month, and the cards. It also writes the selection back to the URL.
4. `ui.follow_queued()` handles a jump from another page (for example *Show me* on Home opening Explore with
   that finding's rows).
5. The page in `views/` reads the `View` and draws its charts.

Slow work is cached with `st.cache_data`: the CSVs, each household's insights, and the rewards simulation.

## Main design choices in the code

- **Rules are data where possible.** Card reward rates, caps and rotating quarters live in
  `data/rewards/reward_rules.csv`, so a change in card terms is a CSV edit, not a code change
  ([decision 0019](decisions/0019-card-rewards-page.md)).
- **One findings model.** Every finding has one id, so *Mark OK* hides it on every page at once
  ([decision 0022](decisions/0022-one-findings-list.md)).
- **One selection, one click rule.** Filters live in one place (the sidebar), every page reads them, and on
  Explore every click narrows them ([decisions 0021](decisions/0021-three-views-one-selection.md),
  [0026](decisions/0026-left-sidebar-and-one-palette.md)).
- **Each insight carries its evidence.** An insight holds the exact transaction ids that triggered it and a
  plain "how we found this" sentence ([decision 0002](decisions/0002-rule-based-insights.md)).
- **No AI in the numbers.** Rules and fixed text templates only, so every number is explainable and repeatable
  ([decision 0011](decisions/0011-no-ai-in-v1.md)). The one AI feature, the **Ask my cards** page, answers
  questions about card terms from the issuers' documents and never touches spending numbers
  (`app/ask_backend.py` → `notebooks/learn/lab.py`; [decision 0028](decisions/0028-ask-my-cards-rag.md)).
- **Charts are Plotly.** Streamlit's built-in ECharts chart was looked at and kept as an option for later
  ([decision 0023](decisions/0023-visual-forms.md)).
- **One palette** in `ui.py` (`CARD_COLORS`, `CARD_TINTS`, `CAT_COLORS`, `UP`, `DOWN`), used by every page.

## Data model

One flat transactions table with the same columns for every household, plus a small cards table
([decision 0008](decisions/0008-clean-csv-schema.md)). **Spend** is every row except card payments; refunds
are negative and net against their category. Full column list in [sample data](sample-data.md).

## Gotchas for whoever works on it next

- Streamlit does not reload code changes on its own in this setup: restart `streamlit run` after an edit.
- Streamlit serves the default page only at `/`. `app.py` adds hidden pages so `/home`, `/overview` and
  `/spending` (old links) still open the right page.
- A Plotly chart's click handler must not read a variable name that is reused later in the script.
- Numeric-looking category labels (like "2025") need a numeric axis with tick text, or Plotly treats them as
  numbers.
- Text annotations on a Plotly log axis take `log10` of the y value.

## Later phases (not started)

See [roadmap and limitations](roadmap.md).

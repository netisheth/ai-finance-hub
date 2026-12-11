# AI Finance Hub

**A household spending dashboard that puts every credit card in one place and tells a family what is worth acting on.**

Most families spend on several cards, held by different people, at different banks. Nobody sees the whole
picture, so the same subscription gets paid twice, prices creep up, fees go unnoticed, and groceries land on
the card that pays the least back. This dashboard brings all of those cards together and answers three
questions:

1. **Did this month go OK?**
2. **Where did the money go, and who spent it?**
3. **What should we do about it?** (with a dollar value a year for each item)

![Home page for the sample young family](docs/images/screenshots/00-hero.png)

> **Status:** a working portfolio prototype on generated sample data. No bank connections and no real
> personal data. Every insight is a plain rule you can read, not an AI guess.

## What it finds

For the sample young family (two parents, two kids, four cards), the dashboard finds **about $4,452 a year
worth a call**:

| Type | Example | A year |
| --- | --- | --- |
| Price rises | Daycare up 10%, car insurance up 28%, internet promo ended | $3,263 |
| Duplicates and overlaps | Netflix billed on two cards, two music plans, two cloud plans | $547 |
| Better card for the purchase | Kids' spending on a 1% card when a 2% card is in the family | $642 |

It also flags one-off things to check: double charges, unusual purchases, travel spikes and categories that
moved. See [worked examples](docs/examples.md) for how each number is reached.

## The pages

| Page | Question it answers | Screenshot |
| --- | --- | --- |
| **Home** | Did this month go OK, and what should we do? | [view](docs/images/screenshots/01-home-young-family.png) |
| **Explore** | When, on what, by whom, and which charges? Every click narrows the selection. | [view](docs/images/screenshots/04-explore.png) |
| **Bills and cards → Recurring and fees** | What repeats, on which card, what went up, and what is due next? | [view](docs/images/screenshots/06-recurring-and-fees.png) |
| **Bills and cards → Card rewards** | Is each purchase on the best card the family already holds? | [view](docs/images/screenshots/07-card-rewards.png) |
| **Reports → Recap** | A printable summary of one month or the whole year | [month](docs/images/screenshots/08-recap-month.png) · [year](docs/images/screenshots/09-recap-year.png) |
| **Reports → Transactions search** | Find any charge | [view](docs/images/screenshots/10-transactions.png) |

The left sidebar holds the household picker and every filter (period, member, card, category, merchant).
The selection carries across pages and is kept in the URL, so any view can be bookmarked.
The [page guide](docs/pages.md) explains every chart and what a click does.

## Run it

You need Python 3.10 or newer (it is built and tested on 3.12).

```bash
python3 -m venv .venv && source .venv/bin/activate
```

```bash
pip install -r app/requirements.txt
```

```bash
streamlit run app/app.py
```

The dashboard opens at http://localhost:8501. Run it from the project folder.

On a Mac whose only Python is 3.9, use [uv](https://docs.astral.sh/uv/) to get 3.12:
`uv venv --python 3.12 .venv && uv pip install -r app/requirements.txt`.

The sample data is already in `data/sample/`. To rebuild it (same seed, same files every time):

```bash
python3 scripts/generate_sample_data.py
```

## Check it works

Four test scripts check the rules against known answers. Run them from the project folder:

```bash
for t in tests/validate_*.py; do python "$t"; done
```

The sample data has 38 planted problems (duplicates, price rises, double charges and so on) listed in an
answer key, and the insight rules find all 37 they are meant to find. See [testing](docs/testing.md).

## How it is built

Python, pandas, [Streamlit](https://streamlit.io) for the pages and [Plotly](https://plotly.com/python/) for
the charts. The app reads CSV files directly; there is no database. All the logic (insights, card rewards,
price history, the to-do list) is plain pandas with no Streamlit inside, so it can be tested on its own.

```
CSV files ──► data.py ──► rule engines ─────────► findings.py ──────────► pages
              (load)      insights.py             (one ranked to-do list)
                          rewards.py
                          recurring_calc.py
```

More in [architecture](docs/architecture.md).

## Documentation

| Read this | To learn |
| --- | --- |
| [Project overview](docs/overview.md) | The problem, who it is for, the sample households, and what makes it different |
| [User journey](docs/user-journey.md) | A monthly check-in, step by step |
| [Worked examples](docs/examples.md) | Real findings from the sample data and how each was worked out |
| [Page guide](docs/pages.md) | Every page and chart, and what a click does |
| [Architecture](docs/architecture.md) | Files, data flow and the main design choices in the code |
| [Sample data](docs/sample-data.md) | The households, the columns, the categories and the planted problems |
| [Testing](docs/testing.md) | What each test checks, and how to retake the screenshots |
| [Roadmap and limitations](docs/roadmap.md) | What is built, what could come next, and what is out of scope |
| [Decision log](docs/decisions/README.md) | 27 short records of every major decision, and why |

## Project structure

```
ai-finance-hub/
├── app/
│   ├── app.py               # starts the app: theme, navigation, sidebar
│   ├── ui.py                # shared selection, filters, colours, cards and tiles
│   ├── data.py              # loads the CSVs
│   ├── insights.py          # every insight rule (duplicates, price rises, fees, spikes ...)
│   ├── findings.py          # turns insights and card switches into one ranked to-do list
│   ├── rewards.py           # values each purchase on every family card
│   ├── recurring_calc.py    # price history and next-charge dates
│   ├── yearly_recap.py      # the year in review
│   └── views/               # one file per page
├── data/
│   ├── sample/              # generated households, cards and the answer key
│   └── rewards/             # card reward rules, editable without touching code
├── docs/                    # the documents listed above, decisions and screenshots
├── scripts/
│   ├── generate_sample_data.py
│   └── take_screenshots.py
└── tests/                   # four validation scripts
```

## Limitations

Sample data only, credit cards only (no income or bank accounts), US-style cards and categories, and reward
rates checked against 2026 card terms but not updated automatically. See
[roadmap and limitations](docs/roadmap.md).

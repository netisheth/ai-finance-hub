# Testing

The project checks its logic against **known right answers**. The sample data was generated with problems
planted on purpose (a duplicate Netflix, a price rise, a double charge ...), and every one is written down in
`data/sample/answer_key.csv` ([decision 0009](decisions/0009-planted-scenarios-answer-key.md)). The tests
check that the rules find them, and that the numbers add up.

The tests are plain Python scripts, with no test framework to install. Each prints `PASS` or `FAIL` per
check and ends with an error code if anything fails. They import the rule engines directly, so the app does not
need to be running.

## Run them

From the project folder, with the virtual environment active:

```bash
for t in tests/validate_*.py; do python "$t"; done
```

## What each one checks

| Script | Checks | Result today |
| --- | --- | --- |
| `validate_insights.py` | Every insight rule against the answer key, for all three households. It also lists the extra findings that are not in the answer key, so they can be reviewed by eye. | 37 of 37 planted problems found (the 38th, seasonal kids' spending, is a pattern, not an alert) |
| `validate_findings.py` | The to-do list and one-off checks: every finding lands in exactly one list, to-dos are ranked by dollars a year, card switches are worth $10 or more and use only held cards, the money-leaks total adds up, and the young family's known totals (price rises $3,263, duplicates $547) | 33 checks pass |
| `validate_recurring.py` | Price rises are found at the right month, usage-based bills (electricity, water) are not called price rises, next charges fall in the right window, stopped plans get no next charge, and a duplicate Netflix shows two upcoming charges | 15 checks pass |
| `validate_rewards.py` | Card rewards: only held cards are suggested, the best-card plan is never below what was earned, fees and payments earn nothing, own-cards mode keeps each purchase with its holder, the 6% grocery cap and the Discover rotating cap hold, warehouse clubs are not supermarkets, refunds take rewards back | 31 checks pass |

Results above were last run on Dec 11, 2026.

## Checking the pages

The pages themselves were checked by hand and with Playwright click checks during the build (for example: a
bridge step opens Explore with the right category, a dot-grid row opens the price history, a card fit matrix
row adds its category). Those click scripts were one-off and are not part of the repo yet; turning them into a
proper UI test is on the [roadmap](roadmap.md).

## Screenshots

The images in `docs/images/screenshots/` are made by `scripts/take_screenshots.py`. Start the app, then:

```bash
uv run --no-project --with playwright python scripts/take_screenshots.py
```

- `APP_URL` points it at another address (the default is http://localhost:8501).
- `CHROME_PATH` points it at a Chrome or Chromium binary if Playwright's own browser is not installed.
- `ONLY=07` retakes only the shots whose names start with `07`.

Streamlit scrolls inside the page, so a normal full-page screenshot only shows the top. The script measures
the page and grows the window to fit before each shot. Older screenshots from earlier designs are kept in
`docs/images/archive/` for the history of the project.

## Rebuilding the sample data

```bash
python3 scripts/generate_sample_data.py
```

The generator uses a fixed seed, so it writes byte-identical files every time. If you change it, run all four
tests again, and update the answer key if a planted problem moved.

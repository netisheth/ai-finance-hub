# 0021. Three views, one selection bar, and every click changes the selection

- Status: Accepted (Neti)
- Date: 2026-12-11
- Amends: [0001 Dashboard structure](0001-dashboard-structure.md) (the Overview page), [0004 User journey](0004-user-journey-and-no-duplication.md) (page order), [0018 Click rules](0018-click-rules.md) (drill charts no longer open other pages)
- Proposal: https://claude.ai/artifact/Jarq7ZGrmkTUwJjYZG4Rvx · mock-ups: https://claude.ai/artifact/RSkFWm1SMwXQusjnuAAfPZ

## Context
The dashboard had six pages that each answered part of the same question, and they did not feel
connected. Overview and Spending repeated the same category bars and card grid, filters lived in a
widget row that hid what was picked, and some clicks filtered while others opened a different page.

## Decision
- **Three places in the menu:**
  - **Home:** did this month go OK, and what should I do?
  - **Explore:** where did the money go, and who spent it?
  - **Bills and cards:** the existing Recurring and fees page, and Card rewards.
  - Recap and Transactions search sit under **Reports**.
- **Overview and Spending are retired.** Their visuals moved into Home and Explore. The old links
  `/overview`, `/spending` and `/home` still work and redirect.
- **One selection bar on every page:**
  - It reads as a sentence: "Looking at [period] [chips]", with a ✕ on each chip.
  - The Period, Member, Card and Category widgets moved into a **Filters** popover.
  - The bar also holds **Clear all** and the household switcher.
  - The selection now includes a merchant (`merchant=` in the URL) and a custom period
    (`from=` and `to=`, picked by brushing the time chart).
- **The click rule:** on Explore, every click changes the selection, and the transaction panel at the
  bottom is always the evidence. Clicking the picked value again clears it.
  - A month click or brush sets the period. Clicking the only picked month again resets it.
  - The first click on a category picks it. A second click opens its merchants **in place** (a drill),
    with an "All categories" button to go back.
  - A heatmap cell picks the card and member.
  - A dot on the strip plot highlights its row in the transaction panel.
- **Home is the one place a click leaves the page:** "Show me" on a to-do item or check, and a click on
  a bridge step, set the selection to that finding's rows and open Explore with them highlighted.

## Consequences
- `app/views/overview.py` and `app/views/spending.py` are deleted (kept in the 2026-12-11 backup).
- Every page reads the same selection, so moving between pages never loses it.
- The Sankey and spending calendar are not in Explore any more. The strip plot of every charge does
  the calendar's job of showing one-offs and same-day pairs.

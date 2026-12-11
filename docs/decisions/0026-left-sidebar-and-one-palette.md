# 0026. Filters in a left sidebar; one palette everywhere

Date: 2026-12-11
Status: Accepted (amends 0021 and 0025)

## Context
The selection bar above each page (ADR 0021) held the household and the "Looking at" chips, but the filters themselves were hidden in a popover. Neti asked to see the filters all the time and switch them easily, with each page starting straight with its content. Neti also asked for the same colours on every page.

## Decision
- **Page navigation stays in the top bar** (Home, Explore, Bills and cards, Reports). Neti, Dec 11: these are the main navigation, so they do not belong in the sidebar.
- **Left sidebar holds only the selection** (collapsible, 330px, open by default). From top to bottom:
  1. The **Household** picker.
  2. **Looking at**: the period, who and what, in plain words.
  3. **Clear all filters**, shown when any filter is set.
  4. **Filters** that are always visible: Period, Member, Card, Category and Merchant. Merchant is new as a widget; before, only a chart click could set it.
  5. The data date.

  The sidebar shows every pick. The one-row "+N" trick for multiselects now applies only in the main area.
- **One palette** (`ui.py`): navy ink, slate secondary text, cool greys, blue as the only accent, orange for "spent more" and teal for "spent less", amber for annual renewals and duplicates, and `CAT_COLORS` for categories. Cards use `CARD_COLORS` for lines and dots and `CARD_TINTS` (light versions of the same hues) for wide swimlane bars. The warm greys and older hues left over from earlier pages are mapped onto this palette in every view and in the Year in review.
- Page headers no longer repeat the data date; the sidebar shows it.

## Consequences
The selection is always visible and editable from any page, and pages get the full height for content. Charts lose about 300px of width when the sidebar is open, and the user can collapse it. Chart clicks, URLs and tests are unchanged.

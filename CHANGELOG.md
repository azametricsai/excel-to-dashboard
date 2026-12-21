# Changelog

## Unreleased (planned as 1.0.0)

First full version.

### Data and cleaning
- Readers for the three sample store exports: Mississauga `.xlsx` (title rows, text prices, TOTAL row), Oakville `.csv` (day/month dates, own column names, repeated lines) and Brampton hand-kept sheet (written dates, blank rows, returns in a notes column).
- Cleaning pipeline that counts every fix: one date format, prices as numbers, duplicates dropped, returns as negative quantities, product names matched to the catalog (exact, fuzzy, then known short forms).
- One tidy table (`store, order_id, date, product, category, quantity, unit_price, revenue`) and a clean CSV download, described in `docs/DATA.md`.
- Before/after examples: one real line per kind of fix per store, next to the row it became.
- Summary keeps the month on weekday rows and adds refunds by store, month and category, so every chart can follow a month range.
- A missing store export is named in a short message.

### Dashboard
- Monthly revenue by store, top products, weekday pattern, refunds and a cleaning panel.
- Store, category and from/to month filters; everything on the page follows them.
- Light and dark themes (follows the device first, remembers the switch).
- Keyboard and screen reader support: skip link, arrow keys on the revenue chart, charts that carry their numbers, a short spoken line when the totals change.
- Title, text and picture when the link is shared, and a tab icon.
- Phone layout with 44px controls and scrolling tables.

### Project
- Tests (pytest) and a GitHub Actions workflow that also checks the committed outputs still match the pipeline.
- `docs/POWER_BI_EXCEL.md`: the same model in Power Query/DAX and in Excel.
- README results on the sample data and a current screenshot.

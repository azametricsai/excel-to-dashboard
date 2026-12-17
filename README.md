# Excel to Dashboard

[![tests](https://github.com/azametricsai/excel-to-dashboard/actions/workflows/tests.yml/badge.svg)](https://github.com/azametricsai/excel-to-dashboard/actions/workflows/tests.yml)

Three stores. Three spreadsheets that don't agree on what a date looks like. One clean table and a dashboard the owner can open on a phone.

**[Open the live dashboard →](https://azametricsai.github.io/excel-to-dashboard/)**

![Sales dashboard built from three cleaned store exports](docs/screenshot.png)

> Maple & Pine Home Goods is a made-up business. Every name and number in this repo is sample data, made by `scripts/make_sample_data.py`.

## The problem

Most small retailers don't have a data problem, they have a spreadsheet problem. Each location exports sales its own way, and someone spends Monday morning copying them into one file:

| Store | Export | What's wrong with it |
|---|---|---|
| Mississauga | `.xlsx` from the main POS | title rows above the header, prices stored as text (`$1,234.50`), a TOTAL row at the bottom |
| Oakville | `.csv` from a different till | day/month dates, its own column names, misspelled products (`soy candel cedar`), lines written twice |
| Brampton | hand-kept sheet | dates like `Jan 01 2025`, blank rows, returns marked in a notes column instead of as negative quantities |

Add those up by hand and the totals are wrong before anyone notices.

## What this does

1. **Reads each file the way it actually is.** One small reader per store, no manual reformatting.
2. **Fixes the mess and counts every fix.** Dates in one format, prices as numbers, duplicates dropped, returns turned into negative sales, product spellings matched back to the catalog (exact match first, then fuzzy, then known short forms).
3. **Writes one tidy table**: `store, order_id, date, product, category, quantity, unit_price, revenue`.
4. **Builds a summary for the dashboard**: monthly revenue by store, top products, weekday pattern, a panel that counts what the cleaning changed, and a **Before and after** section that puts real lines from each export next to the row they became (the changed value is highlighted; dropped lines are marked), so nobody has to trust a black box. Store, category and a from/to month range narrow the charts and totals, refunds included.

The page works without a mouse: a skip link, arrow keys on the revenue chart, charts that read out their numbers to screen readers, and a short spoken line when a filter changes the totals. It follows the device's light or dark setting, and the controls are sized for thumbs on a phone.

For the sample data that is 18,526 rows read, 19 blank rows and 40 duplicates removed, 2,402 product names fixed and 531 returns kept, ending with 18,467 clean rows.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python scripts/make_sample_data.py      # optional: regenerate data/raw/
PYTHONPATH=src python -m excel_to_dashboard
pytest
```

The same tests run on every push (`.github/workflows/tests.yml`), along with a check that the committed clean table and dashboard data still match what the pipeline produces.

Then open `docs/index.html` through any local web server (for example `python -m http.server -d docs`).

Outputs:

- `data/clean/sales.csv` – every line from every store, cleaned
- `data/clean/cleaning_report.json` – what changed, store by store
- `docs/data.json` – the summary the dashboard reads
- `docs/downloads/sales_clean_sample.csv` – the same clean table, behind the dashboard's **Download clean CSV** button

Every column, its type and its rules are described in the [data dictionary](docs/DATA.md).

## Project layout

```
data/raw/                 the three store exports (sample)
data/clean/               cleaned table and cleaning report
src/excel_to_dashboard/   clean.py (readers and fixes), summarize.py, __main__.py
docs/                     the dashboard (plain HTML, CSS and JavaScript, no build step)
scripts/                  sample data generator
tests/                    pytest checks for matching, duplicates, returns, totals and the before/after examples
```

## Using this with your own files

The readers in `clean.py` are short on purpose. Pointing this at a real business usually means writing one reader per export and filling in the product catalog; the matching, checks and dashboard stay the same. The same cleaned table can feed Power BI, Excel or Looker Studio instead of the HTML page; [POWER_BI_EXCEL.md](docs/POWER_BI_EXCEL.md) has a ready Power Query and the measures that match the dashboard.

---

Built by [Azametrics AI](https://azametricsai.com/?utm_source=github&utm_medium=readme&utm_campaign=excel-to-dashboard), Mississauga, Ontario. If your team rebuilds the same report every week, we can help: [book a free 30-minute call](https://calendly.com/azametricsai/30min).

Code released under the [MIT License](LICENSE).

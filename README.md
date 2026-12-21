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

## Results on the sample data

From the cleaning:

| Store | Rows read | Removed | Names fixed | Returns kept | Clean rows |
|---|---:|---:|---:|---:|---:|
| Mississauga | 7,418 | 0 | 0 | 212 | 7,418 |
| Oakville | 6,147 | 40 duplicates | 1,307 | 186 | 6,107 |
| Brampton | 4,961 | 19 blank rows | 1,095 | 133 | 4,942 |
| **All** | **18,526** | **59** | **2,402** | **531** | **18,467** |

Every product name ends up matched to the catalog (none left over), 11,049 dates are put in one format and 13,525 prices are turned from text into numbers.

What the clean table then shows for 2025 (made-up numbers, but the kind of answer the owner was after):

- **$1.07M net revenue** after $20.7K of refunds (1.9% of gross sales). Mississauga brings in 41%, Oakville 33%, Brampton 27%.
- **The year is back-loaded.** November and December together are 27% of the year; December alone ($165K) is more than double January ($69K). Stock and staff plans should follow that, not an even monthly split.
- **Weekends carry the stores.** Saturday ($189K) and Sunday ($195K) each take over 30% more than the best weekday (Monday, $143K).
- **Kitchen is the biggest category** ($391K), ahead of Textiles ($335K); the Linen Throw Blanket is the top single product ($179K).

Before this, Oakville's 40 lines written twice would have been counted twice, Brampton's returns would have shown up as sales, and 2,402 misspelt names would have split one product into several rows in any pivot table.

The dashboard answers the follow-up questions on its own: pick a store, a category or a few months and every total, chart and the refund figure follow. 15 tests check the cleaning, the duplicate and return handling, that the splits add back up to the totals, and the before/after examples.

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

# Data dictionary: clean sales table

`data/clean/sales.csv` (also served at [`docs/downloads/sales_clean_sample.csv`](downloads/sales_clean_sample.csv) for the dashboard's download button) is the single table the pipeline produces from the three store exports. All of it is sample data for a made-up business.

- **Grain:** one row per product line on a receipt. A receipt with three different products is three rows.
- **Rows:** 18,467 for the sample year (1 Jan to 31 Dec 2025).
- **Encoding:** UTF-8, comma separated, header row, no index column, `.` as decimal separator.
- **Sort order:** `date`, then `store`, then `order_id`.
- **Currency:** Canadian dollars, before tax.

## Columns

| Column | Type | Example | Meaning and rules |
|---|---|---|---|
| `store` | text | `Oakville` | Store the sale came from. One of `Mississauga`, `Oakville`, `Brampton`. Taken from which export the row was read from, not from the file contents. |
| `order_id` | text | `OAK-0201-004` | Receipt number as the till printed it. Prefix is the store (`MIS`, `OAK`, `BRA`), then month and day, then a running number. Several rows share an `order_id` when a receipt has more than one product. Because of the store prefix, the same number never appears in two stores. |
| `date` | date (`YYYY-MM-DD`) | `2025-02-01` | Sale date. Oakville's day/month dates and Brampton's `Jan 01 2025` style are converted to ISO. |
| `product` | text | `Soy Candle - Cedar` | Catalog name. Till spellings are matched back to the catalog (exact, then fuzzy, then known short forms); rows that match nothing are dropped and listed in `cleaning_report.json` under `unmatched_products`. |
| `category` | text | `Candles` | From the catalog: `Candles`, `Textiles`, `Kitchen` or `Decor`. Never blank. |
| `quantity` | whole number | `2` | Units sold. **Negative for a return** (Brampton marks returns in a notes column; those become `-1`, `-2`…). Never zero. |
| `unit_price` | number, 2 decimals | `25.20` | Price per unit in CAD. Text such as `$1,234.50` becomes `1234.5`. For Oakville, which only exports line totals, this is total ÷ quantity, rounded to the cent. |
| `revenue` | number, 2 decimals | `50.40` | `quantity × unit_price`, rounded to the cent. Negative for returns, so summing the column gives net revenue. |

## What was removed before this table

Counts are in `data/clean/cleaning_report.json` and on the dashboard's "What the cleaning fixed" panel.

| Removed | Why |
|---|---|
| Title rows and the TOTAL row (Mississauga) | Not sales lines. |
| Blank rows (Brampton) | Empty lines in a hand-kept sheet. |
| Duplicate lines (Oakville) | Same receipt, product, quantity and price twice: an export glitch, not a second sale. |

## Useful totals

| Measure | How to get it |
|---|---|
| Net revenue | sum of `revenue` |
| Gross sales | sum of `revenue` where `quantity > 0` |
| Refunds | minus the sum of `revenue` where `quantity < 0` |
| Orders | count of distinct `order_id` where `quantity > 0` |
| Average order value | net revenue ÷ orders |

Sample year, for checking a rebuild: net revenue $1,070,305.30, gross sales $1,090,974.99, refunds $20,669.69, 10,950 orders.

Loading this table into Power BI or Excel is covered in [POWER_BI_EXCEL.md](POWER_BI_EXCEL.md).

## Sample data note

Maple & Pine Home Goods does not exist. The raw files are produced by `scripts/make_sample_data.py` with a fixed seed, so the numbers above stay the same on every run. Prices rise 5% from September in the sample, which is why each product has two unit prices.

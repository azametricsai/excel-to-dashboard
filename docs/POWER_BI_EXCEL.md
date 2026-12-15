# Using the clean table in Power BI or Excel

The HTML dashboard is one way to look at the data. Most teams already have Power BI or Excel, and the clean table drops straight into either. The steps below use the public sample file; for your own data, point them at your `data/clean/sales.csv` instead.

Sample file URL:

```
https://azametricsai.github.io/excel-to-dashboard/downloads/sales_clean_sample.csv
```

Column types and rules are in the [data dictionary](DATA.md).

## Power BI Desktop

1. **Home → Get data → Web**, paste the URL above (or **Text/CSV** for a local file).
2. In the preview choose **Transform Data**, then open **Advanced Editor** and replace the query with the one below. It sets every column type explicitly, so nothing depends on your computer's regional settings (decimal comma, day/month dates).
3. Rename the query to `Sales` and **Close & Apply**.

```powerquery
let
    Source = Csv.Document(
        Web.Contents("https://azametricsai.github.io/excel-to-dashboard/downloads/sales_clean_sample.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(
        Headers,
        {
            {"store", type text}, {"order_id", type text}, {"date", type date},
            {"product", type text}, {"category", type text},
            {"quantity", Int64.Type}, {"unit_price", Currency.Type}, {"revenue", Currency.Type}
        },
        "en-US"
    )
in
    Typed
```

For a local file, swap `Web.Contents("…")` for `File.Contents("C:\path\to\sales.csv")`.

### Measures

Create these with **New measure** on the `Sales` table. They reproduce the four cards at the top of the HTML dashboard.

```dax
Net Revenue = SUM ( Sales[revenue] )

Gross Sales = CALCULATE ( SUM ( Sales[revenue] ), Sales[quantity] > 0 )

Refunds = - CALCULATE ( SUM ( Sales[revenue] ), Sales[quantity] < 0 )

Orders = CALCULATE ( DISTINCTCOUNT ( Sales[order_id] ), Sales[quantity] > 0 )

Average Order = DIVIDE ( [Net Revenue], [Orders] )
```

Returns are already negative rows, so `Net Revenue` is a plain sum; there is no separate refunds table to join.

### A date table

Month and weekday visuals work best with a date table marked as such:

```dax
Calendar =
ADDCOLUMNS (
    CALENDAR ( MIN ( Sales[date] ), MAX ( Sales[date] ) ),
    "Month", FORMAT ( [Date], "yyyy-mm" ),
    "Month name", FORMAT ( [Date], "mmm" ),
    "Weekday", FORMAT ( [Date], "ddd" ),
    "Weekday no", WEEKDAY ( [Date], 2 )
)
```

Relate `Calendar[Date]` to `Sales[date]` (one to many), then **Mark as date table**. Sort `Month name` by `Month` and `Weekday` by `Weekday no`.

## Excel (Microsoft 365 or 2016 and later)

1. **Data → Get Data → From Other Sources → From Web**, paste the URL (or **From Text/CSV** for a local file).
2. Choose **Transform Data**. If dates or prices look wrong, open **Advanced Editor** and use the same query as Power BI above; Power Query is the same engine in both.
3. **Close & Load To… → Table**, and tick **Add this data to the Data Model** if you want order counts.

Simple totals then work straight off the table:

```
Net revenue, Oakville:     =SUMIFS(Sales[revenue], Sales[store], "Oakville")
Refunds, all stores:       =-SUMIFS(Sales[revenue], Sales[quantity], "<0")
Lines in March:            =COUNTIFS(Sales[date], ">="&DATE(2025,3,1), Sales[date], "<"&DATE(2025,4,1))
```

For orders, insert a **PivotTable from the Data Model**, put `order_id` in Values and set it to **Distinct Count**, with a filter on `quantity` greater than 0.

**Refresh:** when the CSV is rebuilt, **Data → Refresh All** picks up the new rows. Nothing has to be copied or pasted.

## Checking the numbers match

With the sample file, all three tools should agree:

| Measure | Value |
|---|---|
| Net revenue | $1,070,305.30 |
| Gross sales | $1,090,974.99 |
| Refunds | $20,669.69 |
| Orders | 10,950 |

If one of these is off, the usual cause is a column loaded as text, often `revenue` read with the wrong decimal separator. Setting the types with `"en-US"` as in the query above fixes it.

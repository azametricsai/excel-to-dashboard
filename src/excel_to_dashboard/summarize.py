"""Turn the clean table into the small JSON file the dashboard reads."""
from __future__ import annotations

import pandas as pd


def summarize(df: pd.DataFrame, report: dict, examples: list[dict] | None = None) -> dict:
    df = df.copy()
    df["month"] = df["date"].dt.strftime("%Y-%m")
    sales = df[df["quantity"] > 0]
    returns = df[df["quantity"] < 0]

    # one row per store / month / category / product keeps the file small but
    # still lets the page filter by store and category without the raw lines
    cube = (
        df.groupby(["store", "month", "category", "product"], as_index=False)
        .agg(revenue=("revenue", "sum"), units=("quantity", "sum"))
    )
    orders = (
        sales.groupby(["store", "month"], as_index=False)
        .agg(orders=("order_id", "nunique"))
    )
    weekday = (
        sales.assign(dow=sales["date"].dt.dayofweek)
        .groupby(["store", "dow"], as_index=False)
        .agg(revenue=("revenue", "sum"))
    )

    return {
        "business": "Maple & Pine Home Goods (sample data)",
        "period": [df["date"].min().strftime("%Y-%m-%d"), df["date"].max().strftime("%Y-%m-%d")],
        "stores": sorted(df["store"].unique().tolist()),
        "categories": sorted(df["category"].unique().tolist()),
        "cube": cube.round({"revenue": 2}).to_dict(orient="records"),
        "orders": orders.to_dict(orient="records"),
        "weekday": weekday.round({"revenue": 2}).to_dict(orient="records"),
        "totals": {
            "revenue": round(float(df["revenue"].sum()), 2),
            "gross_sales": round(float(sales["revenue"].sum()), 2),
            "refunds": round(float(-returns["revenue"].sum()), 2),
            "lines": int(len(df)),
        },
        "cleaning": report,
        # raw line -> clean row pairs; "after" is null when the line was dropped
        "examples": examples or [],
    }

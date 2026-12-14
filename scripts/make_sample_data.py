"""Generate the sample store exports in data/raw/.

The business ("Maple & Pine Home Goods") and every number in these files are
made up. The point is to reproduce the kind of mess that real exports have:
three stores, three different tools, three different ideas of what a date or a
price looks like.

    python scripts/make_sample_data.py
"""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

# name, category, base price (CAD)
PRODUCTS = [
    ("Soy Candle - Cedar", "Candles", 24.00),
    ("Soy Candle - Lavender", "Candles", 24.00),
    ("Beeswax Taper Set", "Candles", 18.50),
    ("Linen Throw Blanket", "Textiles", 89.00),
    ("Waffle Bath Towel", "Textiles", 34.00),
    ("Wool Cushion Cover", "Textiles", 42.00),
    ("Stoneware Mug", "Kitchen", 19.00),
    ("Maple Serving Board", "Kitchen", 58.00),
    ("Ceramic Pour-Over", "Kitchen", 46.00),
    ("Cast Iron Skillet", "Kitchen", 72.00),
    ("Woven Storage Basket", "Decor", 38.00),
    ("Brass Picture Frame", "Decor", 29.00),
    ("Dried Flower Bundle", "Decor", 22.00),
    ("Pine Shelf Bracket", "Decor", 15.00),
]

# How each store's till spells some products. This is the part people fix by hand.
MISSPELL = {
    "oakville": {
        "Soy Candle - Cedar": "soy candel cedar",
        "Ceramic Pour-Over": "Ceramic Pour Over",
        "Waffle Bath Towel": "WAFFLE BATH TOWEL",
    },
    "brampton": {
        "Linen Throw Blanket": "Linen Throw",
        "Stoneware Mug": "stoneware mug ",
        "Maple Serving Board": "Maple Serving Brd",
    },
}

STORES = {
    "mississauga": 1.25,  # flagship, busiest
    "oakville": 1.0,
    "brampton": 0.85,
}

# Seasonality by month (holiday peak, quiet February).
SEASON = [0.8, 0.65, 0.85, 0.9, 1.0, 0.95, 0.9, 0.95, 1.0, 1.1, 1.35, 1.8]


def daily_lines(rng: random.Random, store: str, day: date):
    """Yield (order_id, product, qty, unit_price) for one store on one day."""
    weekend = 1.4 if day.weekday() >= 5 else 1.0
    n_orders = max(0, int(rng.gauss(9, 3) * STORES[store] * SEASON[day.month - 1] * weekend))
    for i in range(n_orders):
        order_id = f"{store[:3].upper()}-{day:%m%d}-{i + 1:03d}"
        # a till puts each product on a receipt once, with a quantity
        for name, _cat, price in rng.sample(PRODUCTS, rng.choice([1, 1, 1, 2, 2, 3])):
            qty = rng.choice([1, 1, 1, 1, 2, 2, 3])
            # a few percent of lines are returns
            if rng.random() < 0.03:
                qty = -1
            # small price changes through the year
            unit = round(price * (1.05 if day.month >= 9 else 1.0), 2)
            yield order_id, name, qty, unit


def write_mississauga(rng: random.Random, days):
    """Excel export from the main store: clean-ish, ISO dates, prices as text with $."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Sales"
    ws.append(["Maple & Pine Home Goods - Mississauga - sales export (SAMPLE DATA)"])
    ws.append([])
    ws.append(["Order ID", "Date", "Product", "Quantity", "Unit Price", "Line Total"])
    for d in days:
        for oid, name, qty, unit in daily_lines(rng, "mississauga", d):
            ws.append([oid, d.isoformat(), name, qty, f"${unit:,.2f}", f"${unit * qty:,.2f}"])
    ws.append([])
    ws.append(["", "", "TOTAL", "", "", "=SUM(F4:F99999)"])
    wb.save(RAW / "mississauga_sales_2025.xlsx")


def write_oakville(rng: random.Random, days):
    """CSV from a different POS: day/month dates, different headers, typos, duplicates."""
    rows = []
    for d in days:
        for oid, name, qty, unit in daily_lines(rng, "oakville", d):
            item = MISSPELL["oakville"].get(name, name)
            rows.append([d.strftime("%d/%m/%Y"), oid, item, qty, f"{unit * qty:.2f}"])
    # the export tool sometimes writes the same line twice
    for _ in range(40):
        rows.insert(rng.randrange(len(rows)), list(rng.choice(rows)))
    with open(RAW / "oakville_export.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Txn Date", "Receipt #", "Item", "Qty", "Total (CAD)"])
        w.writerows(rows)


def write_brampton(rng: random.Random, days):
    """Hand-kept spreadsheet: text dates, blank rows, a notes column, mixed spacing."""
    with open(RAW / "brampton_sales.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "order", "product name", "units", "price each", "notes"])
        for d in days:
            lines = list(daily_lines(rng, "brampton", d))
            for oid, name, qty, unit in lines:
                item = MISSPELL["brampton"].get(name, name)
                note = "return" if qty < 0 else ""
                w.writerow([d.strftime("%b %d %Y"), oid, item, abs(qty) if note else qty, unit, note])
            if lines and rng.random() < 0.08:
                w.writerow(["", "", "", "", "", ""])


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    days = [date(2025, 1, 1) + timedelta(n) for n in range(365)]
    write_mississauga(random.Random(11), days)
    write_oakville(random.Random(23), days)
    write_brampton(random.Random(37), days)
    for p in sorted(RAW.iterdir()):
        print(f"{p.name:32s} {p.stat().st_size / 1024:8.1f} KB")


if __name__ == "__main__":
    main()

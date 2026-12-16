"""Read each store's export, fix it, and return one tidy table.

Every reader returns the same columns:

    store, order_id, date, product, category, quantity, unit_price, revenue

and every fix is counted in a CleaningReport, so the dashboard can show
exactly what changed between the raw files and the numbers on screen.
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

COLUMNS = ["store", "order_id", "date", "product", "category", "quantity", "unit_price", "revenue"]

# The product list the business actually sells. Anything a till spells
# differently is matched back to one of these names.
CATALOG = {
    "Soy Candle - Cedar": "Candles",
    "Soy Candle - Lavender": "Candles",
    "Beeswax Taper Set": "Candles",
    "Linen Throw Blanket": "Textiles",
    "Waffle Bath Towel": "Textiles",
    "Wool Cushion Cover": "Textiles",
    "Stoneware Mug": "Kitchen",
    "Maple Serving Board": "Kitchen",
    "Ceramic Pour-Over": "Kitchen",
    "Cast Iron Skillet": "Kitchen",
    "Woven Storage Basket": "Decor",
    "Brass Picture Frame": "Decor",
    "Dried Flower Bundle": "Decor",
    "Pine Shelf Bracket": "Decor",
}


@dataclass
class CleaningReport:
    rows_read: int = 0
    blank_rows: int = 0
    duplicates: int = 0
    names_fixed: int = 0
    dates_parsed: int = 0
    prices_parsed: int = 0
    returns: int = 0
    unmatched: list[str] = field(default_factory=list)
    by_store: dict[str, dict] = field(default_factory=dict)
    renamed: dict[str, str] = field(default_factory=dict)
    # a few raw lines next to what they became, for the before/after table
    examples: list[dict] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "rows_read": self.rows_read,
            "blank_rows_removed": self.blank_rows,
            "duplicates_removed": self.duplicates,
            "product_names_fixed": self.names_fixed,
            "dates_standardized": self.dates_parsed,
            "prices_converted": self.prices_parsed,
            "returns_found": self.returns,
            "unmatched_products": sorted(set(self.unmatched)),
            "renamed_products": dict(sorted(self.renamed.items())),
            "by_store": self.by_store,
        }


def _key(name: str) -> str:
    """Lower case, letters and digits only: 'Ceramic Pour Over' -> 'ceramicpourover'."""
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


_CATALOG_KEYS = {_key(n): n for n in CATALOG}


def match_product(raw: str) -> str | None:
    """Map a till's spelling onto the catalog name, or None if nothing is close."""
    k = _key(raw)
    if k in _CATALOG_KEYS:
        return _CATALOG_KEYS[k]
    best = difflib.get_close_matches(k, _CATALOG_KEYS.keys(), n=1, cutoff=0.75)
    if best:
        return _CATALOG_KEYS[best[0]]
    # short forms such as "Linen Throw" for "Linen Throw Blanket"
    starts = [n for kk, n in _CATALOG_KEYS.items() if kk.startswith(k) and len(k) >= 8]
    return starts[0] if len(starts) == 1 else None


def money(value) -> float:
    """'$1,234.50', '1234.5', 1234.5 -> 1234.5"""
    if isinstance(value, (int, float)):
        return float(value)
    return float(str(value).replace("$", "").replace(",", "").strip())


def _as_text(value) -> str:
    """How a value looked in the file: blanks stay blank, 2.0 shows as 2."""
    if pd.isna(value):
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def raw_lines(df: pd.DataFrame) -> list[dict]:
    """Each row as it was in the export, column name -> text."""
    return [{c: _as_text(v) for c, v in row.items()} for row in df.to_dict(orient="records")]


def read_mississauga(path: Path) -> pd.DataFrame:
    df = pd.read_excel(path, header=2, dtype={"Order ID": str})
    df = df[df["Order ID"].notna() & df["Order ID"].str.match(r"^[A-Z]{3}-")]
    return pd.DataFrame({
        "store": "Mississauga",
        "order_id": df["Order ID"],
        "date": pd.to_datetime(df["Date"], format="%Y-%m-%d"),
        "product_raw": df["Product"],
        "quantity": df["Quantity"].astype(int),
        "unit_price": df["Unit Price"].map(money),
        "_price_was_text": True,
        "_raw": raw_lines(df),
    })


def read_oakville(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str)
    qty = df["Qty"].astype(int)
    total = df["Total (CAD)"].map(money)
    return pd.DataFrame({
        "store": "Oakville",
        "order_id": df["Receipt #"],
        "date": pd.to_datetime(df["Txn Date"], format="%d/%m/%Y"),
        "product_raw": df["Item"],
        "quantity": qty,
        "unit_price": (total / qty).round(2),
        "_price_was_text": True,
        "_raw": raw_lines(df),
    })


def read_brampton(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    qty = df["units"].replace("", "0").astype(int)
    qty = qty.where(df["notes"].str.strip().str.lower() != "return", -qty)
    return pd.DataFrame({
        "store": "Brampton",
        "order_id": df["order"],
        "date": pd.to_datetime(df["date"], format="%b %d %Y", errors="coerce"),
        "product_raw": df["product name"],
        "quantity": qty,
        "unit_price": pd.to_numeric(df["price each"], errors="coerce"),
        "_price_was_text": False,
        "_blank": (df[["date", "order", "product name"]] == "").all(axis=1),
        "_raw": raw_lines(df),
    })


READERS = {
    "mississauga_sales_2025.xlsx": read_mississauga,
    "oakville_export.csv": read_oakville,
    "brampton_sales.csv": read_brampton,
}


def _pick(df: pd.DataFrame, mask: pd.Series, store: str, fix: str, picked: list) -> None:
    """Remember the first line that shows this fix (one example per fix per store)."""
    hits = df.index[mask.reindex(df.index, fill_value=False)]
    if len(hits):
        picked.append({"store": store, "fix": fix, "src": f"{store}:{hits[0]}",
                       "before": df.at[hits[0], "_raw"]})


def clean(raw_dir: Path) -> tuple[pd.DataFrame, CleaningReport]:
    report = CleaningReport()
    frames = []
    picked: list[dict] = []
    for filename, reader in READERS.items():
        df = reader(raw_dir / filename)
        store = df["store"].iloc[0]
        df["_src"] = [f"{store}:{i}" for i in df.index]
        stats = {"rows_read": len(df)}
        report.rows_read += len(df)

        if "_blank" in df:
            blank = df["_blank"]
            stats["blank_rows"] = int(blank.sum())
            report.blank_rows += int(blank.sum())
            _pick(df, blank, store, "Blank row removed", picked)
            df = df[~blank]

        # A receipt lists each product once, so the same product twice on one
        # receipt is an export glitch, not a second sale.
        dup = df.duplicated(subset=["order_id", "product_raw", "quantity", "unit_price"], keep="first")
        stats["duplicates"] = int(dup.sum())
        report.duplicates += int(dup.sum())
        _pick(df, dup, store, "Repeated receipt line removed", picked)
        df = df[~dup]

        matched = df["product_raw"].map(match_product)
        changed = matched.notna() & (matched != df["product_raw"])
        for raw, fixed in zip(df.loc[changed, "product_raw"], matched[changed]):
            report.renamed[str(raw).strip()] = fixed
        stats["names_fixed"] = int(changed.sum())
        report.names_fixed += int(changed.sum())
        _pick(df, changed, store, "Product name matched to the catalog", picked)
        if store == "Mississauga":
            _pick(df, df["quantity"] > 0, store, "Price text with a \"$\" sign read as a number", picked)
        if store == "Oakville":
            _pick(df, df["date"].dt.day > 12, store,
                  "Day/month date read the right way round", picked)
        report.unmatched += list(df.loc[matched.isna(), "product_raw"].astype(str))

        report.dates_parsed += len(df) if store != "Mississauga" else 0
        report.prices_parsed += int(df["_price_was_text"].sum())
        df = df.assign(product=matched).dropna(subset=["product", "date", "unit_price"])

        if store == "Brampton":
            _pick(df, df["quantity"] < 0, store, "\"return\" note turned into a negative quantity", picked)
        stats["returns"] = int((df["quantity"] < 0).sum())
        report.returns += stats["returns"]
        stats["rows_kept"] = len(df)
        report.by_store[store] = stats
        frames.append(df)

    out = pd.concat(frames, ignore_index=True)
    out["category"] = out["product"].map(CATALOG)
    out["revenue"] = (out["quantity"] * out["unit_price"]).round(2)

    after = out.set_index("_src")
    for ex in picked:
        src = ex.pop("src")
        if src in after.index:
            row = after.loc[src, COLUMNS]
            ex["after"] = {c: (row[c].strftime("%Y-%m-%d") if c == "date" else row[c].item() if hasattr(row[c], "item") else row[c])
                           for c in COLUMNS}
        else:
            ex["after"] = None  # the line was dropped
        report.examples.append(ex)

    out = out[COLUMNS].sort_values(["date", "store", "order_id"]).reset_index(drop=True)
    return out, report

"""python -m excel_to_dashboard [raw_dir]

Reads the store exports, writes:
  data/clean/sales.csv          one tidy table, every line from every store
  data/clean/cleaning_report.json   what was fixed, store by store
  docs/data.json                summary the dashboard loads
  docs/downloads/sales_clean_sample.csv   copy of the clean table, linked from the dashboard
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .clean import READERS, clean
from .summarize import summarize

ROOT = Path(__file__).resolve().parents[2]


def main(argv: list[str]) -> int:
    raw = Path(argv[1]) if len(argv) > 1 else ROOT / "data" / "raw"
    missing = [name for name in READERS if not (raw / name).is_file()]
    if missing:
        print(f"can't find {', '.join(missing)} in {raw}", file=sys.stderr)
        print("each store's export is expected under that name, see READERS in clean.py", file=sys.stderr)
        return 1
    out = ROOT / "data" / "clean"
    out.mkdir(parents=True, exist_ok=True)

    df, report = clean(raw)
    df.to_csv(out / "sales.csv", index=False, date_format="%Y-%m-%d")
    rep = report.as_dict()
    (out / "cleaning_report.json").write_text(json.dumps(rep, indent=2) + "\n")
    (ROOT / "docs" / "data.json").write_text(json.dumps(summarize(df, rep, report.examples), separators=(",", ":")))
    downloads = ROOT / "docs" / "downloads"
    downloads.mkdir(exist_ok=True)
    df.to_csv(downloads / "sales_clean_sample.csv", index=False, date_format="%Y-%m-%d")

    print(f"read {rep['rows_read']:,} rows from {len(rep['by_store'])} files")
    print(f"  removed {rep['blank_rows_removed']} blank rows and {rep['duplicates_removed']} duplicates")
    print(f"  fixed {rep['product_names_fixed']:,} product names, {rep['dates_standardized']:,} dates")
    print(f"wrote {len(df):,} clean rows -> data/clean/sales.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

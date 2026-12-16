from pathlib import Path

import pytest

from excel_to_dashboard.clean import CATALOG, clean, match_product, money

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("soy candel cedar", "Soy Candle - Cedar"),
        ("WAFFLE BATH TOWEL", "Waffle Bath Towel"),
        ("Ceramic Pour Over", "Ceramic Pour-Over"),
        ("Linen Throw", "Linen Throw Blanket"),
        ("stoneware mug ", "Stoneware Mug"),
        ("Maple Serving Brd", "Maple Serving Board"),
        ("Gift card", None),
    ],
)
def test_match_product(raw, expected):
    assert match_product(raw) == expected


def test_money():
    assert money("$1,234.50") == 1234.5
    assert money(" 19.00 ") == 19.0
    assert money(42) == 42.0


@pytest.fixture(scope="module")
def result():
    return clean(RAW)


def test_one_tidy_table(result):
    df, _ = result
    assert list(df.columns) == ["store", "order_id", "date", "product", "category", "quantity", "unit_price", "revenue"]
    assert set(df["store"]) == {"Mississauga", "Oakville", "Brampton"}
    assert set(df["product"]) <= set(CATALOG)
    assert df["category"].notna().all()
    assert df["date"].between("2025-01-01", "2025-12-31").all()


def test_no_duplicate_receipt_lines(result):
    df, report = result
    assert not df.duplicated(subset=["store", "order_id", "product"]).any()
    assert report.duplicates == 40  # the sample generator plants exactly 40 copies


def test_returns_are_negative(result):
    df, report = result
    assert (df["quantity"] != 0).all()
    assert report.returns == int((df["quantity"] < 0).sum()) > 0
    assert (df.loc[df["quantity"] < 0, "revenue"] < 0).all()


def test_report_adds_up(result):
    df, report = result
    kept = sum(s["rows_kept"] for s in report.by_store.values())
    assert kept == len(df)
    assert report.rows_read == kept + report.blank_rows + report.duplicates


def test_before_after_examples(result):
    _, report = result
    fixes = {(e["store"], e["fix"]) for e in report.examples}
    assert len(fixes) == len(report.examples)  # one example per fix per store
    assert {e["store"] for e in report.examples} == {"Mississauga", "Oakville", "Brampton"}
    for e in report.examples:
        assert e["before"]
        if e["after"] is None:
            assert "removed" in e["fix"]
        else:
            assert e["after"]["product"] in CATALOG


def test_summary_splits_add_back_to_totals(result):
    from excel_to_dashboard.summarize import summarize

    df, report = result
    s = summarize(df, report.as_dict(), report.examples)
    months = {r["month"] for r in s["cube"]}
    assert {r["month"] for r in s["weekday"]} <= months
    assert sum(r["revenue"] for r in s["weekday"]) == pytest.approx(s["totals"]["gross_sales"], abs=1)
    assert sum(r["gross"] for r in s["refunds"]) == pytest.approx(s["totals"]["gross_sales"], abs=1)
    assert sum(r["refunds"] for r in s["refunds"]) == pytest.approx(s["totals"]["refunds"], abs=1)

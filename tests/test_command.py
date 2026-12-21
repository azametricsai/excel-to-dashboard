from pathlib import Path

from excel_to_dashboard.__main__ import main

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def test_names_the_missing_export_and_stops(tmp_path, capsys):
    (tmp_path / "oakville_export.csv").write_bytes((RAW / "oakville_export.csv").read_bytes())
    assert main(["excel_to_dashboard", str(tmp_path)]) == 1
    err = capsys.readouterr().err
    assert "mississauga_sales_2025.xlsx, brampton_sales.csv" in err
    assert "oakville_export.csv" not in err

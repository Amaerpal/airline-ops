from datetime import date

from airline_ops.synthetic import generate


def test_deterministic(tmp_path):
    a = generate(str(tmp_path / "a"), date(2026, 1, 1), 10, seed=7)
    b = generate(str(tmp_path / "b"), date(2026, 1, 1), 10, seed=7)
    assert (a[0]).read_bytes() == (b[0]).read_bytes()


def test_edge_cases_present(tmp_path):
    import csv

    (path,) = generate(str(tmp_path), date(2026, 1, 1), 31, seed=42)
    rows = list(csv.DictReader(path.open()))
    assert rows
    assert any(r["Cancelled"] == "1.0" for r in rows)
    assert any(r["Diverted"] == "1.0" for r in rows)
    operated = [r for r in rows if r["Cancelled"] != "1.0" and r["Diverted"] != "1.0"]
    assert any(r["ArrDelayMinutes"] == "" for r in operated)


def test_cancelled_rows_have_no_actual_times(tmp_path):
    import csv

    (path,) = generate(str(tmp_path), date(2026, 1, 1), 31, seed=42)
    rows = list(csv.DictReader(path.open()))
    for r in rows:
        if r["Cancelled"] == "1.0":
            assert r["DepTime"] == "" and r["ArrTime"] == ""
            assert r["CancellationCode"] in {"A", "B", "C", "D"}

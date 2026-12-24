from datetime import date

from vlrt_pe_history import summarize_pe_history


def test_five_year_pe_uses_last_observed_multiple_per_month_and_keeps_coverage():
    values = [[f"{year}-{month:02d}-10", 20] for year in range(2022, 2027) for month in range(1, 13)]
    values.extend([["2026-12-20", 10], ["2026-12-25", 5], ["2026-12-21", None]])
    record = {"financialType": "consolidated", "chart": {"datasets": [
        {"metric": "Median PE", "values": [["2026-12-24", 99]]},
        {"metric": "Price to Earning", "values": list(reversed(values))},
    ]}}
    summary = summarize_pe_history(record, date(2026, 12, 24))

    assert summary["count"] == 60
    assert summary["cheapness"] == 99.17
    assert summary["latestPe"] == 10
    assert summary["latestOn"] == "2026-12-20"


def test_five_year_pe_withholds_short_or_standalone_history():
    values = [[f"2026-{month:02d}-01", 20] for month in range(1, 13)]
    record = {"financialType": "consolidated", "chart": {"datasets": [
        {"metric": "Price to Earning", "values": values},
    ]}}
    summary = summarize_pe_history(record, date(2026, 12, 24))

    assert summary["count"] == 12 and summary["cheapness"] is None
    assert summarize_pe_history({**record, "financialType": "standalone"}, date(2026, 12, 24))["count"] == 0

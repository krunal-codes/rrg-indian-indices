"""Read-only local input inventory; does not download, fill or alter market data."""
from __future__ import annotations

import csv
import gzip
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def inventory() -> dict:
    result = {"generated_at": datetime.now(timezone.utc).isoformat(),
              "scope": "Local files only; date bounds do not imply complete company coverage or point-in-time validity",
              "files": []}
    paths = sorted((ROOT / "data").glob("*.csv"))
    paths += sorted((ROOT / "rrg-indian-indices/data/processed").glob("*.csv.gz"))
    for path in paths:
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt", newline="") as handle:
            reader = csv.reader(handle)
            columns = next(reader, [])
            count, first, last = 0, None, None
            for row in reader:
                count += 1
                if first is None:
                    first = row[0] if row else None
                last = row[0] if row else None
        result["files"].append({"path": str(path.relative_to(ROOT)),
                                "bytes": path.stat().st_size, "rows": count,
                                "columns": len(columns), "first_column": columns[0] if columns else None,
                                "first_row_key": first, "last_row_key": last})
    for name in ("stage2Stocks.json", "athBreakouts.json"):
        path = ROOT / "src/data" / name
        if path.exists():
            payload = json.loads(path.read_text())
            result[name] = {k: v for k, v in payload.items() if not isinstance(v, (dict, list))}
    for name in ("trendlyne_dvm.json", "stock_market_caps.json"):
        path = ROOT / "data" / name
        if not path.exists():
            result[name] = {"available": False}
            continue
        rows = list(json.loads(path.read_text())["stocks"].values())
        summary = {"available": True, "rows": len(rows)}
        if name == "trendlyne_dvm.json":
            summary["status_counts"] = dict(Counter(row.get("status") for row in rows))
            summary["provider_dated_rows"] = sum(row.get("scoreAsOf") is not None for row in rows)
        else:
            dates = [row["marketCapAsOf"] for row in rows if row.get("marketCapAsOf")]
            summary["earliest_snapshot"] = min(dates, default=None)
            summary["latest_snapshot"] = max(dates, default=None)
        result[name] = summary
    result["expanded_unadjusted_cache_present"] = (
        ROOT / "rrg-indian-indices/data/processed/nse_expanded_unadj_daily.csv.gz").exists()
    return result


if __name__ == "__main__":
    print(json.dumps(inventory(), indent=2, allow_nan=False))

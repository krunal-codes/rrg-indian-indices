"""Small, read-only NSE metadata pilot with immutable, hashed local evidence.

This does not calculate scores or assert historical completeness. Each request is
explicitly bounded; access/quota challenges stop the run, with no bypass/retry.
"""
from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/dvmg/raw"
REPORTS = ROOT / "research/dvmg/reports/pilot"
SYMBOLS = ("APARINDS", "KEI", "POLYCAB", "TCS", "HDFCBANK", "BAJFINANCE", "TATASTEEL", "SUZLON", "YESBANK")


def amount_in_crore(reported: str | None, unit: str) -> str | None:
    """Explicit monetary-unit conversion; dashes stay missing, EPS is not money."""
    factors = {"INR": Decimal("0.0000001"), "INR lakh": Decimal("0.01"),
               "INR million": Decimal("0.1"), "INR crore": Decimal("1")}
    if unit not in factors:
        raise ValueError("Unknown monetary unit; do not scale EPS, ratios or unlabelled figures")
    if reported is None or reported.strip() in ("", "-", "–", "—"):
        return None
    value = reported.strip().replace(",", "")
    if value.startswith("(") and value.endswith(")"):
        value = "-" + value[1:-1]
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("Invalid financial amount") from exc
    if not number.is_finite():
        raise ValueError("Non-finite financial amount")
    return format(number * factors[unit], "f")


def parse_exchange_time(value: str | None) -> str | None:
    if not value or value.strip() in ("-", "null"):
        return None
    from zoneinfo import ZoneInfo
    for fmt in ("%d-%b-%Y %H:%M:%S", "%d-%b-%Y %H:%M", "%d-%m-%Y %H:%M:%S"):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=ZoneInfo("Asia/Kolkata")).isoformat()
        except ValueError:
            pass
    raise ValueError(f"Unrecognised exchange timestamp: {value!r}")


def filing_rows(payload: dict | list) -> list[dict]:
    rows = payload.get("data") if isinstance(payload, dict) else payload
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("Unexpected NSE response shape; no partial import")
    return rows


def valid_artifact_url(value: str | None) -> str | None:
    if not isinstance(value, str):
        return None
    parsed = urllib.parse.urlsplit(value)
    if parsed.scheme != "https" or parsed.hostname not in ("nsearchives.nseindia.com", "nsearchives.nseindia.in"):
        return None
    if parsed.path.rsplit("/", 1)[-1] in ("null", "-", "", "None"):
        return None
    return value


def normalize_record(row: dict, expected_symbol: str, legacy: bool = False) -> dict:
    symbol = str(row.get("symbol", "")).upper()
    if symbol != expected_symbol:
        raise ValueError("Metadata symbol mismatch; do not import an unrelated filing")
    broadcast = parse_exchange_time(row.get("broadCastDate") if legacy else row.get("broadcast_Date"))
    disseminated = parse_exchange_time(row.get("exchdisstime") if legacy else row.get("creation_Date"))
    clocks = [value for value in (broadcast, disseminated) if value]
    return {
        "symbol": symbol,
        "period_end_raw": row.get("toDate") if legacy else row.get("qe_Date"),
        "statement_basis": row.get("consolidated"),
        "audit_status_raw": row.get("audited"),
        "broadcast_at": broadcast,
        "disseminated_at": disseminated,
        "conservative_metadata_available_at": max(clocks) if clocks else None,
        "clock_gap_seconds": (datetime.fromisoformat(disseminated) - datetime.fromisoformat(broadcast)).total_seconds() if broadcast and disseminated else None,
        "revision_label_raw": row.get("type_Sub"),
        "revision_date_raw": row.get("revised_Date"),
        "revision_remark_raw": row.get("revision_Remark"),
        "sequence_id": row.get("seqNumber") if legacy else row.get("seq_Id"),
        "xbrl_url": valid_artifact_url(row.get("xbrl")),
        "html_url": valid_artifact_url(row.get("ixbrl")),
        "pdf_url": valid_artifact_url(row.get("pdf_attach")),
        "financial_values_validated": False,
    }


def preserve(data: bytes, suffix: str) -> dict:
    digest = hashlib.sha256(data).hexdigest()
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"{digest}{suffix}"
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError("Immutable evidence hash collision")
    else:
        path.write_bytes(data)
    return {"sha256": digest, "bytes": len(data), "local_path": str(path.relative_to(ROOT))}


def collect_metadata() -> dict:
    result = {"retrieved_at": datetime.now(timezone.utc).isoformat(), "currency_cost_inr": 0,
              "dalalos_calls": 0, "scope": "Bounded metadata discovery only; not complete financial data", "requests": []}
    jobs = [(s, False, "01-01-2026", "10-12-2026") for s in SYMBOLS]
    jobs += [(s, True, "01-01-2021", "31-12-2021") for s in ("APARINDS", "HDFCBANK", "BAJFINANCE", "DHFL")]
    for i, (symbol, legacy, start, end) in enumerate(jobs):
        if i:
            time.sleep(3)
        params = {"index": "equities", "symbol": symbol, "from_date": start, "to_date": end}
        if legacy:
            params["period"] = "quarterly"
            route = "corporates-financial-results"
        else:
            params.update(type="Integrated Filing- Financials", page=1, size=20, period_ended="all")
            route = "integrated-filing-results"
        url = "https://www.nseindia.com/api/" + route + "?" + urllib.parse.urlencode(params)
        record = {"symbol": symbol, "legacy": legacy, "url": url,
                  "retrieved_at": datetime.now(timezone.utc).isoformat()}
        try:
            request = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "DVMG research feasibility check"})
            with urllib.request.urlopen(request, timeout=15) as response:
                data = response.read(10_000_001)
                if len(data) > 10_000_000:
                    raise ValueError("Response too large for bounded pilot")
                record.update(http_status=response.status, final_url=response.url, **preserve(data, ".json"))
            payload = json.loads(data)
            rows = filing_rows(payload)
            record["records"] = [normalize_record(row, symbol, legacy) for row in rows]
            record["total_count"] = payload.get("totalCount") if isinstance(payload, dict) else len(rows)
            record["page_complete"] = len(rows) >= record["total_count"] if isinstance(record["total_count"], int) else False
            record["status"] = "metadata_observed"
            print(symbol, "legacy" if legacy else "integrated", len(rows), "of", record["total_count"], flush=True)
        except Exception as error:
            record.update(status="unavailable", error=f"{type(error).__name__}: {error}")
            print(symbol, record["error"], flush=True)
            if isinstance(error, urllib.error.HTTPError) and error.code in (401, 403, 429):
                result["stopped_for_access"] = True
                result["requests"].append(record)
                break
        result["requests"].append(record)
        REPORTS.mkdir(parents=True, exist_ok=True)
        (REPORTS / "metadata-discovery.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "metadata-discovery.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    return result


def collect_artifacts(catalog_path: Path) -> dict:
    """Download explicitly reviewed source URLs; never infer or guess a file URL."""
    catalog = json.loads(catalog_path.read_text())
    results = {"retrieved_at": datetime.now(timezone.utc).isoformat(), "artifacts": []}
    blocked_hosts = set()
    for item in catalog["artifacts"]:
        url = item["url"]
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme != "https":
            raise ValueError("Only explicit HTTPS source artifacts are supported")
        entry = {**item, "retrieved_at": datetime.now(timezone.utc).isoformat()}
        if parsed.hostname in blocked_hosts:
            results["artifacts"].append({**entry, "status": "not_attempted_access_stop", "error": "Earlier request to this host was refused"})
            continue
        try:
            with urllib.request.urlopen(url, timeout=15) as response:
                data = response.read(50_000_001)
                if len(data) > 50_000_000:
                    raise ValueError("Artifact exceeds 50 MB pilot limit")
                if not data.startswith(b"%PDF-"):
                    raise ValueError("Expected original PDF; received another format")
                entry.update(http_status=response.status, final_url=response.url,
                             status="original_pdf_preserved", **preserve(data, ".pdf"))
        except Exception as error:
            entry.update(status="unavailable", error=f"{type(error).__name__}: {error}")
            if isinstance(error, urllib.error.HTTPError) and error.code in (401, 403, 429):
                blocked_hosts.add(parsed.hostname)
        results["artifacts"].append(entry)
        REPORTS.mkdir(parents=True, exist_ok=True)
        (REPORTS / "artifact-manifest.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
        print(item["id"], entry["status"], entry.get("bytes", entry.get("error")), flush=True)
        time.sleep(2)
    (REPORTS / "artifact-manifest.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect-metadata", action="store_true", help="Make 13 bounded official metadata requests")
    parser.add_argument("--collect-artifacts", type=Path, help="Fetch only explicitly reviewed PDF URLs from this catalog")
    args = parser.parse_args()
    if args.collect_metadata:
        collect_metadata()
    elif args.collect_artifacts:
        collect_artifacts(args.collect_artifacts)
    else:
        parser.print_help()

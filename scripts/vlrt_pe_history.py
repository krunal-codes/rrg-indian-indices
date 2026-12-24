"""Fetch and summarize consolidated Screener.in chart P/E for the VLRT display."""
from __future__ import annotations

import argparse
import fcntl
import gzip
import hashlib
import math
import re
from datetime import date, datetime, timezone

from business_fundamentals import BASE, CACHE, STATUS, provider_get, read, retry_after_seconds, status, write

PE_CHART_CACHE = BASE / "vlrt-pe-charts.json"
MONTHS = 60
MIN_OBSERVATIONS = 48
MAX_STALENESS_DAYS = 45


def summarize_pe_history(record: dict, as_of: date) -> dict:
    """Use one positive Screener chart observation per calendar month."""
    month_end = as_of.year * 12 + as_of.month
    by_month: dict[int, tuple[date, float]] = {}
    if record.get("financialType") == "consolidated":
        datasets = record.get("chart", {}).get("datasets", [])
        series = next((row for row in datasets if isinstance(row, dict) and row.get("metric") == "Price to Earning"), {})
        for point in series.get("values", []):
            if not isinstance(point, (list, tuple)) or len(point) != 2:
                continue
            try:
                observed = date.fromisoformat(point[0])
                multiple = float(point[1])
            except (TypeError, ValueError):
                continue
            month = observed.year * 12 + observed.month
            if not (month_end - MONTHS < month <= month_end and observed <= as_of and
                    math.isfinite(multiple) and multiple > 0):
                continue
            if month not in by_month or observed > by_month[month][0]:
                by_month[month] = (observed, multiple)
    observations = sorted(by_month.values())
    count = len(observations)
    last_day, last_pe = observations[-1] if observations else (None, None)
    cheapness = None
    if count >= MIN_OBSERVATIONS and last_day and (as_of - last_day).days <= MAX_STALENESS_DAYS:
        tied = sum(value == last_pe for _, value in observations)
        lower = sum(value < last_pe for _, value in observations)
        cheapness = round(100 * (1 - (lower + 0.5 * tied) / count), 2)
    return {
        "count": count,
        "minimum": MIN_OBSERVATIONS,
        "latestOn": last_day.isoformat() if last_day else None,
        "latestPe": last_pe,
        "cheapness": cheapness,
        "sourceUrl": record.get("sourceUrl") if last_day else None,
    }


def _verified_company_id(symbol: str, row: dict) -> str | None:
    if row.get("financialType") != "consolidated":
        return None
    digest = row.get("sourceSha256", "")
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        return None
    path = BASE / "raw" / f"{symbol}-{digest}.html.gz"
    if not path.is_file():
        return None
    from bs4 import BeautifulSoup

    page = gzip.decompress(path.read_bytes())
    if hashlib.sha256(page).hexdigest() != digest:
        return None
    info = BeautifulSoup(page, "html.parser").select_one("#company-info[data-consolidated=true]")
    company_id = info.get("data-company-id", "") if info else ""
    return company_id if company_id.isascii() and company_id.isdecimal() else None


def collect_pe_charts(symbols: list[str]) -> None:
    """Use the existing Screener collector lock, request budget and cooldown."""
    import requests

    BASE.mkdir(parents=True, exist_ok=True)
    with (BASE / "collector.lock").open("w") as lock, requests.Session() as session:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("Another Screener worker is running.")
        state = status()
        if state.get("state") == "blocked" and state.get("nextAllowedAt"):
            if datetime.now(timezone.utc) < datetime.fromisoformat(state["nextAllowedAt"]):
                raise SystemExit("Screener.in is still in cooldown.")
        session.headers["User-Agent"] = "RRG local research dashboard (Screener valuation charts)"
        fundamentals = read(CACHE, {})
        charts = read(PE_CHART_CACHE, {})
        today = datetime.now(timezone.utc).date().isoformat()

        for symbol in dict.fromkeys(symbols):
            if not re.fullmatch(r"[A-Z0-9&_.-]{1,30}", symbol) or charts.get(symbol, {}).get("checkedOn") == today:
                continue
            fundamental = fundamentals.get(symbol, {})
            company_id = _verified_company_id(symbol, fundamental)
            if not company_id:
                print(f"{symbol} · No verified consolidated chart identity", flush=True)
                continue
            url = (
                f"https://www.screener.in/api/company/{company_id}/chart/"
                "?q=Price+to+Earning-Median+PE-EPS&days=3650&consolidated=true"
            )
            record = {**charts.get(symbol, {}), "checkedOn": today}
            try:
                response = provider_get(session, url)
                if response.status_code in (401, 403, 429):
                    write(STATUS, {
                        **state, "state": "blocked", "finishedAt": datetime.now(timezone.utc).isoformat(),
                        "retryAfterSeconds": retry_after_seconds(response),
                        "message": f"Screener chart access/rate response {response.status_code}. Collection paused.",
                    })
                    raise SystemExit("Screener.in paused chart collection. Cooldown saved.")
                response.raise_for_status()
                chart = response.json()
                if not isinstance(chart, dict) or not isinstance(chart.get("datasets"), list):
                    raise ValueError("Unexpected Screener chart response")
                record.update(financialType="consolidated", chart=chart, sourceUrl=url)
            except (requests.RequestException, ValueError) as exc:
                print(f"{symbol} · Chart unavailable ({type(exc).__name__})", flush=True)
            charts[symbol] = record
            write(PE_CHART_CACHE, charts)
            summary = summarize_pe_history(record, date.fromisoformat(today))
            print(f"{symbol} · {summary['count']} months · {summary['cheapness']}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbols", nargs="+")
    collect_pe_charts(parser.parse_args().symbols)

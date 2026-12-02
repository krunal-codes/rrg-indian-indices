#!/usr/bin/env python3
"""Enrich data/nifty500_constituents.csv with granular SubIndustry and YahooSector via yfinance."""

from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from pathlib import Path
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data" / "nifty500_constituents.csv"


def _fetch_one(symbol: str) -> tuple[str, str, str]:
    try:
        info = yf.Ticker(f"{symbol}.NS").info or {}
        sub = (info.get("industry") or "").strip()
        sec = (info.get("sector") or "").strip()
        return symbol, sub, sec
    except Exception:
        return symbol, "", ""


def main() -> None:
    with CSV_PATH.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    symbols = [r["Symbol"].strip() for r in rows if r.get("Symbol")]
    results: dict[str, tuple[str, str]] = {}

    with ThreadPoolExecutor(max_workers=16) as pool:
        futures = {pool.submit(_fetch_one, sym): sym for sym in symbols}
        for fut in as_completed(futures):
            sym, sub, sec = fut.result()
            results[sym] = (sub, sec)

    sub_counts: Counter[str] = Counter()
    enriched_count = 0
    for r in rows:
        sym = r["Symbol"].strip()
        sub, sec = results.get(sym, ("", ""))
        if sub:
            enriched_count += 1
        final_sub = sub or r["Industry"].strip()
        r["SubIndustry"] = final_sub
        r["YahooSector"] = sec or r["Industry"].strip()
        sub_counts[final_sub] += 1

    fieldnames = ["Company Name", "Industry", "Symbol", "Series", "ISIN Code", "SubIndustry", "YahooSector"]
    with CSV_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in fieldnames})

    print(f"Total stocks: {len(rows)} | Enriched from yfinance: {enriched_count} | Distinct SubIndustries: {len(sub_counts)}")
    print("Top 25 SubIndustries:", sub_counts.most_common(25))


if __name__ == "__main__":
    main()

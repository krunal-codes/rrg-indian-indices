#!/usr/bin/env python3
"""Build expanded NSE equity cache (Nifty Total Market 750 + liquid NSE EQ stocks) for Stage 2 & ATH Breakout."""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT / "rrg-indian-indices" / "data" / "processed"
OUT_CONSTITUENTS = ROOT / "data" / "nse_expanded_constituents.csv"
OUT_ADJ = PROC_DIR / "nse_expanded_adj_daily.csv.gz"
OUT_UNADJ = PROC_DIR / "nse_expanded_unadj_daily.csv.gz"
OUT_VOL = PROC_DIR / "nse_expanded_vol_daily.csv.gz"
NIFTY500_CSV = ROOT / "data" / "nifty500_constituents.csv"


def main() -> None:
    hdrs = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
    }
    print("Fetching Nifty Total Market (750) and NSE EQUITY_L.csv...")
    r_tm = requests.get("https://www.niftyindices.com/IndexConstituent/ind_niftytotalmarket_list.csv", headers=hdrs, timeout=15)
    r_tm.raise_for_status()
    df_tm = pd.read_csv(io.StringIO(r_tm.text))
    df_tm.columns = [c.strip() for c in df_tm.columns]

    r_eq = requests.get("https://archives.nseindia.com/content/equities/EQUITY_L.csv", headers=hdrs, timeout=15)
    r_eq.raise_for_status()
    df_eq = pd.read_csv(io.StringIO(r_eq.text))
    df_eq.columns = [c.strip() for c in df_eq.columns]
    df_eq = df_eq[df_eq["SERIES"].astype(str).str.strip() == "EQ"].copy()

    # Merge metadata: Nifty 500 -> Nifty Total Market 750 -> NSE EQ
    meta: dict[str, dict[str, str]] = {}
    if NIFTY500_CSV.exists():
        n5 = pd.read_csv(NIFTY500_CSV)
        for _, r in n5.iterrows():
            sym = str(r.get("Symbol", "")).strip().upper()
            if sym:
                meta[sym] = {
                    "Symbol": sym,
                    "Company Name": str(r.get("Company Name", sym)).strip(),
                    "Industry": str(r.get("Industry", "Other")).strip(),
                    "SubIndustry": str(r.get("SubIndustry", "") or r.get("Industry", "Other")).strip(),
                    "Universe": "Nifty 500",
                }

    for _, r in df_tm.iterrows():
        sym = str(r.get("Symbol", "")).strip().upper()
        if not sym or sym.startswith("DUMMY"):
            continue
        if sym not in meta:
            ind = str(r.get("Industry", "Total Market")).strip()
            meta[sym] = {
                "Symbol": sym,
                "Company Name": str(r.get("Company Name", sym)).strip(),
                "Industry": ind,
                "SubIndustry": ind,
                "Universe": "Nifty Total Market",
            }

    for _, r in df_eq.iterrows():
        sym = str(r.get("SYMBOL", "")).strip().upper()
        if not sym or sym in meta:
            continue
        meta[sym] = {
            "Symbol": sym,
            "Company Name": str(r.get("NAME OF COMPANY", sym)).strip(),
            "Industry": "NSE Broader Market",
            "SubIndustry": "NSE EQ",
            "Universe": "NSE EQ",
        }

    all_syms = sorted(meta.keys())
    print(f"Downloading 11y daily OHLCV for {len(all_syms)} NSE EQ symbols in batches of 250...")
    adj_chunks: list[pd.DataFrame] = []
    unadj_chunks: list[pd.DataFrame] = []
    vol_chunks: list[pd.DataFrame] = []
    for i in range(0, len(all_syms), 250):
        batch = [f"{s}.NS" for s in all_syms[i : i + 250]]
        raw = yf.download(batch, start="2015-12-01", auto_adjust=False, progress=False, threads=True)
        if raw.empty:
            continue
        if isinstance(raw.columns, pd.MultiIndex):
            adj_chunks.append(raw["Adj Close"])
            unadj_chunks.append(raw["Close"])
            vol_chunks.append(raw["Volume"])
        print(f"  Batch {i // 250 + 1}/{(len(all_syms) + 249) // 250} done", flush=True)

    df_adj = pd.concat(adj_chunks, axis=1).sort_index()
    df_unadj = pd.concat(unadj_chunks, axis=1).sort_index()
    df_vol = pd.concat(vol_chunks, axis=1).sort_index()

    # Keep Nifty Total Market 750 + broader NSE EQ stocks with >= ₹1 Cr 20D avg daily turnover & >= 252 trading days
    keep_cols: list[str] = []
    for col in df_unadj.columns:
        sym = str(col).replace(".NS", "").upper()
        s_c = pd.to_numeric(df_unadj[col], errors="coerce").dropna()
        if len(s_c) < 252:
            continue
        if meta.get(sym, {}).get("Universe") in ("Nifty 500", "Nifty Total Market"):
            keep_cols.append(col)
            continue
        s_v = pd.to_numeric(df_vol[col], errors="coerce").reindex(s_c.index).fillna(0.0)
        avg_turnover_cr = float((s_c.iloc[-20:] * s_v.iloc[-20:]).mean()) / 1e7
        if avg_turnover_cr >= 1.0 and float(s_c.iloc[-1]) >= 20.0:
            keep_cols.append(col)

    keep_cols = sorted(set(keep_cols))
    PROC_DIR.mkdir(parents=True, exist_ok=True)
    df_adj[keep_cols].to_csv(OUT_ADJ, compression="gzip")
    df_unadj[keep_cols].to_csv(OUT_UNADJ, compression="gzip")
    df_vol[keep_cols].to_csv(OUT_VOL, compression="gzip")

    kept_syms = [str(c).replace(".NS", "").upper() for c in keep_cols]
    pd.DataFrame([meta[s] for s in kept_syms if s in meta]).to_csv(OUT_CONSTITUENTS, index=False)
    print(f"Saved expanded NSE universe: {len(keep_cols)} stocks -> {OUT_ADJ.name}")


if __name__ == "__main__":
    main()

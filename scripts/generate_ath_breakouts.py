#!/usr/bin/env python3
"""Generate Nifty 500 Monthly All-Time High (ATH) Breakout screener (Siddharth Bhanushali style)."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import pandas as pd
import yfinance as yf
from ath_trend import build_ath_trend

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from rrg_math import classify_quadrant, compute_rrg_style_series  # noqa: E402

EXPANDED_ADJ_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "nse_expanded_adj_daily.csv.gz"
EXPANDED_UNADJ_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "nse_expanded_unadj_daily.csv.gz"
EXPANDED_VOL_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "nse_expanded_vol_daily.csv.gz"
EXPANDED_CONSTITUENTS_CSV = ROOT / "data" / "nse_expanded_constituents.csv"
STOCKS_500_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "nifty500_stocks_daily.csv.gz"
STOCKS_500_UNADJ_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "nifty500_stocks_unadj_daily.csv.gz"
STOCKS_500_VOL_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "nifty500_stocks_volume_daily.csv.gz"
INDIA_INDICES_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "official_daily_prices.csv.gz"
CONSTITUENTS_CSV = ROOT / "data" / "nifty500_constituents.csv"
OUT_JSON = ROOT / "src" / "data" / "athBreakouts.json"


def _ensure_unadjusted_and_volume_caches(symbols: list[str], start: str = "2015-12-01") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Download and cache unadjusted Close and daily Volume (auto_adjust=False) for all Nifty 500 stocks."""
    if STOCKS_500_UNADJ_CACHE.exists() and STOCKS_500_VOL_CACHE.exists():
        df_c = pd.read_csv(STOCKS_500_UNADJ_CACHE, parse_dates=["Date"], index_col="Date").sort_index()
        df_v = pd.read_csv(STOCKS_500_VOL_CACHE, parse_dates=["Date"], index_col="Date").sort_index().fillna(0.0)
        return df_c, df_v
    close_chunks: list[pd.DataFrame] = []
    vol_chunks: list[pd.DataFrame] = []
    batch_size = 100
    for i in range(0, len(symbols), batch_size):
        batch = symbols[i : i + batch_size]
        raw = yf.download(batch, start=start, auto_adjust=False, progress=False, threads=True)
        if raw.empty:
            continue
        if isinstance(raw.columns, pd.MultiIndex):
            close_chunks.append(raw["Close"])
            vol_chunks.append(raw["Volume"])
        else:
            close_chunks.append(raw[["Close"]].rename(columns={"Close": batch[0]}))
            vol_chunks.append(raw[["Volume"]].rename(columns={"Volume": batch[0]}))
    if not close_chunks:
        raise RuntimeError("Failed to download unadjusted Close & Volume from yfinance")
    df_unadj = pd.concat(close_chunks, axis=1).sort_index()
    df_unadj.index.name = "Date"
    df_vol = pd.concat(vol_chunks, axis=1).sort_index()
    df_vol.index.name = "Date"
    STOCKS_500_UNADJ_CACHE.parent.mkdir(parents=True, exist_ok=True)
    df_unadj.to_csv(STOCKS_500_UNADJ_CACHE, compression="gzip")
    df_vol.to_csv(STOCKS_500_VOL_CACHE, compression="gzip")
    return df_unadj, df_vol.fillna(0.0)


def build_ath_breakouts_payload() -> dict:
    use_expanded = EXPANDED_ADJ_CACHE.exists() and EXPANDED_UNADJ_CACHE.exists() and EXPANDED_VOL_CACHE.exists()
    adj_path = EXPANDED_ADJ_CACHE if use_expanded else STOCKS_500_CACHE
    meta_csv = EXPANDED_CONSTITUENTS_CSV if EXPANDED_CONSTITUENTS_CSV.exists() else CONSTITUENTS_CSV
    if not adj_path.exists():
        raise FileNotFoundError(f"Missing {adj_path}")
    if not INDIA_INDICES_CACHE.exists():
        raise FileNotFoundError(f"Missing {INDIA_INDICES_CACHE}")
    if not meta_csv.exists():
        raise FileNotFoundError(f"Missing {meta_csv}")

    df_stocks_adj = pd.read_csv(adj_path, parse_dates=["Date"], index_col="Date").sort_index()
    if use_expanded:
        df_stocks = pd.read_csv(EXPANDED_UNADJ_CACHE, parse_dates=["Date"], index_col="Date").sort_index()
        df_vol = pd.read_csv(EXPANDED_VOL_CACHE, parse_dates=["Date"], index_col="Date").sort_index().fillna(0.0)
    else:
        df_stocks, df_vol = _ensure_unadjusted_and_volume_caches(list(df_stocks_adj.columns))
    df_idx = pd.read_csv(INDIA_INDICES_CACHE, parse_dates=["date"], index_col="date").sort_index()
    bench_daily = pd.to_numeric(df_idx["NIFTY_50"], errors="coerce").dropna()
    bench_weekly = bench_daily.resample("W-FRI").last().dropna()
    bench_monthly = bench_daily.resample("ME").last().dropna()

    last_dt = df_stocks.index.max()
    m_all = df_stocks.resample("ME").last()
    m_comp = m_all.iloc[:-1] if last_dt.day < 25 else m_all
    v_all = df_vol.resample("ME").sum()
    v_comp = v_all.iloc[:-1] if last_dt.day < 25 else v_all
    latest_completed_month = str(m_comp.index[-1].date())[:7]

    from stock_hub import load_nse_classification_map
    nse_map = load_nse_classification_map()
    meta_df = pd.read_csv(meta_csv)
    meta_map: dict[str, dict[str, str]] = {}
    for _, r in meta_df.iterrows():
        sym = str(r.get("Symbol", "")).strip()
        if not sym:
            continue
        nse = nse_map.get(sym)
        meta_map[sym] = {
            "name": (nse["name"] if nse else str(r.get("Company Name", sym)).strip()),
            "sector": (nse["sector"] if nse else str(r.get("Industry", "Other")).strip()),
            "subIndustry": (nse["subIndustry"] if nse else str(r.get("SubIndustry", "") or r.get("BasicIndustry", "") or r.get("Industry", "Other")).strip()),
        }

    items: list[dict] = []
    counts = {"latest_breakout": 0, "recent_breakout": 0, "near_ath_coil": 0}

    for sym in df_stocks.columns:
        s_daily = pd.to_numeric(df_stocks[sym], errors="coerce").dropna()
        s_m = pd.to_numeric(m_comp[sym], errors="coerce").dropna()
        if len(s_m) < 12 or s_daily.empty:
            continue

        cur_price = round(float(s_daily.iloc[-1]), 2)
        clean_sym = str(sym).replace(".NS", "").strip()
        info = meta_map.get(clean_sym, {"name": clean_sym, "sector": "Other", "subIndustry": "Other"})

        bucket = None
        bo_month = None
        bo_close = None
        bo_idx = None
        prior_ath = None
        prior_ath_month = None
        consolidation_months = 0

        # Check latest 3 completed months for first fresh ATH breakout after >=6M below prior ATH
        for offset in (0, 1, 2):
            idx = len(s_m) - 1 - offset
            if idx < 7:
                continue
            c_val = float(s_m.iloc[idx])
            prior = s_m.iloc[:idx]
            p_ath = float(prior.max())
            p_pos = int(prior.values.argmax())
            gap = idx - p_pos
            if c_val > p_ath and gap >= 6:
                bucket = "latest_breakout" if offset == 0 else "recent_breakout"
                bo_month = str(s_m.index[idx].date())[:7]
                bo_close = round(c_val, 2)
                bo_idx = s_m.index[idx]
                prior_ath = round(p_ath, 2)
                prior_ath_month = str(prior.index[p_pos].date())[:7]
                consolidation_months = gap
                break

        if bucket is None:
            c_val = float(s_m.iloc[-1])
            ath = float(s_m.max())
            ath_pos = int(s_m.values.argmax())
            gap = (len(s_m) - 1) - ath_pos
            pct_diff = (c_val / ath - 1.0) * 100.0 if ath > 0 else -999.0
            if gap >= 6 and -6.0 <= pct_diff <= 0.0:
                bucket = "near_ath_coil"
                bo_idx = s_m.index[-1]
                prior_ath = round(ath, 2)
                prior_ath_month = str(s_m.index[ath_pos].date())[:7]
                consolidation_months = gap

        if bucket is None or prior_ath is None or prior_ath <= 0:
            continue

        # Monthly Volume Ratio vs trailing 12-month average monthly volume
        vol_ratio = 1.0
        if sym in v_comp.columns and bo_idx is not None and bo_idx in v_comp.index:
            sv = pd.to_numeric(v_comp[sym], errors="coerce").dropna()
            sv_pos = sv.index.get_loc(bo_idx)
            if isinstance(sv_pos, int) and sv_pos >= 3:
                cur_vol = float(sv.iloc[sv_pos])
                prev_vols = sv.iloc[max(0, sv_pos - 12) : sv_pos]
                prev_vols = prev_vols[prev_vols > 0]
                if not prev_vols.empty and float(prev_vols.mean()) > 0:
                    vol_ratio = round(cur_vol / float(prev_vols.mean()), 2)

        counts[bucket] += 1

        # Compute Weekly & Monthly RRG vs Nifty 50 using Total-Return (Adj Close) series
        s_adj = pd.to_numeric(df_stocks_adj[sym], errors="coerce").dropna() if sym in df_stocks_adj.columns else s_daily
        s_weekly = s_adj.resample("W-FRI").last().dropna()
        s_m_adj = s_adj.resample("ME").last().dropna()
        if last_dt.day < 25 and len(s_m_adj) > 1:
            s_m_adj = s_m_adj.iloc[:-1]
        w_r, w_m, _ = compute_rrg_style_series(s_weekly, bench_weekly)
        w_quad = "Lagging"
        w_curl = False
        w_rs_ratio = 100.0
        w_rs_mom = 100.0
        if not w_r.empty and not w_m.empty:
            w_rs_ratio = round(float(w_r.iloc[-1]), 2)
            w_rs_mom = round(float(w_m.iloc[-1]), 2)
            w_quad = classify_quadrant(w_rs_ratio, w_rs_mom)
            if len(w_r) >= 2 and len(w_m) >= 2:
                prev_wq = classify_quadrant(float(w_r.iloc[-2]), float(w_m.iloc[-2]))
                w_curl = prev_wq == "Lagging" and w_quad == "Improving"

        m_r, m_m, _ = compute_rrg_style_series(s_m_adj, bench_monthly)
        m_quad = "Lagging"
        if not m_r.empty and not m_m.empty:
            m_quad = classify_quadrant(float(m_r.iloc[-1]), float(m_m.iloc[-1]))

        spark = [round(float(v), 2) for v in s_m.iloc[-24:].tolist()]

        items.append({
            "symbol": clean_sym,
            "name": info["name"],
            "sector": info["sector"],
            "subIndustry": info["subIndustry"],
            "bucket": bucket,
            "breakoutMonth": bo_month,
            "breakoutClose": bo_close,
            "priorAth": prior_ath,
            "priorAthMonth": prior_ath_month,
            "consolidationMonths": consolidation_months,
            "currentPrice": cur_price,
            "pctAbovePriorAth": round((cur_price / prior_ath - 1.0) * 100.0, 2),
            "volumeRatio12m": vol_ratio,
            "isHighVolume": vol_ratio >= 1.2,
            "weeklyRrgQuadrant": w_quad,
            "monthlyRrgQuadrant": m_quad,
            "isWeeklyCurlUp": w_curl,
            "rsRatio": w_rs_ratio,
            "rsMomentum": w_rs_mom,
            "sparklineMonthly": spark,
            "athTrend": build_ath_trend(s_daily, prior_ath_month),
        })

    from market_cap import enrich_market_caps
    enrich_market_caps(items)
    items.sort(key=lambda x: (-x["consolidationMonths"], -x["pctAbovePriorAth"]))
    return {
        "asOfDate": str(last_dt.date()),
        "latestCompletedMonth": latest_completed_month,
        "historyStartMonth": str(m_comp.index[0].date())[:7],
        "universe": "Nifty 500",
        "minConsolidationMonths": 6,
        "counts": counts,
        "stocks": items,
    }


def main() -> None:
    payload = build_ath_breakouts_payload()
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {OUT_JSON} (counts={payload['counts']}, latestMonth={payload['latestCompletedMonth']}, asOf={payload['asOfDate']})")


if __name__ == "__main__":
    main()

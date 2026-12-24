"""Quant-inspired VLRT Strategy Engine (V1 Research Hypothesis).

Dynamic top-down strategy combining:
- Valuation (V, 25%): 60% inverse peer percentile + 40% inverse 3Y own-history percentile
- Liquidity (L, 25%): 50% RVOL percentile + 50% ValueTrend percentile
- Risk Appetite (R, 20%): 50% market regime score + 50% RRG group priority score
- Time (T, 30%): 60% RS12 percentile + 40% Acceleration percentile against the configured TRI

Not a replica of any AMC's proprietary algorithm. All thresholds are configurable.
"""
from __future__ import annotations

import math
from datetime import date
from typing import Any

import numpy as np
import pandas as pd

from ers_engine import completed_weekly_frame
from screener_fundamentals import extract_pit_metrics
from vlrt_live_context import evaluate_live_candidate
from strategy_common import (
    REGIME_MILD_RISK_ON,
    REGIME_NEUTRAL,
    REGIME_RISK_OFF,
    REGIME_RISK_ON,
    VlrtConfig,
    classify_sector_type,
    compute_median_traded_value_cr,
    compute_strategy_stage2_series,
    normalize_market_regime,
    rank_percentile_avg,
    summarize_stage2_latest,
)

MARKET_REGIME_SCORES = {
    REGIME_RISK_ON: 100.0,
    REGIME_MILD_RISK_ON: 75.0,
    REGIME_NEUTRAL: 50.0,
    REGIME_RISK_OFF: 0.0,
}

GROUP_PRIORITY_SCORES = {
    "P1": 100.0,
    "P2": 90.0,
    "P3": 75.0,
    "P4": 60.0,
    "Unclassified": 75.0,
    "Other": 0.0,
}

BENCHMARK_LABELS = {"NIFTY_SMALLCAP_250_TRI": "Nifty Smallcap 250 TRI", "NIFTY_50_TRI": "Nifty 50 TRI"}


def classify_rrg_priority(monthly_quadrant: str | None, weekly_quadrant: str | None) -> str:
    """Monthly first, weekly confirmation:
    - P1: Monthly Improving + Weekly Improving
    - P2: Monthly Improving + Weekly Leading
    - P3: Monthly Leading + Weekly Improving
    - P4: Monthly Leading + Weekly Leading
    - Other: anything else
    """
    m = (monthly_quadrant or "").strip()
    w = (weekly_quadrant or "").strip()
    if m == "Improving" and w == "Improving":
        return "P1"
    if m == "Improving" and w == "Leading":
        return "P2"
    if m == "Leading" and w == "Improving":
        return "P3"
    if m == "Leading" and w == "Leading":
        return "P4"
    return "Other"


def build_rrg_group_lookup(top_down_payload: dict[str, Any]) -> dict[str, dict[str, dict[str, Any]]]:
    """Index equal-weight RRG group entries from ``topDown.json`` by level and name."""
    out: dict[str, dict[str, dict[str, Any]]] = {
        "subIndustry": {},
        "industry": {},
        "sector": {},
    }
    for key, level in (("subIndustries", "subIndustry"), ("industries", "industry"), ("sectors", "sector")):
        for row in top_down_payload.get(key, []):
            name = str(row.get("name") or "").strip()
            if name:
                out[level][name] = row
    return out


def resolve_stock_rrg_group(
    meta: dict[str, Any],
    group_lookup: dict[str, dict[str, dict[str, Any]]],
    eligible_counts_by_group: dict[str, dict[str, int]],
    min_group_members: int = 10,
) -> dict[str, Any]:
    """Use basic industry if >= 10 eligible stocks and sufficient RRG history, else industry, else sector."""
    if not meta.get("classification_available", False):
        return {
            "groupingLevel": "Unclassified",
            "groupName": "Unclassified",
            "monthlyQuadrant": None,
            "weeklyQuadrant": None,
            "priority": "Unclassified",
            "eligibleCount": 0,
            "basis": "No usable NSE classification",
        }

    candidates = [
        ("Basic Industry", "subIndustry", meta.get("sub_industry")),
        ("Industry", "industry", meta.get("industry")),
        ("Sector", "sector", meta.get("sector")),
    ]
    for display_level, key_level, gname in candidates:
        if not gname or gname in ("Unclassified", "Other", "Unavailable"):
            continue
        grp = group_lookup.get(key_level, {}).get(gname)
        if not grp:
            continue
        m_quad = (grp.get("monthly") or {}).get("quadrant")
        w_quad = (grp.get("weekly") or {}).get("quadrant")
        if m_quad not in ("Leading", "Improving", "Weakening", "Lagging"):
            continue
        if w_quad not in ("Leading", "Improving", "Weakening", "Lagging"):
            continue
        elig_cnt = eligible_counts_by_group.get(key_level, {}).get(gname, 0)
        # Basic industry requires >= 10 eligible stocks; broader levels fall back gracefully
        if key_level == "subIndustry" and elig_cnt < min_group_members:
            continue
        return {
            "groupingLevel": display_level,
            "groupName": gname,
            "monthlyQuadrant": m_quad,
            "weeklyQuadrant": w_quad,
            "priority": classify_rrg_priority(m_quad, w_quad),
            "eligibleCount": elig_cnt,
            "basis": f"Equal-weight {display_level} RRG ({elig_cnt} eligible)",
        }

    return {
        "groupingLevel": "Unclassified",
        "groupName": "Unclassified",
        "monthlyQuadrant": None,
        "weeklyQuadrant": None,
        "priority": "Unclassified",
        "eligibleCount": 0,
        "basis": "Insufficient RRG group history",
    }


def compute_own_history_valuation_percentile(
    price_series: pd.Series,
    parsed_screener: dict[str, Any] | None,
    sector_type: str,
    as_of_date: date | None = None,
    min_obs: int = 12,
) -> tuple[float | None, int, str]:
    """Compute own trailing 3-year month-end valuation percentile (tie-adjusted).

    Returns ``(inverse_percentile_0_100, valid_month_end_obs, basis_note)``.
    Own-history percentile = % of valid historical observations <= current multiple
    (with 0.5 tie weight); inverse = 100 - percentile.
    """
    if parsed_screener is None or parsed_screener.get("financialType") != "consolidated":
        return None, 0, "Missing consolidated Screener history"
    if price_series.empty:
        return None, 0, "Missing price history"

    s = pd.to_numeric(price_series, errors="coerce").dropna().sort_index()
    if as_of_date is not None:
        s = s.loc[s.index.date <= as_of_date]
    if s.empty:
        return None, 0, "No prices up to signal date"

    # Month-end observations over trailing 36 months
    monthly_px = s.resample("ME").last().dropna()
    if len(monthly_px) > 36:
        monthly_px = monthly_px.iloc[-36:]
    if len(monthly_px) < min_obs:
        return None, len(monthly_px), f"Only {len(monthly_px)} month-end price obs (<{min_obs})"

    # For banks/NBFCs/real estate use P/B; for non-financials use P/E
    if sector_type in ("bank", "nbfc", "real_estate"):
        # Point-in-time BVPS from Balance Sheet (Equity + Reserves) / implied shares
        bs = parsed_screener.get("balanceSheet", {})
        pl = parsed_screener.get("profitLoss", {})
        bs_rows = bs.get("rows", {})
        pl_rows = pl.get("rows", {})
        eq = bs_rows.get("Equity Capital", [])
        res = bs_rows.get("Reserves", [])
        fy_pat = pl_rows.get("Net Profit", [])
        fy_eps = pl_rows.get("EPS in Rs", [])
        # Estimate latest valid shares from PAT / EPS (in Cr)
        shares_cr = None
        for i in range(len(fy_pat) - 1, -1, -1):
            if i < len(fy_eps) and fy_pat[i] is not None and fy_eps[i] is not None and fy_eps[i] > 0:
                shares_cr = fy_pat[i] / fy_eps[i]
                break
        if shares_cr is None or shares_cr <= 0:
            return None, 0, "Share count unavailable for historical P/B"

        bs_pubs = bs.get("pub_dates", [])
        nw_points: list[tuple[date, float]] = []
        for i, pd_str in enumerate(bs_pubs):
            if pd_str and i < len(eq) and i < len(res) and eq[i] is not None and res[i] is not None:
                nw_points.append((date.fromisoformat(pd_str), (eq[i] + res[i]) / shares_cr))

        multiples: list[float] = []
        for dt_ts, px in monthly_px.items():
            dt_d = dt_ts.date()
            known_bv = [bv for pdate, bv in nw_points if pdate <= dt_d and bv > 0]
            if known_bv:
                multiples.append(float(px) / known_bv[-1])
        basis = "3Y month-end P/B history (point-in-time BVPS)"
    else:
        # Trailing P/E using then-known 4Q TTM EPS
        q = parsed_screener.get("quarters", {})
        q_eps = q.get("rows", {}).get("EPS in Rs", [])
        q_pubs = q.get("pub_dates", [])
        q_points: list[tuple[date, float]] = []
        for i, pd_str in enumerate(q_pubs):
            if pd_str and i < len(q_eps) and q_eps[i] is not None:
                q_points.append((date.fromisoformat(pd_str), float(q_eps[i])))

        multiples = []
        for dt_ts, px in monthly_px.items():
            dt_d = dt_ts.date()
            known_q = [e for pdate, e in q_points if pdate <= dt_d]
            if len(known_q) >= 4:
                ttm_eps = sum(known_q[-4:])
                if ttm_eps > 0:
                    multiples.append(float(px) / ttm_eps)
        basis = "3Y month-end P/E history (point-in-time TTM EPS)"

    if len(multiples) < min_obs:
        return None, len(multiples), f"Only {len(multiples)} valid multiple obs (<{min_obs})"

    cur_mult = multiples[-1]
    n = len(multiples)
    less = sum(1 for m in multiples if m < cur_mult)
    equal = sum(1 for m in multiples if math.isclose(m, cur_mult, rel_tol=1e-9))
    pct = 100.0 * (less + 0.5 * equal) / n
    inv_pct = max(0.0, min(100.0, 100.0 - pct))
    return inv_pct, n, basis


def compute_liquidity_proxies(
    close_series: pd.Series,
    vol_series: pd.Series,
) -> tuple[float | None, float | None, float | None]:
    """Compute (RVOL, ValueTrend, median_60d_traded_val_cr)."""
    if close_series.empty or vol_series.empty:
        return None, None, None
    df = pd.concat([close_series, vol_series], axis=1, keys=["c", "v"]).dropna()
    if len(df) < 80:
        med60 = compute_median_traded_value_cr(close_series, vol_series, 60)
        return None, None, med60

    val = df["c"] * df["v"]
    med60 = float((val.iloc[-60:] / 1e7).median())

    # RVOL: latest 5-day avg vol / preceding 60-day avg vol (exclude latest 5 days)
    v_recent5 = df["v"].iloc[-5:].mean()
    v_base60 = df["v"].iloc[-65:-5].mean()
    rvol = float(v_recent5 / v_base60) if v_base60 > 0 else None

    # ValueTrend: latest 20-day avg traded value / preceding 60-day avg traded value (exclude latest 20 days)
    val_recent20 = val.iloc[-20:].mean()
    val_base60 = val.iloc[-80:-20].mean()
    val_trend = float(val_recent20 / val_base60) if val_base60 > 0 else None

    return rvol, val_trend, med60


def rank_valuation_peers(
    stocks: pd.DataFrame, eligible: pd.Series, min_obs: int,
) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Rank a stock against eligible peers using the same valuation multiple."""
    scores = pd.Series(np.nan, index=stocks.index)
    groups = pd.Series("Unavailable", index=stocks.index)
    counts = pd.Series(0, index=stocks.index, dtype=int)
    peer_rows = stocks.loc[eligible & stocks["valMultiple"].notna()]
    lenders = peer_rows["sectorType"].isin(["bank", "nbfc"])

    # Start with the broader lender or non-lender pool, split by multiple.
    for (_, is_lender), peers in peer_rows.groupby(["valMetric", lenders]):
        groups.loc[peers.index] = "AMFI small-cap lenders" if is_lender else "AMFI small-cap non-lenders"
        counts.loc[peers.index] = len(peers)
        scores.loc[peers.index] = rank_percentile_avg(peers["valMultiple"], min_obs=min_obs, ascending=False)

    # Prefer the sector when it has enough valid observations of the same multiple.
    for (sector, _), peers in peer_rows.groupby(["sector", "valMetric"]):
        if sector not in ("Unclassified", "Other") and len(peers) >= min_obs:
            groups.loc[peers.index] = f"Sector: {sector}"
            counts.loc[peers.index] = len(peers)
            scores.loc[peers.index] = rank_percentile_avg(peers["valMultiple"], min_obs=min_obs, ascending=False)

    return scores, groups, counts


def compute_vlrt_snapshot(
    daily_prices: pd.DataFrame,
    daily_volumes: pd.DataFrame,
    benchmark_tri: pd.Series,
    master: dict[str, dict[str, Any]],
    screener_by_sym: dict[str, dict[str, Any]],
    top_down_payload: dict[str, Any],
    raw_regime_label: str,
    cfg: VlrtConfig,
    as_of_date: str | date | None = None,
    held_symbols: set[str] | None = None,
    suspended_symbols: set[str] | None = None,
    governance_blocked_symbols: set[str] | None = None,
    real_estate_evidence: dict[str, dict[str, Any]] | None = None,
    *,
    amfi_smallcap_isins: set[str],
    live_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run full cross-sectional VLRT scoring and decision engine."""
    cfg.validate()
    if daily_prices.empty or benchmark_tri.empty:
        raise ValueError(f"VLRT requires stock prices and {cfg.benchmark} observations")
    held_set = held_symbols or set()
    susp_set = suspended_symbols or set()
    gov_set = governance_blocked_symbols or set()
    re_ev = real_estate_evidence or {}

    regime = normalize_market_regime(raw_regime_label)
    market_score = MARKET_REGIME_SCORES.get(regime, 50.0)

    if as_of_date is not None:
        ref_ts = pd.Timestamp(as_of_date).normalize()
    else:
        ref_ts = min(pd.Timestamp(daily_prices.index.max()), pd.Timestamp(benchmark_tri.index.max())).normalize()
    ref_date_str = str(ref_ts.date())
    ref_date_obj = ref_ts.date()

    px_slice = daily_prices.loc[daily_prices.index.normalize() <= ref_ts]
    vol_slice = daily_volumes.loc[daily_volumes.index.normalize() <= ref_ts] if not daily_volumes.empty else pd.DataFrame()
    amfi_members = {
        sym for sym, meta in master.items()
        if meta.get("is_equity", True) and str(meta.get("isin") or "").strip().upper() in amfi_smallcap_isins
    }
    scored_symbols = (amfi_members | held_set) & set(px_slice.columns)
    weekly_stocks, weekly_bench = completed_weekly_frame(
        px_slice.loc[:, sorted(scored_symbols)], benchmark_tri, reference_date=ref_ts,
    )
    benchmark_label = BENCHMARK_LABELS.get(cfg.benchmark, cfg.benchmark)
    benchmark_basis = f"{benchmark_label} (stock series uses split/bonus-adjusted prices; stock dividends unavailable)"

    group_lookup = build_rrg_group_lookup(top_down_payload)

    # First pass: determine common universe eligibility + raw technicals, liquidity, fundamentals
    pre_rows: list[dict[str, Any]] = []
    eligible_counts_by_group: dict[str, dict[str, int]] = {
        "subIndustry": {},
        "industry": {},
        "sector": {},
    }

    all_symbols = sorted(scored_symbols & master.keys())
    for sym in all_symbols:
        meta = master[sym]
        if not meta.get("is_equity", True):
            continue
        if sym in susp_set or sym in gov_set:
            continue

        mcap_cr = meta.get("market_cap_cr")
        amfi_member = sym in amfi_members

        s_px = pd.to_numeric(px_slice[sym], errors="coerce").dropna()
        if len(s_px) < 220:
            continue
        cur_price = float(s_px.iloc[-1])

        s_vol = pd.to_numeric(vol_slice[sym], errors="coerce").dropna() if sym in vol_slice.columns else pd.Series(dtype=float)
        rvol, val_trend, med_val_cr = compute_liquidity_proxies(s_px, s_vol)
        liq_pass = (med_val_cr is not None and med_val_cr >= cfg.common.min_median_traded_val_cr)

        # Weekly RS12, RS6, PriorRS6 and Acceleration against the configured benchmark
        rs12 = rs6 = prior_rs6 = accel = None
        weekly_as_of = None
        rs_improving_daily = None
        if sym in weekly_stocks.columns and len(weekly_bench) >= 13:
            ws = pd.concat([weekly_stocks[sym], weekly_bench], axis=1, keys=["s", "b"]).dropna()
            if len(ws) >= 13:
                weekly_as_of = str(ws.index[-1].date())
                rel = ws["s"] / ws["b"]
                r_t = float(rel.iloc[-1])
                r_6 = float(rel.iloc[-7])
                r_12 = float(rel.iloc[-13])
                if r_6 > 0 and r_12 > 0:
                    rs12 = 100.0 * (r_t / r_12 - 1.0)
                    rs6 = 100.0 * (r_t / r_6 - 1.0)
                    prior_rs6 = 100.0 * (r_6 / r_12 - 1.0)
                    accel = rs6 - prior_rs6
                # Daily RS improving proxy for Pre-Stage 2
                rel_series = rel > rel.shift(4)
                rs_improving_daily = rel_series.reindex(s_px.index, method="ffill").fillna(False)

        st2_df = compute_strategy_stage2_series(
            s_px,
            rs_improving=rs_improving_daily,
            early_lookback=cfg.common.early_stage2_lookback_sessions,
            max_sma200_mult=cfg.common.early_stage2_max_sma200_mult,
            pre_max_below_pct=cfg.common.pre_stage2_max_below_sma200_pct,
        )
        st2 = summarize_stage2_latest(st2_df)

        sector_type = classify_sector_type(meta.get("sector"), meta.get("industry"), meta.get("sub_industry"))
        parsed_scr = screener_by_sym.get(sym)
        is_lender = sector_type in ("bank", "nbfc")
        fund = (
            extract_pit_metrics(parsed_scr, as_of_date=ref_date_obj, current_price=cur_price, is_lender=is_lender)
            if parsed_scr
            else {"consolidatedAvailable": False, "missingFields": ["screener_snapshot_unavailable"]}
        )

        # Common fundamental floor
        cons_ok = bool(fund.get("consolidatedAvailable"))
        rev_ok = True
        cfo_ok = True
        if cons_ok and not is_lender:
            ann_rev = fund.get("latestFySalesCr") or fund.get("ttmSalesCr")
            rev_ok = (ann_rev is not None and ann_rev >= cfg.common.min_annual_revenue_cr)
            fy_cfo = fund.get("latestFyCfoCr")
            cfo_ok = (fy_cfo is not None and fy_cfo > 0)

        common_pass = amfi_member and liq_pass and cons_ok and rev_ok and cfo_ok

        if common_pass and meta.get("classification_available"):
            for lvl, k in (("subIndustry", "sub_industry"), ("industry", "industry"), ("sector", "sector")):
                gv = meta.get(k)
                if gv and gv not in ("Unclassified", "Other"):
                    eligible_counts_by_group[lvl][gv] = eligible_counts_by_group[lvl].get(gv, 0) + 1

        # Valuation raw multiple
        val_mult = None
        val_metric = "P/B" if sector_type in ("bank", "nbfc", "real_estate") else "P/E"
        if cons_ok:
            if sector_type in ("bank", "nbfc"):
                pb = fund.get("pb")
                val_mult = pb if (pb is not None and pb > 0) else None
            elif sector_type == "real_estate":
                # Require explicit evidence on net debt/bookings/collections for real estate
                if sym in re_ev and fund.get("pb") is not None and fund.get("pb") > 0:
                    val_mult = fund.get("pb")
            else:
                pe = fund.get("pe")
                val_mult = pe if (pe is not None and pe > 0) else None

        own_inv_pct, own_obs, own_basis = compute_own_history_valuation_percentile(
            s_px, parsed_scr, sector_type, as_of_date=ref_date_obj, min_obs=cfg.min_own_history_obs
        )

        pre_rows.append(
            {
                "symbol": sym,
                "name": meta["name"],
                "sector": meta["sector"],
                "industry": meta["industry"],
                "subIndustry": meta["sub_industry"],
                "sectorType": sector_type,
                "marketCapCr": mcap_cr,
                "price": cur_price,
                "priceAsOf": str(s_px.index[-1].date()),
                "volumeAsOf": str(s_vol.index[-1].date()) if len(s_vol) and s_vol.iloc[-1] > 0 else None,
                "weeklyAsOf": weekly_as_of,
                "medTradedValCr": med_val_cr,
                "rvol": rvol,
                "valTrend": val_trend,
                "rs12": rs12,
                "rs6": rs6,
                "priorRs6": prior_rs6,
                "acceleration": accel,
                "stage": st2,
                "fund": fund,
                "valMultiple": val_mult,
                "valMetric": val_metric,
                "ownInvValPct": own_inv_pct,
                "ownValObs": own_obs,
                "ownValBasis": own_basis,
                "amfiMember": amfi_member,
                "liqPass": liq_pass,
                "consOk": cons_ok,
                "revOk": rev_ok,
                "cfoOk": cfo_ok,
                "commonPass": common_pass,
                "meta": meta,
            }
        )

    if not pre_rows:
        return {
            "strategy": "vlrt",
            "ruleVersion": cfg.config_version,
            "asOfDate": ref_date_str,
            "regime": regime,
            "rawRegimeLabel": raw_regime_label,
            "stage2Variant": cfg.common.stage2_variant,
            "benchmark": cfg.benchmark,
            "benchmarkBasis": benchmark_basis,
            "matchedAmfiEquities": len(amfi_members),
            "totalEvaluated": 0,
            "counts": {},
            "stocks": [],
        }

    df = pd.DataFrame(pre_rows)

    # Rank market factors among AMFI small caps that pass the traded-value floor.
    market_eligible = df["amfiMember"] & df["liqPass"]
    rvol_pct, vt_pct, rs12_pct, acc_pct = (
        rank_percentile_avg(df[column].where(market_eligible), min_obs=cfg.min_peer_obs)
        for column in ("rvol", "valTrend", "rs12", "acceleration")
    )

    valuation_eligible = df["commonPass"]
    if valuation_eligible.sum() < cfg.min_peer_obs:
        valuation_eligible = market_eligible
    peer_inv_pct, val_peer_scope, val_peer_count = rank_valuation_peers(df, valuation_eligible, cfg.min_peer_obs)

    # Finalize each stock
    out_stocks: list[dict[str, Any]] = []
    counts = {
        "ENTRY_SIGNAL": 0,
        "WATCH": 0,
        "HOLD": 0,
        "EXIT_PENDING": 0,
        "AWAITING_VALUATION": 0,
        "DATA_INCOMPLETE": 0,
        "NOT_ELIGIBLE": 0,
    }

    for idx, row in df.iterrows():
        sym = row["symbol"]
        fund = row["fund"]
        st2 = row["stage"]
        is_held = sym in held_set

        rrg_ctx = resolve_stock_rrg_group(
            row["meta"],
            group_lookup,
            eligible_counts_by_group,
            min_group_members=cfg.min_peer_obs,
        )
        priority = rrg_ctx["priority"]

        # Unclassified exception check
        rs12_rank = float(rs12_pct.loc[idx]) if pd.notna(rs12_pct.loc[idx]) else None
        acc_rank = float(acc_pct.loc[idx]) if pd.notna(acc_pct.loc[idx]) else None
        unclassified_qualifies = (
            priority == "Unclassified"
            and regime in (REGIME_RISK_ON, REGIME_MILD_RISK_ON)
            and rs12_rank is not None and rs12_rank >= cfg.min_unclassified_rank
            and acc_rank is not None and acc_rank >= cfg.min_unclassified_rank
        )

        # Factor scores (no neutral default for missing values!)
        p_inv = float(peer_inv_pct.loc[idx]) if pd.notna(peer_inv_pct.loc[idx]) else None
        o_inv = row["ownInvValPct"]
        v_score = (0.60 * p_inv + 0.40 * o_inv) if (p_inv is not None and pd.notna(o_inv)) else None

        rv_p = float(rvol_pct.loc[idx]) if pd.notna(rvol_pct.loc[idx]) else None
        vt_p = float(vt_pct.loc[idx]) if pd.notna(vt_pct.loc[idx]) else None
        l_score = (0.50 * rv_p + 0.50 * vt_p) if (rv_p is not None and vt_p is not None) else None

        if priority == "Unclassified":
            grp_score = GROUP_PRIORITY_SCORES["Unclassified"] if unclassified_qualifies else 0.0
        else:
            grp_score = GROUP_PRIORITY_SCORES.get(priority, 0.0)
        r_score = 0.50 * market_score + 0.50 * grp_score

        t_score = (0.60 * rs12_rank + 0.40 * acc_rank) if (rs12_rank is not None and acc_rank is not None) else None

        factors_complete = (v_score is not None and l_score is not None and t_score is not None)
        vlrt_score = (
            cfg.w_valuation * v_score
            + cfg.w_liquidity * l_score
            + cfg.w_risk_appetite * r_score
            + cfg.w_time * t_score
        ) if factors_complete else None

        # Fundamental safety gate
        safety_failures: list[str] = []
        missing_fields: list[str] = list(fund.get("missingFields", []))
        if not row["amfiMember"]:
            safety_failures.append("Outside the AMFI small-cap universe")
        if not row["liqPass"]:
            if row["medTradedValCr"] is None:
                missing_fields.append("median60dTradedValCr")
            else:
                safety_failures.append(f"Median daily trading value was INR {row['medTradedValCr']:.2f} crore. Needs INR {cfg.common.min_median_traded_val_cr:.1f} crore.")

        if row["consOk"]:
            if row["sectorType"] in ("bank", "nbfc"):
                if fund.get("ttmPatCr") is None or fund.get("ttmPatCr") <= 0:
                    safety_failures.append("Profit over the last 12 months must be positive")
                if fund.get("qSalesYoyPct") is None or fund.get("qSalesYoyPct") <= 0:
                    safety_failures.append("Quarterly revenue growth must be positive")
                if fund.get("qGnpaYoyDiffPp") is not None and fund["qGnpaYoyDiffPp"] > 0.25:
                    safety_failures.append(f"GNPA deteriorated (+{fund['qGnpaYoyDiffPp']:.2f}pp YoY)")
                if fund.get("roeLatestPct") is not None and fund["roeLatestPct"] <= 0:
                    safety_failures.append("Return on equity must be positive")
            else:
                if not row["revOk"]:
                    safety_failures.append(f"Annual revenue is below the minimum of INR {cfg.common.min_annual_revenue_cr:g} crore")
                if not row["cfoOk"]:
                    safety_failures.append("Operating cash flow for the last financial year must be positive")
                if fund.get("ttmPatCr") is None or fund.get("ttmPatCr") <= 0:
                    safety_failures.append("Profit over the last 12 months must be positive")
                if fund.get("qSalesYoyPct") is None:
                    missing_fields.append("qSalesYoyPct")
                elif fund["qSalesYoyPct"] <= 0:
                    safety_failures.append(f"Quarterly sales growth was {fund['qSalesYoyPct']:.1f}%. Needs to be positive.")
                if fund.get("qPatYoyPct") is None:
                    if fund.get("qTurnaroundFlag"):
                        safety_failures.append("Quarterly profit growth cannot be calculated from a prior loss")
                    else:
                        missing_fields.append("qPatYoyPct")
                elif fund["qPatYoyPct"] <= 0:
                    safety_failures.append(f"Quarterly profit growth was {fund['qPatYoyPct']:.1f}%. Needs to be positive.")
                ic = fund.get("interestCoverage")
                if ic is None:
                    missing_fields.append("interestCoverage")
                elif ic <= cfg.min_interest_coverage:
                    safety_failures.append(f"Interest coverage was {ic:.2f}×. Needs to be above {cfg.min_interest_coverage:g}×.")

        valuation_basis = row["ownValBasis"]
        if pd.notna(o_inv):
            valuation_basis = "Current multiple or valuation peers unavailable"
            if p_inv is None and val_peer_count.loc[idx] > 0:
                valuation_basis = f"{row['valMetric']} peer group has {val_peer_count.loc[idx]} stocks. Needs {cfg.min_peer_obs}."
        if v_score is None:
            missing_fields.append(f"V ({valuation_basis})")
        if l_score is None:
            missing_fields.append("L (RVOL/ValueTrend)")
        if t_score is None:
            missing_fields.append("T (RS12/Acceleration)")

        # Entry gate checks
        gate_failures = list(safety_failures)
        signal = None
        if live_context is not None:
            signal = evaluate_live_candidate(
                live_context["market"], live_context["sectors"].get(row["sector"]),
                ref_date_str, row["priceAsOf"], row["volumeAsOf"], row["weeklyAsOf"],
                row["rs12"], row["acceleration"],
            )
            gate_failures.extend(signal["pending"])
        else:
            if regime == REGIME_RISK_OFF:
                gate_failures.append("Market regime is Risk-Off (no new entries)")
            elif regime == REGIME_NEUTRAL:
                if priority != "P1":
                    gate_failures.append(f"Neutral regime requires P1 group (got {priority})")
                if vlrt_score is not None and vlrt_score < cfg.min_vlrt_score_neutral_p1:
                    gate_failures.append(f"VLRT {vlrt_score:.1f} < {cfg.min_vlrt_score_neutral_p1:.0f} (Neutral P1 threshold)")
            else:
                if priority == "Other":
                    gate_failures.append("RRG group priority is Other (requires P1-P4)")
                elif priority == "Unclassified" and not unclassified_qualifies:
                    gate_failures.append("Unclassified stock requires RS12 & Accel rank >= 80")
                if vlrt_score is not None and vlrt_score < cfg.min_vlrt_score_risk_on:
                    gate_failures.append(f"VLRT {vlrt_score:.1f} < {cfg.min_vlrt_score_risk_on:.0f}")

        if v_score is not None and v_score < cfg.min_v_score:
            gate_failures.append(f"Value score {v_score:.2f}. Needs {cfg.min_v_score:g}.")
        if l_score is not None and l_score < cfg.min_l_score:
            gate_failures.append(f"Liquidity score {l_score:.2f}. Needs {cfg.min_l_score:g}.")
        if t_score is not None and t_score < cfg.min_t_score:
            gate_failures.append(f"Timing score {t_score:.2f}. Needs {cfg.min_t_score:g}.")
        if signal is None and row["rs12"] is not None and row["rs12"] <= 0:
            gate_failures.append(f"RS12 {row['rs12']:.1f}% <= 0%")
        if signal is None and row["acceleration"] is not None and row["acceleration"] <= 0:
            gate_failures.append(f"Acceleration {row['acceleration']:.1f} <= 0")

        mandatory_complete = (len(missing_fields) == 0 and factors_complete)
        setup_pass = (mandatory_complete and len(gate_failures) == 0)

        # State machine
        if is_held:
            status = "EXIT_PENDING" if st2["belowSma200"] else "HOLD"
        elif v_score is None and l_score is not None and t_score is not None:
            status = "AWAITING_VALUATION"
        elif not mandatory_complete:
            status = "DATA_INCOMPLETE"
        elif signal is not None:
            if setup_pass:
                status = "ENTRY_SIGNAL"
            elif row["commonPass"] and not safety_failures and (
                signal["trigger"] or st2["preStage2"] or st2["earlyStage2"]
            ):
                status = "WATCH"
            else:
                status = "NOT_ELIGIBLE"
        elif setup_pass and st2["earlyStage2"]:
            status = "ENTRY_SIGNAL"
        elif setup_pass and st2["preStage2"]:
            status = "WATCH"
        elif setup_pass:
            gate_failures.append(f"Stage is {st2['stageLabel']} (requires Early Stage 2)")
            status = "WATCH" if st2["preStage2"] else "NOT_ELIGIBLE"
        elif st2["preStage2"] and row["commonPass"] and len(safety_failures) == 0:
            status = "WATCH"
        else:
            status = "NOT_ELIGIBLE"

        score_breakdown = None
        if signal is not None:
            factor_inputs = {
                "V": (v_score, cfg.w_valuation, cfg.min_v_score, [p_inv, o_inv]),
                "L": (l_score, cfg.w_liquidity, cfg.min_l_score, [rv_p, vt_p]),
                "R": (r_score, cfg.w_risk_appetite, None, [market_score, grp_score]),
                "T": (t_score, cfg.w_time, cfg.min_t_score, [rs12_rank, acc_rank]),
            }
            score_breakdown = {}
            for key, (score, weight, minimum, inputs) in factor_inputs.items():
                score_breakdown[key] = {
                    "weightPct": round(weight * 100, 4),
                    "points": round(score * weight, 4) if score is not None else None,
                    "minimum": minimum,
                    "passes": bool(score >= minimum) if score is not None and minimum is not None else None,
                    "inputs": [round(float(value), 4) if pd.notna(value) else None for value in inputs],
                }

        counts[status] = counts.get(status, 0) + 1

        why_now_parts = []
        if status == "ENTRY_SIGNAL" and signal:
            why_now_parts.append(signal["trigger"]["text"])
        elif status == "ENTRY_SIGNAL":
            why_now_parts.append(f"Early Stage 2 + {priority} ({rrg_ctx['groupName']})")
            why_now_parts.append(f"VLRT {vlrt_score:.1f} (V:{v_score:.0f} L:{l_score:.0f} R:{r_score:.0f} T:{t_score:.0f})")
        elif status == "WATCH":
            why_now_parts.append(f"{st2['stageLabel']} · {priority}")
            if vlrt_score is not None:
                why_now_parts.append(f"VLRT {vlrt_score:.1f}")
        elif status == "AWAITING_VALUATION":
            why_now_parts.append(valuation_basis)

        out_stocks.append(
            {
                "symbol": sym,
                "name": row["name"],
                "sector": row["sector"],
                "industry": row["industry"],
                "subIndustry": row["subIndustry"],
                "sectorType": row["sectorType"],
                "marketCapCr": round(row["marketCapCr"], 2) if row["marketCapCr"] is not None else None,
                "price": round(row["price"], 2),
                "sma200": st2["sma200"],
                "distSma200Pct": st2["distSma200Pct"],
                "stageLabel": st2["stageLabel"],
                "earlyStage2": st2["earlyStage2"],
                "preStage2": st2["preStage2"],
                "belowSma200": st2["belowSma200"],
                "status": status,
                "score": round(vlrt_score, 2) if vlrt_score is not None else None,
                "vScore": round(v_score, 2) if v_score is not None else None,
                "lScore": round(l_score, 2) if l_score is not None else None,
                "rScore": round(r_score, 2) if r_score is not None else None,
                "tScore": round(t_score, 2) if t_score is not None else None,
                "valMetric": row["valMetric"],
                "valMultiple": round(row["valMultiple"], 2) if row["valMultiple"] is not None else None,
                "valPeerScope": val_peer_scope.loc[idx],
                "valPeerCount": int(val_peer_count.loc[idx]),
                "ownValObs": row["ownValObs"],
                "rvol": round(row["rvol"], 2) if row["rvol"] is not None else None,
                "valTrend": round(row["valTrend"], 2) if row["valTrend"] is not None else None,
                "medTradedValCr": round(row["medTradedValCr"], 2) if row["medTradedValCr"] is not None else None,
                "rs12": round(row["rs12"], 2) if row["rs12"] is not None else None,
                "rs6": round(row["rs6"], 2) if row["rs6"] is not None else None,
                "acceleration": round(row["acceleration"], 2) if row["acceleration"] is not None else None,
                "rrgGrouping": rrg_ctx["groupingLevel"],
                "rrgGroupName": rrg_ctx["groupName"],
                "monthlyQuadrant": rrg_ctx["monthlyQuadrant"],
                "weeklyQuadrant": rrg_ctx["weeklyQuadrant"],
                "priority": priority,
                "whyNow": " · ".join(why_now_parts) if why_now_parts else None,
                **({"liveSignal": signal, "scoreBreakdown": score_breakdown} if signal is not None else {}),
                "lastSignalDate": ref_date_str,
                "latestQuarterPeriod": fund.get("latestQuarterPeriod"),
                "latestQuarterPubDate": fund.get("latestQuarterPubDate"),
                "latestFyPeriod": fund.get("latestFyPeriod"),
                "qSalesYoyPct": round(fund["qSalesYoyPct"], 2) if fund.get("qSalesYoyPct") is not None else None,
                "qPatYoyPct": round(fund["qPatYoyPct"], 2) if fund.get("qPatYoyPct") is not None else None,
                "qTurnaroundFlag": bool(fund.get("qTurnaroundFlag", False)),
                "interestCoverage": round(fund["interestCoverage"], 2) if fund.get("interestCoverage") is not None else None,
                "missingFields": missing_fields,
                "failedChecks": gate_failures,
                "ruleVersion": cfg.config_version,
            }
        )

    # Keep actionable rows first, then valuation candidates and other results.
    status_order = {
        "EXIT_PENDING": 0,
        "ENTRY_SIGNAL": 1,
        "HOLD": 2,
        "WATCH": 3,
        "AWAITING_VALUATION": 4,
        "NOT_ELIGIBLE": 5,
        "DATA_INCOMPLETE": 6,
    }
    out_stocks.sort(
        key=lambda r: (
            status_order.get(r["status"], 9),
            -(r["score"] if r["score"] is not None else -1.0),
            -(r["acceleration"] if r["acceleration"] is not None else -9999.0),
            -(r["medTradedValCr"] if r["medTradedValCr"] is not None else -1.0),
            r["symbol"],
        )
    )

    return {
        "strategy": "vlrt",
        "ruleVersion": cfg.config_version,
        "stage2Variant": cfg.common.stage2_variant,
        "asOfDate": ref_date_str,
        "regime": regime,
        "rawRegimeLabel": raw_regime_label,
        "benchmark": cfg.benchmark,
        "benchmarkBasis": benchmark_basis,
        "matchedAmfiEquities": len(amfi_members),
        "totalEvaluated": len(out_stocks),
        "counts": counts,
        "stocks": out_stocks,
    }

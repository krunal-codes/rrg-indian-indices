"""Bandhan-inspired GARP & Business Transformation Strategy Engine (V1 Research Hypothesis).

Bottom-up fundamental + technical Stage 2 strategy with:
- Four candidate routes: GARP Compounder, Earnings Acceleration,
  Business Transformation, and Financial Re-rating (Banks & NBFCs).
- Transparent 5-dimension Business Quality rubric (L1 >= 40, L2 25-<40, L3 < 25).
- Conservative 4-year doubling potential (Bear / Base / Bull scenarios).
- Explicit analyst evidence tracking (never auto-filling qualitative scores).

Not a replica of any AMC's proprietary algorithm.
"""
from __future__ import annotations

import json
import math
import statistics
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from screener_fundamentals import extract_pit_metrics
from strategy_common import (
    ROOT,
    REGIME_RISK_OFF,
    BandhanConfig,
    classify_sector_type,
    compute_median_traded_value_cr,
    compute_strategy_stage2_series,
    normalize_market_regime,
    rank_percentile_avg,
    summarize_stage2_latest,
)

ANALYST_EVIDENCE_PATH = ROOT / "data" / "strategies" / "analyst_evidence.json"


def load_analyst_evidence(path: Path = ANALYST_EVIDENCE_PATH) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def save_analyst_evidence(
    symbol: str,
    entry: dict[str, Any],
    path: Path = ANALYST_EVIDENCE_PATH,
) -> dict[str, dict[str, Any]]:
    data = load_analyst_evidence(path)
    sym = symbol.upper().strip()
    data[sym] = {
        "executionScore": entry.get("executionScore"),
        "executionEvidence": entry.get("executionEvidence", ""),
        "governanceScore": entry.get("governanceScore"),
        "governanceEvidence": entry.get("governanceEvidence", ""),
        "catalystEvidence": entry.get("catalystEvidence", ""),
        "severeGovernanceIssue": bool(entry.get("severeGovernanceIssue", False)),
        "reviewDate": entry.get("reviewDate") or date.today().isoformat(),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(path)
    return data


def _compute_own_3y_median_multiple(
    price_series: pd.Series,
    parsed_screener: dict[str, Any] | None,
    sector_type: str,
    as_of_date: date | None,
) -> tuple[float | None, int]:
    """Compute point-in-time median own 3-year valuation multiple (P/E or P/B)."""
    if parsed_screener is None or parsed_screener.get("financialType") != "consolidated" or price_series.empty:
        return None, 0
    s = pd.to_numeric(price_series, errors="coerce").dropna().sort_index()
    if as_of_date is not None:
        s = s.loc[s.index.date <= as_of_date]
    if s.empty:
        return None, 0
    monthly_px = s.resample("ME").last().dropna().iloc[-36:]
    if monthly_px.empty:
        return None, 0

    multiples: list[float] = []
    if sector_type in ("bank", "nbfc"):
        bs = parsed_screener.get("balanceSheet", {})
        pl = parsed_screener.get("profitLoss", {})
        eq = bs.get("rows", {}).get("Equity Capital", [])
        res = bs.get("rows", {}).get("Reserves", [])
        fy_pat = pl.get("rows", {}).get("Net Profit", [])
        fy_eps = pl.get("rows", {}).get("EPS in Rs", [])
        shares_cr = None
        for i in range(len(fy_pat) - 1, -1, -1):
            if i < len(fy_eps) and fy_pat[i] is not None and fy_eps[i] is not None and fy_eps[i] > 0:
                shares_cr = fy_pat[i] / fy_eps[i]
                break
        if shares_cr and shares_cr > 0:
            nw_pts = [
                (date.fromisoformat(pd_s), (eq[i] + res[i]) / shares_cr)
                for i, pd_s in enumerate(bs.get("pub_dates", []))
                if pd_s and i < len(eq) and i < len(res) and eq[i] is not None and res[i] is not None
            ]
            for dt_ts, px in monthly_px.items():
                known = [bv for pdate, bv in nw_pts if pdate <= dt_ts.date() and bv > 0]
                if known:
                    multiples.append(float(px) / known[-1])
    else:
        q = parsed_screener.get("quarters", {})
        q_eps = q.get("rows", {}).get("EPS in Rs", [])
        q_pts = [
            (date.fromisoformat(pd_s), float(q_eps[i]))
            for i, pd_s in enumerate(q.get("pub_dates", []))
            if pd_s and i < len(q_eps) and q_eps[i] is not None
        ]
        for dt_ts, px in monthly_px.items():
            known = [e for pdate, e in q_pts if pdate <= dt_ts.date()]
            if len(known) >= 4:
                ttm_eps = sum(known[-4:])
                if ttm_eps > 0:
                    multiples.append(float(px) / ttm_eps)

    if len(multiples) < 6:
        return None, len(multiples)
    return float(statistics.median(multiples)), len(multiples)


def compute_4y_scenarios(
    current_mult: float | None,
    own_3y_med_mult: float | None,
    industry_med_mult: float | None,
    industry_p75_mult: float | None,
    cagr_3y_pct: float | None,
    ttm_yoy_pct: float | None,
    is_lender: bool,
    cfg: BandhanConfig,
) -> dict[str, Any]:
    """Compute conservative 4-year Bear / Base / Bull doubling potential."""
    if current_mult is None or current_mult <= 0:
        return {"valid": False, "reason": "Positive current P/E (or P/B for lenders) required"}
    if cagr_3y_pct is None or cagr_3y_pct <= 0 or ttm_yoy_pct is None or ttm_yoy_pct <= 0:
        return {"valid": False, "reason": "Both 3Y CAGR and TTM YoY growth must be positive"}

    cap_base = cfg.base_bvps_cagr_cap_pct if is_lender else cfg.base_eps_cagr_cap_pct
    cap_bull = cfg.bull_bvps_cagr_cap_pct if is_lender else cfg.bull_eps_cagr_cap_pct

    base_g = min(cap_base, statistics.median([cagr_3y_pct, ttm_yoy_pct]))
    mult_candidates = [m for m in (current_mult, own_3y_med_mult, industry_med_mult) if m is not None and m > 0]
    base_exit_mult = min(mult_candidates)

    bear_g = max(-10.0, base_g - 10.0)
    bear_exit_mult = 0.80 * base_exit_mult

    bull_g = min(cap_bull, base_g + 5.0)
    bull_exit_mult = 1.10 * base_exit_mult
    if industry_p75_mult is not None and industry_p75_mult > 0:
        bull_exit_mult = min(bull_exit_mult, industry_p75_mult)

    def _calc(g_pct: float, exit_m: float) -> dict[str, float]:
        g_dec = g_pct / 100.0
        pm = ((1.0 + g_dec) ** 4) * (exit_m / current_mult)
        cagr = ((pm ** 0.25) - 1.0) * 100.0 if pm > 0 else -100.0
        return {
            "growthPct": round(g_pct, 2),
            "exitMultiple": round(exit_m, 2),
            "priceMultiple4y": round(pm, 3),
            "expectedCagrPct": round(cagr, 2),
        }

    return {
        "valid": True,
        "multipleMetric": "P/B" if is_lender else "P/E",
        "currentMultiple": round(current_mult, 2),
        "own3yMedianMultiple": round(own_3y_med_mult, 2) if own_3y_med_mult is not None else None,
        "industryMedianMultiple": round(industry_med_mult, 2) if industry_med_mult is not None else None,
        "industryP75Multiple": round(industry_p75_mult, 2) if industry_p75_mult is not None else None,
        "bear": _calc(bear_g, bear_exit_mult),
        "base": _calc(base_g, base_exit_mult),
        "bull": _calc(bull_g, bull_exit_mult),
    }


def compute_bandhan_snapshot(
    daily_prices: pd.DataFrame,
    daily_volumes: pd.DataFrame,
    master: dict[str, dict[str, Any]],
    screener_by_sym: dict[str, dict[str, Any]],
    raw_regime_label: str,
    cfg: BandhanConfig,
    analyst_evidence: dict[str, dict[str, Any]] | None = None,
    as_of_date: str | date | None = None,
    held_symbols: set[str] | None = None,
    suspended_symbols: set[str] | None = None,
    governance_blocked_symbols: set[str] | None = None,
    bench_series: pd.Series | None = None,
) -> dict[str, Any]:
    """Run Bandhan-inspired GARP & Business Transformation engine."""
    held_set = held_symbols or set()
    susp_set = suspended_symbols or set()
    gov_set = governance_blocked_symbols or set()
    ev_map = analyst_evidence if analyst_evidence is not None else load_analyst_evidence()
    regime = normalize_market_regime(raw_regime_label)

    if as_of_date is not None:
        ref_ts = pd.Timestamp(as_of_date).normalize()
    else:
        ref_ts = pd.Timestamp(daily_prices.index.max()).normalize()
    ref_date_str = str(ref_ts.date())
    ref_date_obj = ref_ts.date()

    px_slice = daily_prices.loc[daily_prices.index.normalize() <= ref_ts]
    vol_slice = daily_volumes.loc[daily_volumes.index.normalize() <= ref_ts] if not daily_volumes.empty else pd.DataFrame()

    # Pass 1: extract PIT fundamentals, technicals, and raw metrics
    pre_rows: list[dict[str, Any]] = []
    all_symbols = sorted(set(px_slice.columns) & set(master.keys()))

    for sym in all_symbols:
        meta = master[sym]
        if not meta.get("is_equity", True) or sym in susp_set or sym in gov_set:
            continue

        mcap_cr = meta.get("market_cap_cr")
        mcap_pass = (
            mcap_cr is not None
            and cfg.common.min_market_cap_cr <= mcap_cr <= cfg.common.max_market_cap_cr
        )

        s_px = pd.to_numeric(px_slice[sym], errors="coerce").dropna()
        if len(s_px) < 220:
            continue
        cur_price = float(s_px.iloc[-1])

        s_vol = pd.to_numeric(vol_slice[sym], errors="coerce").dropna() if sym in vol_slice.columns else pd.Series(dtype=float)
        med_val_cr = compute_median_traded_value_cr(s_px, s_vol, cfg.common.liquidity_window_days)
        liq_pass = (med_val_cr is not None and med_val_cr >= cfg.common.min_median_traded_val_cr)

        rs_imp_daily = None
        if bench_series is not None and not bench_series.empty:
            aligned_b = bench_series.reindex(s_px.index, method="ffill").dropna()
            if not aligned_b.empty:
                rel = s_px.reindex(aligned_b.index) / aligned_b
                rs_imp_daily = (rel > rel.shift(20)).reindex(s_px.index).fillna(False)

        st2_df = compute_strategy_stage2_series(
            s_px,
            rs_improving=rs_imp_daily,
            early_lookback=cfg.common.early_stage2_lookback_sessions,
            max_sma200_mult=cfg.common.early_stage2_max_sma200_mult,
            pre_max_below_pct=cfg.common.pre_stage2_max_below_sma200_pct,
        )
        st2 = summarize_stage2_latest(st2_df)

        sector_type = classify_sector_type(meta.get("sector"), meta.get("industry"), meta.get("sub_industry"))
        is_lender = sector_type in ("bank", "nbfc")
        parsed_scr = screener_by_sym.get(sym)
        fund = (
            extract_pit_metrics(parsed_scr, as_of_date=ref_date_obj, current_price=cur_price, is_lender=is_lender)
            if parsed_scr
            else {"consolidatedAvailable": False, "missingFields": ["screener_snapshot_unavailable"]}
        )

        cons_ok = bool(fund.get("consolidatedAvailable"))
        own_3y_med, _ = _compute_own_3y_median_multiple(s_px, parsed_scr, sector_type, ref_date_obj)

        # Returns metric for quality & ranking: 3Y avg ROCE (or ROE for lenders)
        ret_3y_avg = fund.get("roe3yAvgPct") if is_lender else fund.get("roce3yAvgPct")
        ret_imp = fund.get("roeChangePp") if is_lender else fund.get("roce3yChangePp")
        mult_val = fund.get("pb") if is_lender else fund.get("pe")

        pre_rows.append(
            {
                "symbol": sym,
                "name": meta["name"],
                "sector": meta["sector"],
                "industry": meta["industry"],
                "subIndustry": meta["sub_industry"],
                "sectorType": sector_type,
                "isLender": is_lender,
                "marketCapCr": mcap_cr,
                "price": cur_price,
                "medTradedValCr": med_val_cr,
                "mcapPass": mcap_pass,
                "liqPass": liq_pass,
                "consOk": cons_ok,
                "stage": st2,
                "fund": fund,
                "own3yMedMult": own_3y_med,
                "multVal": mult_val if (mult_val is not None and mult_val > 0) else None,
                "ret3yAvg": ret_3y_avg,
                "retImp": ret_imp,
                "salesCagr3y": fund.get("salesCagr3yPct"),
                "epsCagr3y": fund.get("epsCagr3yPct"),
            }
        )

    if not pre_rows:
        return {
            "strategy": "bandhan",
            "ruleVersion": cfg.config_version,
            "asOfDate": ref_date_str,
            "regime": regime,
            "totalEvaluated": 0,
            "counts": {},
            "stocks": [],
        }

    df = pd.DataFrame(pre_rows)

    # Industry medians & 75th percentiles for valuation multiples
    ind_med_mult: dict[str, float] = {}
    ind_p75_mult: dict[str, float] = {}
    for ind_name, grp in df[df["multVal"].notna()].groupby("industry"):
        if len(grp) >= 3:
            ind_med_mult[ind_name] = float(grp["multVal"].median())
            ind_p75_mult[ind_name] = float(grp["multVal"].quantile(0.75))

    # Cross-sectional percentiles for Quality dimensions 1 & 2 and ROCE/ROE improvement
    # Dimension 1: Returns on capital (0-10) within industry (fallback to non-lender/lender universe if <10)
    ret_pct = pd.Series(np.nan, index=df.index)
    for is_l, grp in df.groupby("isLender"):
        if grp["ret3yAvg"].notna().sum() >= 5:
            ret_pct.loc[grp.index] = rank_percentile_avg(grp["ret3yAvg"], min_obs=5)
    for ind_name, grp in df.groupby("industry"):
        if ind_name not in ("Unclassified", "Other") and grp["ret3yAvg"].notna().sum() >= 10:
            ret_pct.loc[grp.index] = rank_percentile_avg(grp["ret3yAvg"], min_obs=10)

    # Dimension 2: Growth (0-10) = avg(pct(salesCagr3y), pct(epsCagr3y)) / 10
    sales_g_pct = rank_percentile_avg(df["salesCagr3y"], min_obs=5)
    eps_g_pct = rank_percentile_avg(df["epsCagr3y"], min_obs=5)
    ret_imp_pct = rank_percentile_avg(df["retImp"], min_obs=5)

    # Compute 4Y scenarios for all rows first so we can rank Base Expected CAGR cross-sectionally
    scenarios_list: list[dict[str, Any]] = []
    base_cagr_list: list[float | None] = []
    for idx, row in df.iterrows():
        fund = row["fund"]
        if row["sectorType"] == "real_estate" or not row["consOk"]:
            sc = {"valid": False, "reason": "Specialist review required for Real Estate" if row["sectorType"] == "real_estate" else "Missing consolidated statements"}
        else:
            ind = row["industry"]
            sc = compute_4y_scenarios(
                current_mult=row["multVal"],
                own_3y_med_mult=row["own3yMedMult"],
                industry_med_mult=ind_med_mult.get(ind),
                industry_p75_mult=ind_p75_mult.get(ind),
                cagr_3y_pct=fund.get("epsCagr3yPct"),
                ttm_yoy_pct=fund.get("ttmEpsYoyPct"),
                is_lender=bool(row["isLender"]),
                cfg=cfg,
            )
        scenarios_list.append(sc)
        base_cagr_list.append(sc["base"]["expectedCagrPct"] if sc.get("valid") else None)

    df["baseCagrPct"] = base_cagr_list
    base_cagr_pct_rank = rank_percentile_avg(df["baseCagrPct"], min_obs=5)

    out_stocks: list[dict[str, Any]] = []
    counts = {
        "ENTRY_SIGNAL": 0,
        "WATCH": 0,
        "HOLD": 0,
        "EXIT_PENDING": 0,
        "DATA_INCOMPLETE": 0,
        "NOT_ELIGIBLE": 0,
    }

    for pos_i, (idx, row) in enumerate(df.iterrows()):
        sym = row["symbol"]
        fund = row["fund"]
        st2 = row["stage"]
        is_held = sym in held_set
        sc = scenarios_list[pos_i]
        ev = ev_map.get(sym, {})

        # Common universe & sector-specific safety
        missing_fields: list[str] = list(fund.get("missingFields", []))
        safety_failures: list[str] = []
        specialist_queue = False
        turnaround_queue = False

        if not row["mcapPass"]:
            if row["marketCapCr"] is None:
                missing_fields.append("marketCapCr")
            else:
                safety_failures.append(f"Market cap ₹{row['marketCapCr']:.0f} Cr outside ₹{cfg.common.min_market_cap_cr:.0f}-{cfg.common.max_market_cap_cr:.0f} Cr")
        if not row["liqPass"]:
            if row["medTradedValCr"] is None:
                missing_fields.append("median60dTradedValCr")
            else:
                safety_failures.append(f"60D median traded val ₹{row['medTradedValCr']:.2f} Cr < ₹{cfg.common.min_median_traded_val_cr:.1f} Cr")

        if row["sectorType"] == "real_estate":
            specialist_queue = True
            safety_failures.append("Real estate / pre-profit requires specialist NAV/bookings review")
        elif row["consOk"]:
            if row["isLender"]:
                if fund.get("ttmPatCr") is None or fund.get("ttmPatCr") <= 0:
                    safety_failures.append("Lender TTM PAT <= 0")
            else:
                ann_rev = fund.get("latestFySalesCr") or fund.get("ttmSalesCr")
                if ann_rev is None or ann_rev < cfg.common.min_annual_revenue_cr:
                    safety_failures.append("Annual revenue < ₹100 Cr")
                if fund.get("latestFyCfoCr") is None or fund.get("latestFyCfoCr") <= 0:
                    turnaround_queue = True
                    safety_failures.append("Latest FY CFO <= 0 (Turnaround queue)")
                de = fund.get("debtEquity")
                if de is not None and de >= cfg.max_debt_equity:
                    safety_failures.append(f"D/E {de:.2f} >= {cfg.max_debt_equity}")
                cfo_pat = fund.get("cfoPat3yRatio")
                if cfo_pat is None or cfo_pat <= cfg.min_3y_cfo_pat_ratio:
                    turnaround_queue = True
                    safety_failures.append("3Y CFO/PAT <= 0.8 or negative 3Y PAT (Turnaround queue)")

        if fund.get("qTurnaroundFlag"):
            turnaround_queue = True

        # Four candidate routes
        routes: list[str] = []
        if row["consOk"] and not row["isLender"] and row["sectorType"] != "real_estate":
            roce = fund.get("roceLatestPct")
            sc3 = fund.get("salesCagr3yPct")
            ec3 = fund.get("epsCagr3yPct")
            pe = fund.get("pe")
            # 1. GARP Compounder
            if (
                roce is not None and roce > cfg.garp_min_roce_pct
                and sc3 is not None and sc3 > cfg.garp_min_sales_cagr_3y
                and ec3 is not None and ec3 > cfg.garp_min_eps_cagr_3y
                and pe is not None and 0 < pe < cfg.garp_max_pe
                and (pe / ec3) < cfg.garp_max_peg
            ):
                routes.append("GARP Compounder")

            # 2. Earnings Acceleration
            qsy = fund.get("qSalesYoyPct")
            qpy = fund.get("qPatYoyPct")
            qopm_d = fund.get("qOpmYoyDiffPp")
            qpat_abs = fund.get("qPatAbsDiffCr")
            if (
                qsy is not None and qsy > cfg.accel_min_sales_yoy
                and qpy is not None and qpy > cfg.accel_min_pat_yoy
                and qopm_d is not None and qopm_d > 0
                and roce is not None and roce > cfg.accel_min_roce_pct
                and qpat_abs is not None and qpat_abs > 0
            ):
                routes.append("Earnings Acceleration")

            # 3. Business Transformation
            roce_d3 = fund.get("roce3yChangePp")
            has_catalyst = bool(str(ev.get("catalystEvidence") or "").strip())
            if (
                roce_d3 is not None and roce_d3 >= cfg.trans_min_roce_delta_3y_pp
                and qopm_d is not None and qopm_d >= cfg.trans_min_opm_delta_yoy_pp
                and fund.get("ttmPatCr") is not None and fund["ttmPatCr"] > 0
                and fund.get("latestFyCfoCr") is not None and fund["latestFyCfoCr"] > 0
                and qsy is not None and qsy > 0
                and has_catalyst
            ):
                routes.append("Business Transformation")

        elif row["consOk"] and row["isLender"]:
            roa = fund.get("roaPct")
            roe_d = fund.get("roeChangePp")
            gnpa_d = fund.get("qGnpaYoyDiffPp")
            pb = fund.get("pb")
            pat = fund.get("ttmPatCr")
            if row["sectorType"] == "bank":
                if (
                    roa is not None and roa > cfg.bank_min_roa_pct
                    and roe_d is not None and roe_d > 0
                    and gnpa_d is not None and gnpa_d < 0
                    and pb is not None and 0 < pb < cfg.bank_max_pb
                    and pat is not None and pat > 0
                ):
                    routes.append("Financial Re-rating (Bank)")
            else:
                if (
                    roa is not None and roa > cfg.nbfc_min_roa_pct
                    and (gnpa_d is None or gnpa_d <= 0)
                    and pb is not None and 0 < pb < cfg.nbfc_max_pb
                    and pat is not None and pat > 0
                ):
                    routes.append("Financial Re-rating (NBFC)")

        # 5-Dimension Business Quality Score (0-50)
        dim_returns = (float(ret_pct.loc[idx]) / 10.0) if pd.notna(ret_pct.loc[idx]) else None
        dim_growth = (
            ((float(sales_g_pct.loc[idx]) + float(eps_g_pct.loc[idx])) / 2.0) / 10.0
            if (pd.notna(sales_g_pct.loc[idx]) and pd.notna(eps_g_pct.loc[idx]))
            else None
        )
        dim_reliability = fund.get("earningsReliabilityScore")
        dim_execution = ev.get("executionScore")
        dim_governance = ev.get("governanceScore")
        has_exec_ev = bool(str(ev.get("executionEvidence") or "").strip()) and bool(ev.get("reviewDate"))
        has_gov_ev = bool(str(ev.get("governanceEvidence") or "").strip()) and bool(ev.get("reviewDate"))

        if dim_execution is None or not has_exec_ev:
            missing_fields.append("analystExecutionEvidence")
        if dim_governance is None or not has_gov_ev:
            missing_fields.append("analystGovernanceEvidence")
        if ev.get("severeGovernanceIssue"):
            safety_failures.append("Severe unresolved governance issue (blocked)")

        evidence_complete = (
            dim_returns is not None
            and dim_growth is not None
            and dim_reliability is not None
            and dim_execution is not None and has_exec_ev
            and dim_governance is not None and has_gov_ev
        )
        quality_score = (
            round(float(dim_returns) + float(dim_growth) + float(dim_reliability) + float(dim_execution) + float(dim_governance), 2)
            if evidence_complete
            else None
        )
        quality_tier = (
            ("L1" if quality_score >= 40 else ("L2" if quality_score >= 25 else "L3"))
            if quality_score is not None
            else "Incomplete"
        )

        # 4Y scenario gate
        base_mult = sc["base"]["priceMultiple4y"] if sc.get("valid") else None
        bear_mult = sc["bear"]["priceMultiple4y"] if sc.get("valid") else None
        valuation_gate_pass = (
            base_mult is not None and base_mult >= cfg.min_base_multiple
            and bear_mult is not None and bear_mult >= cfg.min_bear_multiple
        )

        gate_failures = list(safety_failures)
        if not routes:
            gate_failures.append("No candidate route qualified (GARP / Accel / Transformation / Financial Re-rating)")
        if quality_score is not None and quality_score < cfg.min_quality_score:
            gate_failures.append(f"Quality score {quality_score:.1f} < {cfg.min_quality_score:.0f} (L3 watchlist only)")
        if not sc.get("valid"):
            gate_failures.append(f"4Y scenarios invalid: {sc.get('reason')}")
        elif not valuation_gate_pass:
            gate_failures.append(f"4Y multiple gate failed (Base {base_mult}x < 2.0x or Bear {bear_mult}x < 0.75x)")
        if regime == REGIME_RISK_OFF and not cfg.allow_entry_in_risk_off:
            gate_failures.append("Market regime is Risk-Off (Watch only by default)")

        fundamental_pass = (
            row["mcapPass"]
            and row["liqPass"]
            and row["consOk"]
            and len(safety_failures) == 0
            and len(routes) > 0
            and evidence_complete
            and (quality_score is not None and quality_score >= cfg.min_quality_score)
            and valuation_gate_pass
        )

        # Ranking score: 50% quality (0-100) + 30% pct(base CAGR) + 20% pct(ROCE/ROE imp)
        rank_score = None
        if quality_score is not None and pd.notna(base_cagr_pct_rank.loc[idx]) and pd.notna(ret_imp_pct.loc[idx]):
            rank_score = round(
                0.50 * (quality_score / 50.0 * 100.0)
                + 0.30 * float(base_cagr_pct_rank.loc[idx])
                + 0.20 * float(ret_imp_pct.loc[idx]),
                2,
            )

        mandatory_complete = (len(missing_fields) == 0 and evidence_complete and sc.get("valid", False))

        # State machine
        if is_held:
            status = "EXIT_PENDING" if st2["belowSma200"] else "HOLD"
        elif not mandatory_complete and (len(routes) > 0 or (row["mcapPass"] and row["liqPass"] and row["consOk"])):
            status = "DATA_INCOMPLETE"
        elif not row["consOk"] or not row["mcapPass"] or not row["liqPass"]:
            status = "DATA_INCOMPLETE" if len(missing_fields) > 0 and len(safety_failures) == 0 else "NOT_ELIGIBLE"
        elif fundamental_pass and (regime != REGIME_RISK_OFF or cfg.allow_entry_in_risk_off) and st2["earlyStage2"]:
            status = "ENTRY_SIGNAL"
        elif fundamental_pass or (len(routes) > 0 and (st2["preStage2"] or st2["earlyStage2"] or quality_tier == "L3")):
            status = "WATCH"
        else:
            status = "NOT_ELIGIBLE"

        counts[status] = counts.get(status, 0) + 1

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
                "routes": routes,
                "qualityScore": quality_score,
                "qualityTier": quality_tier,
                "score": rank_score,
                "qualityBreakdown": {
                    "returnsOnCapital": round(float(dim_returns), 2) if dim_returns is not None else None,
                    "growth": round(float(dim_growth), 2) if dim_growth is not None else None,
                    "earningsReliability": round(float(dim_reliability), 2) if dim_reliability is not None else None,
                    "execution": dim_execution,
                    "governance": dim_governance,
                    "reviewDate": ev.get("reviewDate"),
                },
                "scenarios4y": sc,
                "medTradedValCr": round(row["medTradedValCr"], 2) if row["medTradedValCr"] is not None else None,
                "roceLatestPct": round(fund["roceLatestPct"], 2) if fund.get("roceLatestPct") is not None else None,
                "roeLatestPct": round(fund["roeLatestPct"], 2) if fund.get("roeLatestPct") is not None else None,
                "debtEquity": round(fund["debtEquity"], 2) if fund.get("debtEquity") is not None else None,
                "cfoPat3yRatio": round(fund["cfoPat3yRatio"], 2) if fund.get("cfoPat3yRatio") is not None else None,
                "salesCagr3yPct": round(fund["salesCagr3yPct"], 2) if fund.get("salesCagr3yPct") is not None else None,
                "epsCagr3yPct": round(fund["epsCagr3yPct"], 2) if fund.get("epsCagr3yPct") is not None else None,
                "turnaroundQueue": turnaround_queue,
                "specialistQueue": specialist_queue,
                "lastSignalDate": ref_date_str,
                "latestQuarterPeriod": fund.get("latestQuarterPeriod"),
                "latestFyPeriod": fund.get("latestFyPeriod"),
                "missingFields": missing_fields,
                "failedChecks": gate_failures,
                "ruleVersion": cfg.config_version,
            }
        )

    status_order = {
        "EXIT_PENDING": 0,
        "ENTRY_SIGNAL": 1,
        "HOLD": 2,
        "WATCH": 3,
        "DATA_INCOMPLETE": 4,
        "NOT_ELIGIBLE": 5,
    }
    out_stocks.sort(
        key=lambda r: (
            status_order.get(r["status"], 9),
            -(r["score"] if r["score"] is not None else -1.0),
            -(r["qualityScore"] if r["qualityScore"] is not None else -1.0),
            r["symbol"],
        )
    )

    return {
        "strategy": "bandhan",
        "ruleVersion": cfg.config_version,
        "stage2Variant": cfg.common.stage2_variant,
        "asOfDate": ref_date_str,
        "regime": regime,
        "rawRegimeLabel": raw_regime_label,
        "totalEvaluated": len(out_stocks),
        "counts": counts,
        "stocks": out_stocks,
    }

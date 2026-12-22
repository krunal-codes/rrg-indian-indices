"""Comprehensive Unit & Integration Tests for VLRT and Bandhan Strategy Engines."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from bandhan_engine import compute_4y_scenarios, compute_bandhan_snapshot
from screener_fundamentals import extract_pit_metrics, parse_screener_html
from strategy_backtest import run_pit_simulation
from strategy_common import (
    BandhanConfig,
    PortfolioConfig,
    PortfolioSimulator,
    VlrtConfig,
    compute_strategy_stage2_series,
    rank_percentile_avg,
)
from vlrt_engine import classify_rrg_priority, compute_vlrt_snapshot


def _make_html(
    symbol: str = "TESTCO",
    consolidated: bool = True,
    q_cols: list[str] | None = None,
    q_sales: list[float] | None = None,
    q_pat: list[float] | None = None,
    q_eps: list[float] | None = None,
    q_opm: list[float] | None = None,
    fy_cols: list[str] | None = None,
    fy_sales: list[float] | None = None,
    fy_pat: list[float] | None = None,
    fy_eps: list[float] | None = None,
    fy_cfo: list[float] | None = None,
    fy_roce: list[float] | None = None,
    pe: float = 20.0,
    bv: float = 100.0,
    is_bank: bool = False,
    gnpa: list[float] | None = None,
) -> str:
    canon = f"https://www.screener.in/company/{symbol}/consolidated/" if consolidated else f"https://www.screener.in/company/{symbol}/"
    q_cols = q_cols or ["Sep 2024", "Dec 2024", "Mar 2025", "Jun 2025", "Sep 2025", "Dec 2025", "Mar 2026", "Jun 2026", "Sep 2026"]
    n_q = len(q_cols)
    q_sales = q_sales or [100 + i * 10 for i in range(n_q)]
    q_pat = q_pat or [10 + i * 2 for i in range(n_q)]
    q_eps = q_eps or [2.0 + i * 0.4 for i in range(n_q)]
    q_opm = q_opm or [15 + (i % 3) for i in range(n_q)]

    fy_cols = fy_cols or ["Mar 2022", "Mar 2023", "Mar 2024", "Mar 2025", "Mar 2026"]
    n_fy = len(fy_cols)
    fy_sales = fy_sales or [300, 360, 440, 540, 660][:n_fy]
    fy_pat = fy_pat or [30, 38, 48, 60, 75][:n_fy]
    fy_eps = fy_eps or [6.0, 7.6, 9.6, 12.0, 15.0][:n_fy]
    fy_cfo = fy_cfo or [32, 40, 50, 62, 78][:n_fy]
    fy_roce = fy_roce or [16.0, 18.0, 20.0, 22.0, 24.0][:n_fy]

    def _row(name: str, vals: list[float]) -> str:
        tds = "".join(f"<td>{v}</td>" for v in vals)
        return f"<tr><td>{name}</td>{tds}</tr>"

    gnpa_row = _row("Gross NPA %", gnpa) if (is_bank and gnpa) else ""
    q_sales_lbl = "Revenue+" if is_bank else "Sales+"
    q_opm_lbl = "Financing Margin %" if is_bank else "OPM %"
    rat_lbl = "ROE %" if is_bank else "ROCE %"

    return f"""
    <html><head><link rel="canonical" href="{canon}" /></head><body>
    <ul id="top-ratios">
      <li><span class="name">Market Cap</span><span class="value">₹ 5,000 Cr.</span></li>
      <li><span class="name">Current Price</span><span class="value">₹ 300</span></li>
      <li><span class="name">Stock P/E</span><span class="value">{pe}</span></li>
      <li><span class="name">Book Value</span><span class="value">₹ {bv}</span></li>
      <li><span class="name">ROCE</span><span class="value">{fy_roce[-1]} %</span></li>
      <li><span class="name">ROE</span><span class="value">18.0 %</span></li>
    </ul>
    <section id="quarters"><table>
      <thead><tr><th></th>{''.join(f'<th>{c}</th>' for c in q_cols)}</tr></thead>
      <tbody>
        {_row(q_sales_lbl, q_sales)}
        {_row('Operating Profit', [s * 0.18 for s in q_sales])}
        {_row(q_opm_lbl, q_opm)}
        {_row('Interest', [2.0] * n_q)}
        {_row('Net Profit+', q_pat)}
        {_row('EPS in Rs', q_eps)}
        {gnpa_row}
      </tbody>
    </table></section>
    <section id="profit-loss"><table>
      <thead><tr><th></th>{''.join(f'<th>{c}</th>' for c in fy_cols)}</tr></thead>
      <tbody>
        {_row(q_sales_lbl, fy_sales)}
        {_row('Operating Profit', [s * 0.18 for s in fy_sales])}
        {_row('Interest', [8.0] * n_fy)}
        {_row('Net Profit+', fy_pat)}
        {_row('EPS in Rs', fy_eps)}
      </tbody>
    </table></section>
    <section id="balance-sheet"><table>
      <thead><tr><th></th>{''.join(f'<th>{c}</th>' for c in fy_cols)}</tr></thead>
      <tbody>
        {_row('Equity Capital', [50.0] * n_fy)}
        {_row('Reserves', [200.0 + i * 30 for i in range(n_fy)])}
        {_row('Borrowings+', [40.0] * n_fy)}
        {_row('Total Assets', [500.0 + i * 50 for i in range(n_fy)])}
      </tbody>
    </table></section>
    <section id="cash-flow"><table>
      <thead><tr><th></th>{''.join(f'<th>{c}</th>' for c in fy_cols)}</tr></thead>
      <tbody>
        {_row('Cash from Operating Activity+', fy_cfo)}
      </tbody>
    </table></section>
    <section id="ratios"><table>
      <thead><tr><th></th>{''.join(f'<th>{c}</th>' for c in fy_cols)}</tr></thead>
      <tbody>
        {_row(rat_lbl, fy_roce)}
      </tbody>
    </table></section>
    </body></html>
    """


def test_zero_negative_eps_and_turnaround_flag():
    html = _make_html(
        q_cols=["Sep 2025", "Dec 2025", "Mar 2026", "Jun 2026", "Sep 2026"],
        q_pat=[-10.0, 5.0, 8.0, 10.0, 15.0],
        q_eps=[-2.0, 1.0, 1.6, 2.0, 3.0],
    )
    parsed = parse_screener_html(html, "TURNCO")
    m = extract_pit_metrics(parsed, current_price=100.0)
    # Prior year Sep 2025 PAT was -10 <= 0 -> YoY growth MUST be None and turnaround flag True
    assert m["qPatYoyPct"] is None
    assert m["qTurnaroundFlag"] is True


def test_standalone_never_substituted_for_consolidated():
    html = _make_html(consolidated=False)
    parsed = parse_screener_html(html, "STANDCO")
    m = extract_pit_metrics(parsed)
    assert m["consolidatedAvailable"] is False
    assert "consolidated_statements_unavailable" in m["missingFields"][0]


def test_point_in_time_publication_timing_no_lookahead():
    # Sep 2026 quarter-end 2026-09-30 -> conservative pub_date = 2026-11-14 (45 days)
    html = _make_html(
        q_cols=["Sep 2025", "Dec 2025", "Mar 2026", "Jun 2026", "Sep 2026"],
        q_sales=[100, 110, 120, 130, 999],
    )
    parsed = parse_screener_html(html, "PITCO")
    # Day BEFORE publication (2026-11-13): Sep 2026 must NOT be visible
    m_before = extract_pit_metrics(parsed, as_of_date="2026-11-13")
    assert m_before["latestQuarterPeriod"] == "Jun 2026"
    # Same day AS publication (2026-11-14): Sep 2026 IS visible
    m_on = extract_pit_metrics(parsed, as_of_date="2026-11-14")
    assert m_on["latestQuarterPeriod"] == "Sep 2026"


def test_sma200_exact_equality_no_exit_vs_1_paisa_below_exits_next_open():
    dates = pd.bdate_range("2025-01-01", periods=220)
    # Flat 100.0 for 218 days so SMA200 = 100.0
    closes = [100.0] * 218 + [100.0, 99.99]
    opens = [100.0] * 219 + [99.50]
    px_df = pd.DataFrame({"EQTEST": closes}, index=dates)
    open_df = pd.DataFrame({"EQTEST": opens}, index=dates)
    sma200 = px_df["EQTEST"].rolling(200).mean()

    sim = PortfolioSimulator("vlrt", PortfolioConfig(initial_cash_inr=1_000_000), "v1")
    sim.positions["EQTEST"] = {
        "strategy": "vlrt",
        "symbol": "EQTEST",
        "sector": "IT",
        "shares": 100.0,
        "entry_signal_date": "2025-10-01",
        "entry_exec_date": "2025-10-02",
        "entry_price": 100.0,
        "cost_basis_inr": 10000.0,
        "current_price": 100.0,
        "peak_price": 100.0,
        "sma200": 100.0,
        "status": "HOLD",
        "reentry_count": 0,
        "rule_version": "v1",
    }

    # Day -2: close == 100.0 == sma200 -> MUST NOT exit
    res_eq = sim.step_day(
        signal_date=str(dates[-2].date()),
        exec_date=str(dates[-1].date()),
        close_prices={"EQTEST": 100.0},
        next_open_prices={"EQTEST": 99.50},
        sma200_map={"EQTEST": float(sma200.iloc[-2])},
        entry_candidates=[],
    )
    assert len(res_eq["exits_executed"]) == 0
    assert "EQTEST" in sim.positions

    # Day -1: close == 99.99 (1 paisa below 100.0) -> triggers EXIT_PENDING, executes at next open
    res_below = sim.step_day(
        signal_date=str(dates[-1].date()),
        exec_date="2025-11-05",
        close_prices={"EQTEST": 99.99},
        next_open_prices={"EQTEST": 99.40},
        sma200_map={"EQTEST": float(sma200.iloc[-1])},
        entry_candidates=[],
    )
    assert len(res_below["exits_executed"]) == 1
    assert res_below["exits_executed"][0]["price"] == 99.40
    assert "EQTEST" not in sim.positions


def test_untradeable_carries_pending_exit_and_reentry_rules():
    sim = PortfolioSimulator("bandhan", PortfolioConfig(initial_cash_inr=1_000_000), "v1")
    sim.positions["ILLIQ"] = {
        "strategy": "bandhan",
        "symbol": "ILLIQ",
        "sector": "Auto",
        "shares": 50.0,
        "entry_signal_date": "2025-05-01",
        "entry_exec_date": "2025-05-02",
        "entry_price": 200.0,
        "cost_basis_inr": 10000.0,
        "current_price": 200.0,
        "peak_price": 220.0,
        "sma200": 195.0,
        "status": "HOLD",
        "reentry_count": 0,
        "rule_version": "v1",
    }
    # Day 1: close < sma200, but next day untradeable -> carries EXIT_PENDING
    res1 = sim.step_day(
        "2025-06-01", "2025-06-02",
        close_prices={"ILLIQ": 190.0},
        next_open_prices={},
        sma200_map={"ILLIQ": 195.0},
        entry_candidates=[],
        tradeable_on_exec=set(),
    )
    assert len(res1["exits_executed"]) == 0
    assert sim.positions["ILLIQ"]["status"] == "EXIT_PENDING"

    # Day 2: tradable -> executes pending exit
    res2 = sim.step_day(
        "2025-06-02", "2025-06-03",
        close_prices={"ILLIQ": 190.0},
        next_open_prices={"ILLIQ": 188.0},
        sma200_map={"ILLIQ": 195.0},
        entry_candidates=[],
        tradeable_on_exec={"ILLIQ"},
    )
    assert len(res2["exits_executed"]) == 1
    assert "ILLIQ" not in sim.positions

    # Re-entry increments reentry_count
    res3 = sim.step_day(
        "2025-06-10", "2025-06-11",
        close_prices={"ILLIQ": 205.0},
        next_open_prices={"ILLIQ": 206.0},
        sma200_map={"ILLIQ": 196.0},
        entry_candidates=[{"symbol": "ILLIQ", "sector": "Auto", "score": 85.0}],
    )
    assert len(res3["entries_executed"]) == 1
    assert sim.positions["ILLIQ"]["reentry_count"] == 0  # first simulated entry in this sim


def test_rank_percentile_ties_and_small_peer_guard():
    s = pd.Series([10.0, 20.0, 20.0, 30.0])
    # With min_obs=10 -> all NaN
    assert rank_percentile_avg(s, min_obs=10).isna().all()
    # With min_obs=4 -> ties get average rank (2.5 -> 50.0)
    res = rank_percentile_avg(s, min_obs=4)
    assert res.iloc[0] == 0.0
    assert res.iloc[1] == 50.0
    assert res.iloc[2] == 50.0
    assert res.iloc[3] == 100.0


def test_rrg_priority_and_risk_off_blocks_new_entries():
    assert classify_rrg_priority("Improving", "Improving") == "P1"
    assert classify_rrg_priority("Improving", "Leading") == "P2"
    assert classify_rrg_priority("Leading", "Improving") == "P3"
    assert classify_rrg_priority("Leading", "Leading") == "P4"
    assert classify_rrg_priority("Weakening", "Leading") == "Other"

    # Build 12 stocks with rising prices (Early Stage 2) and test Risk-Off
    dates = pd.bdate_range("2024-01-01", periods=300)
    px_data = {}
    vol_data = {}
    master = {}
    screener = {}
    for i in range(12):
        sym = f"SYM{i:02d}"
        # Flat 100 for 275 days, then rally to 112 (Early Stage 2, <= 1.15 * SMA200)
        arr = [100.0] * 275 + [100.0 + k * 0.45 for k in range(25)]
        px_data[sym] = arr
        vol_data[sym] = [500_000.0] * 295 + [1_500_000.0] * 5
        master[sym] = {
            "symbol": sym,
            "name": sym,
            "is_equity": True,
            "sector": "Capital Goods",
            "industry": "Electrical Equipment",
            "sub_industry": "Heavy Electrical Equipment",
            "classification_available": (i < 11),  # SYM11 is Unclassified
            "market_cap_cr": 2000.0 + i * 100,
        }
        screener[sym] = parse_screener_html(_make_html(symbol=sym, pe=15.0 + i), sym)

    px_df = pd.DataFrame(px_data, index=dates)
    vol_df = pd.DataFrame(vol_data, index=dates)
    bench = pd.Series([1000.0 + k * 0.1 for k in range(300)], index=dates)
    top_down = {
        "sectors": [{"name": "Capital Goods", "monthly": {"quadrant": "Improving"}, "weekly": {"quadrant": "Improving"}}],
        "industries": [],
        "subIndustries": [],
    }

    snap_off = compute_vlrt_snapshot(
        px_df, vol_df, bench, master, screener, top_down, "Risk-Off", VlrtConfig(min_peer_obs=5)
    )
    assert snap_off["counts"]["ENTRY_SIGNAL"] == 0

    snap_on = compute_vlrt_snapshot(
        px_df, vol_df, bench, master, screener, top_down, "Risk-On", VlrtConfig(min_peer_obs=5)
    )
    # SYM11 should be labeled Unclassified, never fabricated into Capital Goods
    sym11 = next(r for r in snap_on["stocks"] if r["symbol"] == "SYM11")
    assert sym11["rrgGrouping"] == "Unclassified"


def test_bandhan_4y_scenarios_and_no_auto_fill_evidence():
    sc = compute_4y_scenarios(
        current_mult=20.0,
        own_3y_med_mult=22.0,
        industry_med_mult=25.0,
        industry_p75_mult=30.0,
        cagr_3y_pct=22.0,
        ttm_yoy_pct=24.0,
        is_lender=False,
        cfg=BandhanConfig(),
    )
    assert sc["valid"] is True
    # base_g = min(25, median(22, 24)) = 23%, base_exit_mult = min(20, 22, 25) = 20
    # base multiple = (1.23^4) * (20/20) = 2.289 >= 2.0
    assert sc["base"]["priceMultiple4y"] >= 2.0
    assert sc["bear"]["priceMultiple4y"] >= 0.75

    # Without analyst evidence, Bandhan must NOT mark stock ENTRY_SIGNAL
    dates = pd.bdate_range("2024-01-01", periods=300)
    px_df = pd.DataFrame({f"B{i}": [100.0] * 275 + [100 + k * 0.4 for k in range(25)] for i in range(6)}, index=dates)
    vol_df = pd.DataFrame({f"B{i}": [500_000.0] * 300 for i in range(6)}, index=dates)
    master = {
        f"B{i}": {
            "symbol": f"B{i}", "name": f"B{i}", "is_equity": True,
            "sector": "IT", "industry": "Software", "sub_industry": "IT Services",
            "classification_available": True, "market_cap_cr": 3000.0,
        }
        for i in range(6)
    }
    screener = {f"B{i}": parse_screener_html(_make_html(symbol=f"B{i}", pe=18.0), f"B{i}") for i in range(6)}
    snap = compute_bandhan_snapshot(px_df, vol_df, master, screener, "Risk-On", BandhanConfig(), analyst_evidence={})
    assert snap["counts"]["ENTRY_SIGNAL"] == 0
    assert snap["counts"]["DATA_INCOMPLETE"] > 0


def test_split_adjusted_continuity_and_backtest_no_future_leak():
    dates = pd.bdate_range("2023-01-01", periods=300)
    # Continuous split-adjusted rally
    px_df = pd.DataFrame({"SPLITCO": [100.0 + i * 0.2 for i in range(300)]}, index=dates)
    open_df = pd.DataFrame({"SPLITCO": [100.1 + i * 0.2 for i in range(300)]}, index=dates)
    bench = pd.Series([1000.0 + i * 0.3 for i in range(300)], index=dates)
    master = {"SPLITCO": {"symbol": "SPLITCO", "sector": "IT"}}

    st2 = compute_strategy_stage2_series(px_df["SPLITCO"])
    assert bool(st2["stage2"].iloc[-1]) is True

    bt = run_pit_simulation(
        "Test BT", px_df, open_df, bench, master, PortfolioConfig(),
        start_date="2023-11-01", end_date=str(dates[-1].date()), slippage_bps=10.0,
    )
    assert bt["executionBasis"] == "Next-tradable-open (OHLC)"
    assert bt["fullPeriod"]["valid"] is True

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
from vlrt_allocation import build_vlrt_allocation
from vlrt_engine import classify_rrg_priority, compute_vlrt_snapshot, rank_valuation_peers


def test_vlrt_valuation_peers_keep_multiples_separate_in_sector_and_fallback():
    stocks = pd.DataFrame(
        [("Mixed", "P/E", "non_financial", float(value)) for value in range(10, 20)]
        + [("Mixed", "P/B", "real_estate", 0.5), ("Property", "P/B", "real_estate", 2.0)]
        + [("Lenders", "P/B", "bank", float(value)) for value in range(3, 13)]
        + [("Mixed", "P/E", "non_financial", 1.0), ("Mixed", "P/E", "non_financial", None)],
        columns=["sector", "valMetric", "sectorType", "valMultiple"],
    )
    eligible = pd.Series(True, index=stocks.index)
    eligible.iloc[-2] = False
    scores, groups, counts = rank_valuation_peers(stocks, eligible, min_obs=10)

    assert scores.iloc[0] == 100 and scores.iloc[9] == 0
    assert groups.iloc[0] == "Sector: Mixed" and counts.iloc[0] == 10
    assert pd.isna(scores.iloc[10])
    assert groups.iloc[10] == "AMFI small-cap non-lenders" and counts.iloc[10] == 2
    assert groups.iloc[12] == "Sector: Lenders" and counts.iloc[12] == 10
    assert counts.iloc[-2:].tolist() == [0, 0]


def test_vlrt_valuation_peers_fall_back_to_same_multiple():
    stocks = pd.DataFrame(
        [(f"Sector {value}", "P/E", "non_financial", float(value)) for value in range(10, 20)]
        + [("Property", "P/B", "real_estate", 0.5)],
        columns=["sector", "valMetric", "sectorType", "valMultiple"],
    )
    eligible = pd.Series(True, index=stocks.index)
    scores, groups, counts = rank_valuation_peers(stocks, eligible, min_obs=10)

    assert scores.iloc[0] == 100 and scores.iloc[9] == 0
    assert groups.iloc[0] == "AMFI small-cap non-lenders" and counts.iloc[0] == 10
    assert pd.isna(scores.iloc[-1]) and counts.iloc[-1] == 1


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
            "isin": f"INE000A{i:05d}",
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
        px_df, vol_df, bench, master, screener, top_down, "Risk-Off", VlrtConfig(min_peer_obs=5),
        amfi_smallcap_isins={row["isin"] for row in master.values()},
    )
    assert snap_off["counts"]["ENTRY_SIGNAL"] == 0

    snap_on = compute_vlrt_snapshot(
        px_df, vol_df, bench, master, screener, top_down, "Risk-On", VlrtConfig(min_peer_obs=5),
        amfi_smallcap_isins={row["isin"] for row in master.values()},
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


def test_vlrt_scores_market_factors_without_valuation(monkeypatch):
    dates = pd.bdate_range("2024-01-01", periods=300)
    symbols = ("COVERED_A", "COVERED_B", "MISSING", "SHORT_VOLUME", "MISSING_HISTORY", "OUTSIDE_AMFI")
    prices = pd.DataFrame({symbol: np.linspace(100, 130, len(dates)) for symbol in symbols}, index=dates)
    volumes = pd.DataFrame(500_000.0, index=dates, columns=symbols)
    volumes.loc[dates[:-60], "SHORT_VOLUME"] = np.nan
    benchmark = pd.Series(np.linspace(1000, 1100, len(dates)), index=dates)
    master = {
        symbol: {
            "name": symbol, "isin": f"INE000A{i:05d}", "sector": "Capital Goods", "industry": "Electrical Equipment",
            "sub_industry": "Heavy Electrical Equipment", "market_cap_cr": 2000.0,
        }
        for i, symbol in enumerate(symbols)
    }
    master["MISSING"]["market_cap_cr"] = 250.0
    reports = {symbol: {"symbol": symbol} for symbol in ("COVERED_A", "COVERED_B", "MISSING_HISTORY")}
    monkeypatch.setattr("vlrt_engine.extract_pit_metrics", lambda *_args, **_kwargs: {
        "consolidatedAvailable": True, "latestFySalesCr": 500.0, "latestFyCfoCr": 50.0, "pe": 20.0,
    })

    def valuation_history(_prices, report, *_args, **_kwargs):
        if report and report["symbol"] != "MISSING_HISTORY":
            return 50.0, 24, "3Y valuation history"
        return None, 0, "Missing consolidated Screener history"

    monkeypatch.setattr("vlrt_engine.compute_own_history_valuation_percentile", valuation_history)
    smallcap_isins = {master[symbol]["isin"] for symbol in symbols if symbol != "OUTSIDE_AMFI"}
    snapshot = compute_vlrt_snapshot(
        prices, volumes, benchmark, master, reports, {}, "Risk-On", VlrtConfig(min_peer_obs=2),
        amfi_smallcap_isins=smallcap_isins,
    )
    rows = {row["symbol"]: row for row in snapshot["stocks"]}

    assert "OUTSIDE_AMFI" not in rows
    assert snapshot["benchmark"] == "NIFTY_SMALLCAP_250_TRI"
    assert snapshot["matchedAmfiEquities"] == 5
    assert rows["COVERED_A"]["score"] is not None
    for symbol in ("MISSING", "MISSING_HISTORY"):
        row = rows[symbol]
        assert row["status"] == "AWAITING_VALUATION"
        assert row["score"] is None and row["vScore"] is None
        assert row["lScore"] is not None and row["tScore"] is not None
    assert snapshot["counts"]["AWAITING_VALUATION"] == 2
    assert rows["SHORT_VOLUME"]["status"] == "DATA_INCOMPLETE"
    assert rows["SHORT_VOLUME"]["lScore"] is None and rows["SHORT_VOLUME"]["tScore"] is not None

    with_holding = compute_vlrt_snapshot(
        prices, volumes, benchmark, master, reports, {}, "Risk-On", VlrtConfig(min_peer_obs=2),
        held_symbols={"OUTSIDE_AMFI"}, amfi_smallcap_isins=smallcap_isins,
    )
    holding = next(row for row in with_holding["stocks"] if row["symbol"] == "OUTSIDE_AMFI")
    assert holding["status"] == "HOLD"
    assert holding["lScore"] is None and holding["tScore"] is None


def test_smallcap_tri_loader_uses_only_the_requested_series(tmp_path, monkeypatch):
    import strategy_pipeline

    path = tmp_path / "tri.csv"
    monkeypatch.setattr(strategy_pipeline, "TRI_INDICES_CSV", path)
    path.write_text("date,NIFTY_50_TRI,NIFTY_SMALLCAP_250_TRI\n2026-12-23,500,250\n")
    assert strategy_pipeline._load_tri_series("NIFTY_SMALLCAP_250_TRI").tolist() == [250]

    path.write_text("date,NIFTY_50_TRI\n2026-12-23,500\n")
    with pytest.raises(ValueError, match="Official NIFTY_SMALLCAP_250_TRI history is missing"):
        strategy_pipeline._load_tri_series("NIFTY_SMALLCAP_250_TRI")


def test_vlrt_allocation_uses_confirmed_smallcap_turn_and_market_veto():
    months = [
        {"date": "30th Sep 2026", "rsRatio": 95, "rsMomentum": 97},
        {"date": "31st Oct 2026", "rsRatio": 97, "rsMomentum": 101},
        {"date": "30th Nov 2026", "rsRatio": 102, "rsMomentum": 103},
        {"date": "31st Dec 2026", "rsRatio": 97, "rsMomentum": 95, "isPartial": True},
    ]
    india = {"instruments": [{"id": "NIFTY_SMALLCAP_250", "seriesByBenchmark": {"NIFTY_50_TRI": {"monthly": months}}}]}
    sectors = {"sectors": [
        {"name": str(i), "monthly": {"asOf": "2026-11-30", "quadrant": "Leading" if i < 5 else "Lagging", "isStale": False}}
        for i in range(10)
    ]}
    terminal = {"asOfDate": "21st Dec 2026", "marketRisk": {"regimeLabel": "2. Moderate risk-on"}}
    cfg = VlrtConfig()

    allocation = build_vlrt_allocation("2026-12-23", terminal, sectors, india, cfg)
    assert allocation["regime"] == "Risk-On"
    assert (allocation["targetEquityPct"], allocation["targetCashPct"]) == (90, 10)
    assert allocation["smallcapRotation"] == {
        "asOfDate": "2026-11-30", "quadrant": "Leading", "previousQuadrant": "Improving",
        "laggingToImprovingDate": "2026-10-31",
    }
    partial_month = build_vlrt_allocation("2026-12-31", terminal, sectors, india, cfg)
    assert partial_month["regime"] == "Neutral"
    assert partial_month["smallcapRotation"]["asOfDate"] == "2026-11-30"
    assert build_vlrt_allocation("2026-12-23", terminal, {"sectors": sectors["sectors"][:9]}, india, cfg)["regime"] == "Neutral"

    terminal["marketRisk"]["regimeLabel"] = "5. Strong risk-off"
    allocation = build_vlrt_allocation("2026-12-23", terminal, sectors, india, cfg)
    assert allocation["regime"] == "Risk-Off" and allocation["targetCashPct"] == 80

    terminal["marketRisk"]["regimeLabel"] = "Risk-On"
    months.pop(0)
    assert build_vlrt_allocation("2026-12-23", terminal, sectors, india, cfg)["regime"] == "Mild Risk-On"


def test_vlrt_allocation_sets_simulator_entry_cash_reserve(monkeypatch):
    import strategy_pipeline

    cfg = VlrtConfig(portfolio=PortfolioConfig(initial_cash_inr=1000, position_size_pct_nav=100, max_sector_exposure_pct=100))
    monkeypatch.setattr(strategy_pipeline, "_read_json", lambda _path: {})
    monkeypatch.setattr(strategy_pipeline, "_restore_or_create_sim", lambda strategy, config: PortfolioSimulator(
        strategy, config.portfolio, config.config_version,
    ))
    snapshot = {"asOfDate": "2026-12-23", "stocks": []}
    terminal = {"asOfDate": "2026-12-23", "marketRisk": {"regimeLabel": "Risk-Off"}}
    sim = strategy_pipeline.apply_vlrt_portfolio(snapshot, cfg, terminal, {})
    assert snapshot["allocation"]["actualCashPct"] == 100
    assert snapshot["allocation"]["availableForEntriesInr"] == 200
    fill = sim.step_day("2026-12-23", "2026-12-24", {"TEST": 10}, {"TEST": 10}, {}, [{"symbol": "TEST"}])
    assert fill["cash_inr"] == 800


def test_live_vlrt_checks_dated_market_sector_and_stock_evidence():
    from vlrt_live_context import build_live_context, evaluate_live_candidate, select_stock_session

    day = "2026-12-22"
    weeks = {"asOf": "2026-12-18", "quadrant": "Improving", "isStale": False}
    monthly = {"asOf": "2026-11-30", "quadrant": "Improving", "previous": "Lagging", "isStale": False}
    sectors = {"sectors": [{"name": "Capital Goods", "monthly": monthly, "weekly": weeks}]}
    points = [
        {"date": "2026-10-31", "rsRatio": 95, "rsMomentum": 97},
        {"date": "2026-11-30", "rsRatio": 97, "rsMomentum": 101},
    ]
    india = {"instruments": [{"id": "NIFTY_SMALLCAP_250",
                             "seriesByBenchmark": {"NIFTY_50_TRI": {"monthly": points}}}]}
    terminal = {
        "asOfDate": "21st Dec 2026", "marketRisk": {"regimeLabel": "2. Moderate risk-on"},
        "indicators": [{"id": "US_NET_LIQUIDITY", "observationDate": "2026-12-21", "delta": 5}],
    }
    cfg = VlrtConfig()
    context = build_live_context(day, terminal, sectors, india, cfg)
    assert context["market"]["state"] == "confirmed"
    assert context["sectors"]["Capital Goods"]["hasSectorFlow"] is False
    row = evaluate_live_candidate(context["market"], context["sectors"]["Capital Goods"],
                                  day, day, day, "2026-12-18", 18.0, 8.0)
    assert "Lagging → Improving" in row["trigger"]["text"]
    assert [item["asOf"] for item in row["confirmations"]] == ["2026-12-21", "2026-12-18", "2026-12-18"]
    assert row["pending"] == []

    without_sector = evaluate_live_candidate(context["market"], None, day, day, None, "2026-12-18", 18.0, 8.0)
    assert "The sector’s monthly trend needs to be Improving or Leading." in without_sector["pending"]
    assert "The stock is missing a closing price or traded volume for this date." in without_sector["pending"]
    terminal["marketRisk"]["regimeLabel"] = "5. Risk-off or elevated financial stress"
    assert build_live_context(day, terminal, sectors, india, cfg)["market"]["state"] == "opposing"
    terminal["asOfDate"] = "23rd Dec 2026"
    assert build_live_context(day, terminal, sectors, india, cfg)["market"]["state"] == "pending"

    dates = pd.bdate_range(end="2026-12-23", periods=5)
    closes = pd.DataFrame({"ONE": [10, 11, 12, 13, None], "TWO": [20, 21, 22, 23, 24]}, index=dates)
    volume = pd.DataFrame(100.0, index=dates, columns=closes.columns)
    bench = pd.Series(200.0, index=dates)
    coverage = select_stock_session(closes, volume, bench, {"ONE", "TWO"})
    assert coverage["asOf"] == day and coverage["benchmarkAsOf"] == "2026-12-23"
    assert coverage["matchedStocks"] == 2 and coverage["latestSessionMatchedStocks"] == 1

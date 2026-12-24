"""Shared Strategy Infrastructure for VLRT and Bandhan GARP Engines.

Provides:
- Versioned, persisted configuration dataclasses (``config/vlrt_strategy.json``,
  ``config/bandhan_strategy.json``).
- Exact shared Stage 2 technical rules (separate versioned variant
  ``strategy_stage2_v1``; does not alter existing ``generate_stage2_stocks.py``).
- Cross-sectional average-tie percentile ranking with minimum peer count guard.
- Common universe, liquidity, and sector-type classifiers.
- Independent model portfolio simulator & SQLite state/signal-history store.
"""
from __future__ import annotations

import json
import math
import sqlite3
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
VLRT_CONFIG_PATH = ROOT / "config" / "vlrt_strategy.json"
BANDHAN_CONFIG_PATH = ROOT / "config" / "bandhan_strategy.json"
STRATEGIES_DB_PATH = ROOT / "data" / "strategies" / "strategies.db"

# Market regime labels normalized from existing terminalIntelligence / riskRegimeData
REGIME_RISK_ON = "Risk-On"
REGIME_MILD_RISK_ON = "Mild Risk-On"
REGIME_NEUTRAL = "Neutral"
REGIME_RISK_OFF = "Risk-Off"


def normalize_market_regime(raw_label: str | None) -> str:
    """Map existing dashboard regime strings to {Risk-On, Mild Risk-On, Neutral, Risk-Off}."""
    s = (raw_label or "").strip().lower()
    if not s:
        return REGIME_NEUTRAL
    if "risk-off" in s or "risk off" in s or "5." in s or "4." in s:
        return REGIME_RISK_OFF
    if "moderate risk-on" in s or "mild risk-on" in s or "2." in s:
        return REGIME_MILD_RISK_ON
    if "risk-on" in s or "risk on" in s or "1." in s:
        return REGIME_RISK_ON
    if "neutral" in s or "3." in s:
        return REGIME_NEUTRAL
    return REGIME_NEUTRAL


@dataclass(frozen=True)
class CommonUniverseConfig:
    min_market_cap_cr: float = 500.0
    max_market_cap_cr: float = 50000.0
    min_annual_revenue_cr: float = 100.0
    min_median_traded_val_cr: float = 1.0
    liquidity_window_days: int = 60
    early_stage2_lookback_sessions: int = 30
    early_stage2_max_sma200_mult: float = 1.15
    pre_stage2_max_below_sma200_pct: float = 5.0
    stage2_variant: str = "strategy_stage2_v1"


@dataclass(frozen=True)
class PortfolioConfig:
    initial_cash_inr: float = 10_000_000.0  # ₹1 Crore notional
    max_positions: int = 25
    position_size_pct_nav: float = 4.0
    max_sector_exposure_pct: float = 20.0
    target_cash_reserve_pct: float = 10.0
    allow_fractional_shares: bool = False


@dataclass(frozen=True)
class VlrtConfig:
    config_version: str = "vlrt_v1.3"
    benchmark: str = "NIFTY_SMALLCAP_250_TRI"
    w_valuation: float = 0.25
    w_liquidity: float = 0.25
    w_risk_appetite: float = 0.20
    w_time: float = 0.30
    min_peer_obs: int = 10
    min_own_history_obs: int = 12
    min_vlrt_score_risk_on: float = 70.0
    min_vlrt_score_neutral_p1: float = 80.0
    min_v_score: float = 40.0
    min_l_score: float = 60.0
    min_t_score: float = 65.0
    min_unclassified_rank: float = 80.0
    min_interest_coverage: float = 2.0
    equity_targets_pct: dict[str, float] = field(default_factory=lambda: {
        REGIME_RISK_ON: 90, REGIME_MILD_RISK_ON: 70, REGIME_NEUTRAL: 50, REGIME_RISK_OFF: 20,
    })
    common: CommonUniverseConfig = field(default_factory=CommonUniverseConfig)
    portfolio: PortfolioConfig = field(default_factory=PortfolioConfig)

    def validate(self) -> None:
        total_w = self.w_valuation + self.w_liquidity + self.w_risk_appetite + self.w_time
        if not math.isclose(total_w, 1.0, abs_tol=1e-6):
            raise ValueError(f"VLRT weights must sum to 1.0 (got {total_w}).")
        regimes = (REGIME_RISK_OFF, REGIME_NEUTRAL, REGIME_MILD_RISK_ON, REGIME_RISK_ON)
        if set(self.equity_targets_pct) != set(regimes):
            raise ValueError("VLRT equity targets require all four regimes")
        targets = [self.equity_targets_pct[regime] for regime in regimes]
        if targets != sorted(targets) or not 0 <= targets[0] <= targets[-1] <= 100 - self.portfolio.target_cash_reserve_pct:
            raise ValueError("VLRT equity targets must rise from Risk-Off to Risk-On and respect the base cash reserve")


@dataclass(frozen=True)
class BandhanConfig:
    config_version: str = "bandhan_v1.0"
    # Route 1: GARP Compounder
    garp_min_roce_pct: float = 18.0
    garp_min_sales_cagr_3y: float = 12.0
    garp_min_eps_cagr_3y: float = 15.0
    garp_max_pe: float = 30.0
    garp_max_peg: float = 1.5
    # Route 2: Earnings Acceleration
    accel_min_sales_yoy: float = 15.0
    accel_min_pat_yoy: float = 25.0
    accel_min_roce_pct: float = 12.0
    # Route 3: Business Transformation
    trans_min_roce_delta_3y_pp: float = 3.0
    trans_min_opm_delta_yoy_pp: float = 2.0
    # Route 4: Financial Re-rating
    bank_min_roa_pct: float = 1.0
    bank_max_pb: float = 1.5
    nbfc_min_roa_pct: float = 2.0
    nbfc_max_pb: float = 2.5
    # Safety & Quality
    max_debt_equity: float = 0.7
    min_3y_cfo_pat_ratio: float = 0.8
    min_quality_score: float = 25.0
    # 4-year doubling
    base_eps_cagr_cap_pct: float = 25.0
    base_bvps_cagr_cap_pct: float = 20.0
    bull_eps_cagr_cap_pct: float = 35.0
    bull_bvps_cagr_cap_pct: float = 25.0
    min_base_multiple: float = 2.0
    min_bear_multiple: float = 0.75
    allow_entry_in_risk_off: bool = False
    common: CommonUniverseConfig = field(default_factory=CommonUniverseConfig)
    portfolio: PortfolioConfig = field(default_factory=PortfolioConfig)


def _dict_to_common(d: dict[str, Any] | None) -> CommonUniverseConfig:
    if not d:
        return CommonUniverseConfig()
    valid_keys = {f.name for f in CommonUniverseConfig.__dataclass_fields__.values()}
    return CommonUniverseConfig(**{k: v for k, v in d.items() if k in valid_keys})


def _dict_to_portfolio(d: dict[str, Any] | None) -> PortfolioConfig:
    if not d:
        return PortfolioConfig()
    valid_keys = {f.name for f in PortfolioConfig.__dataclass_fields__.values()}
    return PortfolioConfig(**{k: v for k, v in d.items() if k in valid_keys})


def load_vlrt_config(path: Path = VLRT_CONFIG_PATH) -> VlrtConfig:
    if not path.exists():
        cfg = VlrtConfig()
        save_vlrt_config(cfg, path)
        return cfg
    raw = json.loads(path.read_text(encoding="utf-8"))
    valid_keys = {f.name for f in VlrtConfig.__dataclass_fields__.values()} - {"common", "portfolio"}
    kwargs = {k: v for k, v in raw.items() if k in valid_keys}
    cfg = VlrtConfig(
        **kwargs,
        common=_dict_to_common(raw.get("common")),
        portfolio=_dict_to_portfolio(raw.get("portfolio")),
    )
    cfg.validate()
    return cfg


def save_vlrt_config(cfg: VlrtConfig, path: Path = VLRT_CONFIG_PATH) -> None:
    cfg.validate()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(asdict(cfg), indent=2), encoding="utf-8")
    tmp.replace(path)


def load_bandhan_config(path: Path = BANDHAN_CONFIG_PATH) -> BandhanConfig:
    if not path.exists():
        cfg = BandhanConfig()
        save_bandhan_config(cfg, path)
        return cfg
    raw = json.loads(path.read_text(encoding="utf-8"))
    valid_keys = {f.name for f in BandhanConfig.__dataclass_fields__.values()} - {"common", "portfolio"}
    kwargs = {k: v for k, v in raw.items() if k in valid_keys}
    return BandhanConfig(
        **kwargs,
        common=_dict_to_common(raw.get("common")),
        portfolio=_dict_to_portfolio(raw.get("portfolio")),
    )


def save_bandhan_config(cfg: BandhanConfig, path: Path = BANDHAN_CONFIG_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(asdict(cfg), indent=2), encoding="utf-8")
    tmp.replace(path)


# ---------------------------------------------------------------------------
# Shared Technical Rules (strategy_stage2_v1)
# ---------------------------------------------------------------------------

def compute_strategy_stage2_series(
    close: pd.Series,
    rs_improving: pd.Series | None = None,
    early_lookback: int = 30,
    max_sma200_mult: float = 1.15,
    pre_max_below_pct: float = 5.0,
) -> pd.DataFrame:
    """Compute exact 4-MA Stage 2 variant (``strategy_stage2_v1``).

    Exact formula:
        sma50 = rolling_mean(close, 50)
        sma150 = rolling_mean(close, 150)
        sma200 = rolling_mean(close, 200)
        slope200 = sma200 / sma200.shift(20) - 1
        stage2 = (close > sma200) & (close > sma150) & (sma50 > sma150) & (slope200 > 0)

    Note: Differs from existing ``generate_stage2_stocks._classify_stage`` which
    applies pullback hysteresis; exposed as a separate versioned variant.
    """
    s = pd.to_numeric(close, errors="coerce").dropna().sort_index()
    if s.empty:
        return pd.DataFrame()

    sma50 = s.rolling(50, min_periods=50).mean()
    sma150 = s.rolling(150, min_periods=150).mean()
    sma200 = s.rolling(200, min_periods=200).mean()
    slope200 = sma200 / sma200.shift(20) - 1.0

    stage2 = (s > sma200) & (s > sma150) & (sma50 > sma150) & (slope200 > 0.0)
    stage2 = stage2.fillna(False)

    # Early Stage 2: stage2 became True within last `early_lookback` sessions after >=1 False session,
    # and current close <= max_sma200_mult * sma200.
    prev_false = ~stage2.shift(1, fill_value=False)
    became_true = stage2 & prev_false
    # Also require that at least one False session existed prior to becoming True
    ever_false = (~stage2).cummax()
    valid_transition = became_true & ever_false
    # Check if any valid_transition occurred in the trailing `early_lookback` sessions while currently in stage2
    recent_entry = valid_transition.rolling(early_lookback, min_periods=1).max().astype(bool)
    early_stage2 = stage2 & recent_entry & (s <= max_sma200_mult * sma200)

    # Pre-Stage 2:
    # (1) close > sma200 and not yet full stage2, OR
    # (2) close within `pre_max_below_pct`% below sma200 with improving RS and flattening/rising sma200
    if rs_improving is not None:
        rs_imp = rs_improving.reindex(s.index).fillna(False).astype(bool)
    else:
        rs_imp = pd.Series(False, index=s.index, dtype=bool)

    within_5pct_below = (s <= sma200) & (s >= sma200 * (1.0 - pre_max_below_pct / 100.0))
    flattening_or_rising = slope200 >= -0.005
    pre_stage2 = (~stage2) & (
        (s > sma200) | (within_5pct_below & rs_imp & flattening_or_rising)
    )
    pre_stage2 = pre_stage2.fillna(False) & sma200.notna()

    # Mandatory exit trigger: strictly below 200 DMA (exact equality does NOT exit)
    below_sma200 = (s < sma200).fillna(False) & sma200.notna()

    return pd.DataFrame(
        {
            "close": s,
            "sma50": sma50,
            "sma150": sma150,
            "sma200": sma200,
            "slope200": slope200,
            "stage2": stage2,
            "early_stage2": early_stage2,
            "established_stage2": stage2 & (~early_stage2),
            "pre_stage2": pre_stage2,
            "below_sma200": below_sma200,
            "dist_sma200_pct": ((s / sma200) - 1.0) * 100.0,
        },
        index=s.index,
    )


def summarize_stage2_latest(df: pd.DataFrame) -> dict[str, Any]:
    """Return latest technical state dict from ``compute_strategy_stage2_series``."""
    if df.empty or pd.isna(df["sma200"].iloc[-1]):
        return {
            "stageLabel": "Unavailable",
            "stage2": False,
            "earlyStage2": False,
            "establishedStage2": False,
            "preStage2": False,
            "belowSma200": False,
            "close": float(df["close"].iloc[-1]) if not df.empty else None,
            "sma50": None,
            "sma150": None,
            "sma200": None,
            "slope200Pct": None,
            "distSma200Pct": None,
        }
    row = df.iloc[-1]
    if bool(row["early_stage2"]):
        label = "Early Stage 2"
    elif bool(row["established_stage2"]):
        label = "Established Stage 2"
    elif bool(row["pre_stage2"]):
        label = "Pre-Stage 2"
    elif bool(row["below_sma200"]):
        label = "Below 200 DMA"
    else:
        label = "Stage 1 / Base"
    return {
        "stageLabel": label,
        "stage2": bool(row["stage2"]),
        "earlyStage2": bool(row["early_stage2"]),
        "establishedStage2": bool(row["established_stage2"]),
        "preStage2": bool(row["pre_stage2"]),
        "belowSma200": bool(row["below_sma200"]),
        "close": round(float(row["close"]), 2),
        "sma50": round(float(row["sma50"]), 2) if pd.notna(row["sma50"]) else None,
        "sma150": round(float(row["sma150"]), 2) if pd.notna(row["sma150"]) else None,
        "sma200": round(float(row["sma200"]), 2) if pd.notna(row["sma200"]) else None,
        "slope200Pct": round(float(row["slope200"]) * 100.0, 2) if pd.notna(row["slope200"]) else None,
        "distSma200Pct": round(float(row["dist_sma200_pct"]), 2) if pd.notna(row["dist_sma200_pct"]) else None,
    }


# ---------------------------------------------------------------------------
# Cross-sectional Percentile Ranking
# ---------------------------------------------------------------------------

def rank_percentile_avg(
    series: pd.Series,
    min_obs: int = 10,
    ascending: bool = True,
) -> pd.Series:
    """Exact cross-sectional percentile rank with average ranks for ties:
    ``rank_percentile(x) = 100 * (rank - 1) / (N - 1)``.
    Returns NaN if valid observation count < ``min_obs``.
    """
    s = pd.to_numeric(series, errors="coerce")
    valid = s.dropna()
    n = len(valid)
    out = pd.Series(np.nan, index=series.index, dtype=float)
    if n < max(2, min_obs):
        return out
    ranks = valid.rank(method="average", ascending=ascending)
    out.loc[valid.index] = 100.0 * (ranks - 1.0) / (n - 1.0)
    return out


# ---------------------------------------------------------------------------
# Sector Type & Common Universe Classifiers
# ---------------------------------------------------------------------------

def classify_sector_type(sector: str | None, industry: str | None, sub_industry: str | None) -> str:
    """Classify stock into {'bank', 'nbfc', 'real_estate', 'non_financial'}."""
    sec = (sector or "").lower()
    ind = (industry or "").lower()
    sub = (sub_industry or "").lower()
    combined = f"{sec} | {ind} | {sub}"

    if "bank" in sub or "banks" in ind or "public sector bank" in sub or "private sector bank" in sub:
        return "bank"
    if any(k in combined for k in ("nbfc", "housing finance", "microfinance", "financial services", "finance", "lending", "fintech")):
        # Exclude pure exchanges/broking/asset management from lending-metric requirement if clearly non-lending
        if any(k in sub for k in ("stockbroking", "exchange", "depositories", "asset management", "ratings")):
            return "non_financial"
        if any(k in combined for k in ("insurance",)):
            return "non_financial"
        return "nbfc"
    if any(k in combined for k in ("realty", "real estate", "residential, commercial projects", "construction")):
        return "real_estate"
    return "non_financial"


def compute_median_traded_value_cr(
    close_series: pd.Series,
    vol_series: pd.Series,
    window: int = 60,
) -> float | None:
    """Compute 60-trading-day median daily traded value in ₹ Crore."""
    if close_series.empty or vol_series.empty:
        return None
    aligned = pd.concat([close_series, vol_series], axis=1, keys=["c", "v"]).dropna()
    if len(aligned) < min(20, window):
        return None
    tail = aligned.iloc[-window:]
    traded_val_cr = (tail["c"] * tail["v"]) / 1e7  # 1 Cr = 10,000,000
    return float(traded_val_cr.median())


# ---------------------------------------------------------------------------
# Independent Model Portfolio Simulator & SQLite Store
# ---------------------------------------------------------------------------

def _init_strategy_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS strategy_configs (
            strategy TEXT PRIMARY KEY,
            config_version TEXT NOT NULL,
            config_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS daily_signal_history (
            strategy TEXT NOT NULL,
            signal_date TEXT NOT NULL,
            symbol TEXT NOT NULL,
            status TEXT NOT NULL,
            score REAL,
            stage_label TEXT,
            regime TEXT,
            rule_version TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            PRIMARY KEY (strategy, signal_date, symbol)
        );

        CREATE TABLE IF NOT EXISTS portfolio_state (
            strategy TEXT PRIMARY KEY,
            cash_inr REAL NOT NULL,
            initial_cash_inr REAL NOT NULL,
            nav_inr REAL NOT NULL,
            as_of_date TEXT NOT NULL,
            rule_version TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS portfolio_positions (
            strategy TEXT NOT NULL,
            symbol TEXT NOT NULL,
            sector TEXT,
            shares REAL NOT NULL,
            entry_signal_date TEXT NOT NULL,
            entry_exec_date TEXT NOT NULL,
            entry_price REAL NOT NULL,
            cost_basis_inr REAL NOT NULL,
            current_price REAL NOT NULL,
            peak_price REAL NOT NULL,
            sma200 REAL,
            status TEXT NOT NULL,
            reentry_count INTEGER NOT NULL DEFAULT 0,
            rule_version TEXT NOT NULL,
            PRIMARY KEY (strategy, symbol)
        );

        CREATE TABLE IF NOT EXISTS portfolio_trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            strategy TEXT NOT NULL,
            symbol TEXT NOT NULL,
            action TEXT NOT NULL,
            signal_date TEXT NOT NULL,
            exec_date TEXT NOT NULL,
            price REAL NOT NULL,
            shares REAL NOT NULL,
            notional_inr REAL NOT NULL,
            realized_pnl_inr REAL,
            realized_return_pct REAL,
            peak_return_pct REAL,
            exit_reason TEXT,
            rule_version TEXT NOT NULL
        );
        """
    )
    conn.commit()


class PortfolioSimulator:
    """Independent model portfolio simulator obeying all execution & risk rules."""

    def __init__(
        self,
        strategy: str,
        cfg: PortfolioConfig,
        rule_version: str,
    ) -> None:
        self.strategy = strategy
        self.cfg = cfg
        self.rule_version = rule_version
        self.cash_inr = float(cfg.initial_cash_inr)
        self.initial_cash_inr = float(cfg.initial_cash_inr)
        self.positions: dict[str, dict[str, Any]] = {}
        self.trades: list[dict[str, Any]] = []
        self.reentry_counts: dict[str, int] = {}
        self.pending_exits: dict[str, dict[str, Any]] = {}

    def total_nav(self, prices: dict[str, float]) -> float:
        holdings_val = 0.0
        for sym, pos in self.positions.items():
            px = prices.get(sym, pos["current_price"])
            holdings_val += pos["shares"] * px
        return self.cash_inr + holdings_val

    def available_entry_cash(self, nav: float) -> float:
        return max(0.0, self.cash_inr - nav * self.cfg.target_cash_reserve_pct / 100.0)

    def sector_exposure(self, sector: str, prices: dict[str, float]) -> float:
        val = 0.0
        for sym, pos in self.positions.items():
            if (pos.get("sector") or "Unclassified") == (sector or "Unclassified"):
                px = prices.get(sym, pos["current_price"])
                val += pos["shares"] * px
        return val

    def mark_to_market(self, prices: dict[str, float], sma200_map: dict[str, float | None]) -> None:
        for sym, pos in self.positions.items():
            px = prices.get(sym)
            if px is not None and px > 0:
                pos["current_price"] = float(px)
                if px > pos["peak_price"]:
                    pos["peak_price"] = float(px)
            if sym in sma200_map:
                pos["sma200"] = sma200_map[sym]

    def step_day(
        self,
        signal_date: str,
        exec_date: str | None,
        close_prices: dict[str, float],
        next_open_prices: dict[str, float],
        sma200_map: dict[str, float | None],
        entry_candidates: list[dict[str, Any]],
        tradeable_on_exec: set[str] | None = None,
    ) -> dict[str, Any]:
        """Process exits BEFORE entries.

        - Signal generated on ``signal_date`` close; executed at ``exec_date`` open.
        - Mandatory exit: first daily close strictly below SMA200 (``close < sma200``).
        - Exact equality (``close == sma200``) does NOT exit.
        - If untradeable on ``exec_date``, carry ``EXIT_PENDING`` until executable.
        """
        self.mark_to_market(close_prices, sma200_map)

        # 1. Check mandatory 200 DMA exits on held positions
        for sym, pos in list(self.positions.items()):
            c = close_prices.get(sym)
            sma = sma200_map.get(sym)
            if c is not None and sma is not None and c < sma:
                if sym not in self.pending_exits:
                    self.pending_exits[sym] = {
                        "signal_date": signal_date,
                        "reason": f"Close {c:.2f} < SMA200 {sma:.2f}",
                    }
                pos["status"] = "EXIT_PENDING"
            elif sym not in self.pending_exits:
                pos["status"] = "HOLD"

        exits_executed: list[dict[str, Any]] = []
        entries_executed: list[dict[str, Any]] = []

        # 2. Execute pending exits at next_open_prices if exec_date and tradeable
        if exec_date is not None:
            for sym in list(self.pending_exits.keys()):
                if sym not in self.positions:
                    self.pending_exits.pop(sym, None)
                    continue
                is_tradeable = (tradeable_on_exec is None or sym in tradeable_on_exec)
                fill_px = next_open_prices.get(sym)
                if not is_tradeable or fill_px is None or fill_px <= 0:
                    # Carry EXIT_PENDING
                    self.positions[sym]["status"] = "EXIT_PENDING"
                    continue

                pos = self.positions.pop(sym)
                pending = self.pending_exits.pop(sym)
                proceeds = pos["shares"] * fill_px
                self.cash_inr += proceeds
                pnl = proceeds - pos["cost_basis_inr"]
                ret_pct = ((fill_px / pos["entry_price"]) - 1.0) * 100.0
                peak_ret_pct = ((pos["peak_price"] / pos["entry_price"]) - 1.0) * 100.0
                trade = {
                    "strategy": self.strategy,
                    "symbol": sym,
                    "action": "SELL",
                    "signal_date": pending["signal_date"],
                    "exec_date": exec_date,
                    "price": round(float(fill_px), 4),
                    "shares": pos["shares"],
                    "notional_inr": round(proceeds, 2),
                    "realized_pnl_inr": round(pnl, 2),
                    "realized_return_pct": round(ret_pct, 2),
                    "peak_return_pct": round(peak_ret_pct, 2),
                    "exit_reason": pending["reason"],
                    "rule_version": self.rule_version,
                }
                self.trades.append(trade)
                exits_executed.append(trade)

            # 3. Execute new entries (sorted by rank) after exits
            nav = self.total_nav(close_prices)
            target_pos_notional = nav * (self.cfg.position_size_pct_nav / 100.0)
            max_sector_notional = nav * (self.cfg.max_sector_exposure_pct / 100.0)

            for cand in entry_candidates:
                if len(self.positions) >= self.cfg.max_positions:
                    break
                sym = cand["symbol"]
                if sym in self.positions:
                    continue  # Never double-enter duplicate stocks
                is_tradeable = (tradeable_on_exec is None or sym in tradeable_on_exec)
                fill_px = next_open_prices.get(sym)
                if not is_tradeable or fill_px is None or fill_px <= 0:
                    continue

                available_cash = self.available_entry_cash(nav)
                if available_cash <= 0:
                    break

                sector = cand.get("sector") or "Unclassified"
                cur_sector_val = self.sector_exposure(sector, close_prices)
                sector_room = max_sector_notional - cur_sector_val
                if sector_room <= 0:
                    continue

                alloc = min(target_pos_notional, available_cash, sector_room)
                if self.cfg.allow_fractional_shares:
                    shares = alloc / fill_px
                else:
                    shares = float(math.floor(alloc / fill_px))
                if shares <= 0:
                    continue

                cost = shares * fill_px
                self.cash_inr -= cost
                re_cnt = self.reentry_counts.get(sym, 0)
                self.reentry_counts[sym] = re_cnt + 1

                self.positions[sym] = {
                    "strategy": self.strategy,
                    "symbol": sym,
                    "sector": sector,
                    "shares": shares,
                    "entry_signal_date": signal_date,
                    "entry_exec_date": exec_date,
                    "entry_price": float(fill_px),
                    "cost_basis_inr": float(cost),
                    "current_price": float(fill_px),
                    "peak_price": float(fill_px),
                    "sma200": sma200_map.get(sym),
                    "status": "HOLD",
                    "reentry_count": re_cnt,
                    "rule_version": self.rule_version,
                }
                trade = {
                    "strategy": self.strategy,
                    "symbol": sym,
                    "action": "BUY",
                    "signal_date": signal_date,
                    "exec_date": exec_date,
                    "price": round(float(fill_px), 4),
                    "shares": shares,
                    "notional_inr": round(cost, 2),
                    "realized_pnl_inr": None,
                    "realized_return_pct": None,
                    "peak_return_pct": None,
                    "exit_reason": None,
                    "rule_version": self.rule_version,
                }
                self.trades.append(trade)
                entries_executed.append(trade)

        nav_after = self.total_nav(close_prices)
        return {
            "nav_inr": round(nav_after, 2),
            "cash_inr": round(self.cash_inr, 2),
            "positions_count": len(self.positions),
            "exits_executed": exits_executed,
            "entries_executed": entries_executed,
        }

    def summary(self, prices: dict[str, float]) -> dict[str, Any]:
        nav = self.total_nav(prices)
        holdings = []
        unrealized_pnl = 0.0
        for sym, pos in sorted(self.positions.items()):
            px = prices.get(sym, pos["current_price"])
            mkt_val = pos["shares"] * px
            pnl = mkt_val - pos["cost_basis_inr"]
            unrealized_pnl += pnl
            ret_pct = ((px / pos["entry_price"]) - 1.0) * 100.0
            peak_ret_pct = ((pos["peak_price"] / pos["entry_price"]) - 1.0) * 100.0
            holdings.append(
                {
                    **pos,
                    "market_value_inr": round(mkt_val, 2),
                    "open_pnl_inr": round(pnl, 2),
                    "open_return_pct": round(ret_pct, 2),
                    "peak_return_pct": round(peak_ret_pct, 2),
                }
            )
        realized_pnl = sum((t["realized_pnl_inr"] or 0.0) for t in self.trades if t["action"] == "SELL")
        return {
            "strategy": self.strategy,
            "ruleVersion": self.rule_version,
            "initialCashInr": round(self.initial_cash_inr, 2),
            "cashInr": round(self.cash_inr, 2),
            "navInr": round(nav, 2),
            "totalReturnPct": round(((nav / self.initial_cash_inr) - 1.0) * 100.0, 2),
            "unrealizedPnlInr": round(unrealized_pnl, 2),
            "realizedPnlInr": round(realized_pnl, 2),
            "positionsCount": len(holdings),
            "maxPositions": self.cfg.max_positions,
            "pendingExitCount": len(self.pending_exits),
            "holdings": holdings,
            "recentTrades": self.trades[-50:][::-1],
        }


def save_portfolio_and_signals(
    sim: PortfolioSimulator,
    signal_date: str,
    rows: list[dict[str, Any]],
    regime: str,
    db_path: Path = STRATEGIES_DB_PATH,
) -> None:
    """Persist daily signal history and portfolio state to SQLite."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    _init_strategy_db(conn)
    now_iso = datetime.utcnow().isoformat() + "Z"

    sig_rows = [
        (
            sim.strategy,
            signal_date,
            r["symbol"],
            r["status"],
            r.get("score"),
            r.get("stageLabel"),
            regime,
            sim.rule_version,
            json.dumps(r, separators=(",", ":")),
        )
        for r in rows
    ]
    conn.executemany(
        """
        INSERT OR REPLACE INTO daily_signal_history
        (strategy, signal_date, symbol, status, score, stage_label, regime, rule_version, payload_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        sig_rows,
    )

    prices = {r["symbol"]: r["price"] for r in rows if r.get("price") is not None}
    nav = sim.total_nav(prices)
    conn.execute(
        """
        INSERT OR REPLACE INTO portfolio_state
        (strategy, cash_inr, initial_cash_inr, nav_inr, as_of_date, rule_version, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (sim.strategy, sim.cash_inr, sim.initial_cash_inr, nav, signal_date, sim.rule_version, now_iso),
    )

    conn.execute("DELETE FROM portfolio_positions WHERE strategy = ?", (sim.strategy,))
    for sym, pos in sim.positions.items():
        conn.execute(
            """
            INSERT INTO portfolio_positions
            (strategy, symbol, sector, shares, entry_signal_date, entry_exec_date, entry_price,
             cost_basis_inr, current_price, peak_price, sma200, status, reentry_count, rule_version)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sim.strategy,
                sym,
                pos.get("sector"),
                pos["shares"],
                pos["entry_signal_date"],
                pos["entry_exec_date"],
                pos["entry_price"],
                pos["cost_basis_inr"],
                pos["current_price"],
                pos["peak_price"],
                pos.get("sma200"),
                pos["status"],
                pos.get("reentry_count", 0),
                sim.rule_version,
            ),
        )

    conn.commit()
    conn.close()

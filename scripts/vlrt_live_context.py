"""Dated market, sector and stock evidence for the live VLRT shortlist."""
from __future__ import annotations

from datetime import date
from math import isfinite
from typing import Any

import pandas as pd

from strategy_common import REGIME_MILD_RISK_ON, REGIME_RISK_OFF, REGIME_RISK_ON, VlrtConfig
from vlrt_allocation import SUPPORTIVE_QUADRANTS, QUADRANTS, _source_date, build_vlrt_allocation


def select_stock_session(prices: pd.DataFrame, volumes: pd.DataFrame, benchmark: pd.Series, symbols: set[str]) -> dict:
    """Avoid using a partially populated session as the universe-wide stock cutoff."""
    sessions = benchmark.dropna().sort_index().index[-5:]
    if not len(sessions):
        raise ValueError("VLRT needs official benchmark sessions")
    symbols = sorted(symbols.intersection(prices.columns, volumes.columns))
    closes = prices.reindex(index=sessions, columns=symbols)
    trades = volumes.reindex(index=sessions, columns=symbols)
    covered = (closes.gt(0) & closes.lt(float("inf")) & trades.gt(0) & trades.lt(float("inf"))).sum(axis=1)
    best = int(covered.max())
    if best == 0:
        raise ValueError("No AMFI stocks have paired close and volume observations in the latest five index sessions")
    selected = covered[covered * 5 >= best * 4].index[-1]
    return {"asOf": str(selected.date()), "benchmarkAsOf": str(sessions[-1].date()),
            "matchedStocks": int(covered.loc[selected]), "latestSessionMatchedStocks": int(covered.iloc[-1]),
            "bestRecentMatchedStocks": best}


def _number(value: Any) -> bool:
    return isinstance(value, (float, int)) and isfinite(value)


def _fresh(value: str | None, as_of: date, max_days: int) -> date | None:
    day = _source_date(value) or _source_date(value.replace("-", " ") if value else None)
    return day if day is not None and 0 <= (as_of - day).days <= max_days else None


def _evidence(text: str, day: date | str, source: str, direction: str) -> dict:
    return {"text": text, "asOf": str(day), "source": source, "direction": direction}


def _direction(value: float) -> str:
    return "supportive" if value > 0 else "opposing" if value < 0 else "mixed"


def _cash_flows(terminal: dict, day: date) -> list[dict]:
    by_category: dict[str, dict[date, float]] = {"FII/FPI": {}, "DII": {}}
    for row in (terminal.get("institutionalFlows") or {}).get("fiiDiiDaily", []):
        observed = _fresh(row.get("date"), day, 14)
        category, value = row.get("category"), row.get("netValueCr")
        if observed and category in by_category and _number(value):
            by_category[category][observed] = value
    evidence = []
    for category, dated in by_category.items():
        sessions = sorted(dated)[-5:]
        if len(sessions) == 5 and (day - sessions[-1]).days <= 7:
            total = sum(dated[session] for session in sessions)
            evidence.append(_evidence(f"{category} net buying over 5 sessions: INR {total:+,.0f} crore",
                                      sessions[-1], "NSE cash flows", _direction(total)))
    return evidence


def build_live_context(as_of: str, terminal: dict, top_down: dict, india_rrg: dict, cfg: VlrtConfig) -> dict:
    """Compute market and sector states before evaluating any individual stock."""
    day = date.fromisoformat(as_of)
    terminal_date = _source_date(terminal.get("asOfDate"))
    # A newer terminal snapshot cannot supply observations to an older stock snapshot.
    terminal = terminal if terminal_date and terminal_date <= day else {}
    plan = build_vlrt_allocation(as_of, terminal, top_down, india_rrg, cfg)
    rotation = plan["smallcapRotation"]
    risk = plan["marketRegime"]
    evidence = []
    missing = []
    trigger = None
    if rotation["quadrant"]:
        turn = rotation["laggingToImprovingDate"]
        label = (f"Smallcap 250 Lagging → Improving turn remains active ({turn})"
                 if turn else f"Smallcap 250 monthly rotation: {rotation['quadrant']}")
        point = _evidence(label, rotation["asOfDate"], "NSE Indices · monthly RRG-style",
                          "supportive" if rotation["quadrant"] in SUPPORTIVE_QUADRANTS else "opposing")
        evidence.append(point)
        if point["direction"] == "supportive":
            trigger = point
    else:
        missing.append("Completed Smallcap 250 monthly rotation")
    if risk:
        direction = "opposing" if risk == REGIME_RISK_OFF else (
            "supportive" if risk in (REGIME_RISK_ON, REGIME_MILD_RISK_ON) else "mixed"
        )
        evidence.append(_evidence(f"Broad market risk: {risk}", plan["marketAsOfDate"], "Market Risk", direction))
    else:
        missing.append("Current broad-market risk")
    risk_panel = terminal.get("marketRisk") or {}
    for item in risk_panel.get("globalStress", []) + risk_panel.get("indianStress", []):
        observed = _fresh(item.get("observationDate"), day, 7)
        if observed and item.get("id") in {"VIX", "INDIAVIX", "HY_OAS"} and _number(item.get("value")):
            evidence.append(_evidence(f"{item['name']}: {item['value']:.2f} {item['units']} ({item['status']})",
                                      observed, item.get("source") or "Market Risk", "context"))

    flows = _cash_flows(terminal, day)
    evidence.extend(flows)
    for category in ("FII/FPI", "DII"):
        if not any(item["text"].startswith(category) for item in flows):
            missing.append(f"Five dated {category} cash-flow sessions")
    # Domestic institutional buying is displayed separately from foreign risk appetite.
    liquidity = [item for item in flows if item["text"].startswith("FII/FPI")]
    net_liquidity = next((row for row in terminal.get("indicators", []) if row.get("id") == "US_NET_LIQUIDITY"), {})
    observed = _fresh(net_liquidity.get("observationDate"), day, 14)
    delta = net_liquidity.get("delta")
    if observed and _number(delta):
        fx = next((row for row in terminal.get("indicators", []) if row.get("id") == "INR=X"), {})
        # Use a dated exchange rate available on or before the liquidity reading.
        fx_series = list(fx.get("series", []))
        fx_series.append({"date": fx.get("observationDate"), "value": fx.get("latestValue")})
        quotes = [(entry["date"], entry["value"]) for entry in fx_series
                  if _fresh(entry.get("date"), observed, 7) and _number(entry.get("value")) and entry["value"] > 0]
        rate_date, rate = max(quotes, default=(None, None))
        change = "rose" if delta > 0 else "fell" if delta < 0 else "was flat"
        text = f"US net liquidity {change}"
        source = "FRED"
        if rate and delta:
            text += f" by about INR {abs(delta) * rate * 100:,.0f} crore"
            source += f" · converted at the {rate_date} exchange rate"
        point = _evidence(text, observed, source, _direction(delta))
        evidence.append(point)
        liquidity.append(point)
    else:
        missing.append("Current US net liquidity change")
    valuation = next((row for row in (terminal.get("marketRisk") or {}).get("valuations", [])
                      if row.get("index") == "NIFTY SMALLCAP 250" and _number(row.get("pe"))), None)
    # Index P/E is useful context. The level alone does not establish cheapness.
    if valuation and _fresh(terminal.get("asOfDate"), day, 7):
        evidence.append(_evidence(f"Smallcap 250 index P/E: {valuation['pe']:.2f}×", terminal_date,
                                  valuation.get("source") or "NSE Indices", "context"))
    else:
        missing.append("Current Smallcap 250 index valuation")

    confirmation = next((item for item in liquidity if item["direction"] == "supportive"), None)
    market = "opposing" if risk == REGIME_RISK_OFF or (rotation["quadrant"] and trigger is None) else "pending"
    if trigger and risk in (REGIME_RISK_ON, REGIME_MILD_RISK_ON) and confirmation:
        market = "confirmed"
    if market == "opposing":
        pending = "The market or small-cap index is too weak for a new entry."
    elif market == "pending":
        pending = "The small-cap index and market risk reading must be positive. Foreign buying or US liquidity must also improve."
    else:
        pending = None

    sector_flows = (terminal.get("institutionalFlows") or {}).get("nsdlSectorFpi") or {}
    flow_by_sector = {row["sector"].strip().casefold(): row for row in sector_flows.get("sectors", []) if row.get("sector")}
    sectors = {}
    for row in top_down.get("sectors", []):
        name = row.get("name")
        if not name:
            continue
        monthly, weekly = row.get("monthly") or {}, row.get("weekly") or {}
        mq, wq = monthly.get("quadrant"), weekly.get("quadrant")
        month_date = monthly.get("asOf")
        week_date = _fresh(weekly.get("asOf"), day, 10)
        sector_trigger = None
        sector_evidence = []
        if month_date == rotation["asOfDate"] and monthly.get("isStale") is False and mq in QUADRANTS:
            previous = monthly.get("previous")
            text = f"{name} monthly rotation: {mq}"
            if previous in QUADRANTS and previous != mq:
                text = f"{name} monthly rotation: {previous} → {mq}"
            point = _evidence(text, month_date, "NSE sector trend · monthly RRG-style",
                              "supportive" if mq in SUPPORTIVE_QUADRANTS else "opposing")
            sector_evidence.append(point)
            if mq in SUPPORTIVE_QUADRANTS:
                sector_trigger = point
        if week_date and week_date < day and weekly.get("isStale") is False and wq in QUADRANTS:
            sector_evidence.append(_evidence(f"{name} weekly rotation: {wq}", week_date,
                                             "NSE sector trend · weekly RRG-style",
                                             "supportive" if wq in SUPPORTIVE_QUADRANTS else "opposing"))
        flow = flow_by_sector.get(name.strip().casefold(), {})
        flow_end = _fresh(flow.get("latestFortnightEnd"), day, 35)
        net = flow.get("latestFortnightCr")
        if flow_end and _number(net):
            sector_evidence.append(_evidence(f"{name} net foreign buying over two weeks: INR {net:+,.0f} crore", flow_end,
                                             sector_flows.get("source") or "NSDL sector FPI", _direction(net)))
        sector_confirmation = next((item for item in sector_evidence if item is not sector_trigger and
                                    item["direction"] == "supportive"), None) if sector_trigger else None
        sectors[name] = {"trigger": sector_trigger, "confirmation": sector_confirmation,
                         "evidence": sector_evidence, "hasSectorFlow": bool(flow_end and _number(net))}
    return {"asOf": as_of, "market": {"state": market, "trigger": trigger, "confirmation": confirmation,
                                     "evidence": evidence, "missing": missing, "pending": pending},
            "sectors": sectors}


def evaluate_live_candidate(
    market: dict, sector: dict | None, as_of: str, price_date: str, volume_date: str | None,
    weekly_date: str | None, rs12: float | None, acceleration: float | None,
) -> dict:
    """Explain the observed confirmation chain and report any gaps."""
    sector = sector or {}
    trigger = sector.get("trigger") or market["trigger"]
    market_confirmation = market["confirmation"] if market["state"] == "confirmed" else None
    sector_confirmation = sector.get("confirmation") if sector.get("trigger") else None
    confirmations = [item for item in (market_confirmation, sector_confirmation) if item]
    pending = [market["pending"]] if market["pending"] else []
    if not sector.get("trigger"):
        pending.append("The sector’s monthly trend needs to be Improving or Leading.")
    elif not sector_confirmation:
        pending.append("The sector needs a positive weekly trend or net foreign buying.")
    if price_date != as_of or volume_date != as_of:
        pending.append("The stock is missing a closing price or traded volume for this date.")
    if weekly_date and _number(rs12) and _number(acceleration) and rs12 > 0 and acceleration > 0:
        confirmations.append(_evidence(f"The stock beat the index by {rs12:.2f}% over 12 weeks and gained {acceleration:.2f} percentage points of relative momentum",
                                       weekly_date, "Completed weeks vs Nifty Smallcap 250 TRI", "supportive"))
    else:
        pending.append("The stock needs to beat the index over 12 weeks and pick up speed.")
    return {"trigger": trigger, "confirmations": confirmations, "pending": pending}

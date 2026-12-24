"""Screener.in Consolidated Fundamentals Parser & Point-in-Time Store.

Parses cached Screener.in HTML snapshots (``data/business-fundamentals/raw/*.html.gz``)
into structured quarterly, annual, balance-sheet, cash-flow, and ratio series.

Strict data-integrity rules:
- Consolidated statements only; never silently substitute standalone.
- Growth is undefined (``None``) when the comparison denominator is <= 0.
- Loss-to-profit transitions are surfaced via ``turnaround_flag`` rather than % growth.
- Quarterly growth is YoY (same quarter prior year), never QoQ.
- Point-in-time filtering respects explicit ``publication_date`` when present, or
  applies a configurable conservative reporting lag from period-end (45 days for
  quarters, 60 days for March fiscal year-end) when exchange filing dates are absent.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import re
import sqlite3
from dataclasses import dataclass, asdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
RAW_SCREENER_DIR = ROOT / "data" / "business-fundamentals" / "raw"
PARSED_DB_PATH = ROOT / "data" / "strategies" / "fundamentals_parsed.db"

_MONTH_MAP = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}


def _clean_num(raw: str | None) -> float | None:
    if raw is None:
        return None
    s = str(raw).strip()
    if not s or s in ("-", "--", "—", "NA", "N/A", "nan", "None"):
        return None
    s = s.replace(",", "").replace("%", "").replace("₹", "").replace("Cr.", "").strip()
    try:
        v = float(s)
        return v if math.isfinite(v) else None
    except ValueError:
        return None


def _parse_period_end(label: str) -> date | None:
    """Convert Screener column header like 'Sep 2026' or 'Mar 2025' to month-end date."""
    s = re.sub(r"\s+", " ", label.strip())
    m = re.match(r"^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{4})", s)
    if not m:
        return None
    mon = _MONTH_MAP[m.group(1)]
    yr = int(m.group(2))
    if mon == 12:
        return date(yr, 12, 31)
    return date(yr, mon + 1, 1) - timedelta(days=1)


def _conservative_pub_date(period_end: date, is_annual: bool = False) -> date:
    """Conservative reporting lag when exact exchange filing date is absent.

    SEBI LODR allows 45 days for Q1-Q3 and 60 days for Q4/annual audited results.
    """
    lag = 60 if (is_annual or period_end.month == 3) else 45
    return period_end + timedelta(days=lag)


def _clean_row_name(raw: str) -> str:
    s = re.sub(r"\s+", " ", raw.strip())
    if s.endswith("+"):
        s = s[:-1].strip()
    if "CFO/EBITDA" in s:
        s = "CFO/EBITDA"
    return s


def _parse_table(soup: BeautifulSoup, section_id: str, is_annual: bool = False) -> dict[str, Any]:
    tbl = soup.select_one(f"#{section_id} table")
    if not tbl:
        return {"columns": [], "period_ends": [], "pub_dates": [], "is_ttm": [], "rows": {}}

    ths = [th.get_text(" ", strip=True) for th in tbl.select("thead th")]
    cols = ths[1:] if len(ths) > 1 else []
    period_ends: list[str | None] = []
    pub_dates: list[str | None] = []
    is_ttm: list[bool] = []
    for c in cols:
        c_clean = re.sub(r"\s+", " ", c.strip())
        if c_clean.upper() == "TTM":
            period_ends.append(None)
            pub_dates.append(None)
            is_ttm.append(True)
        else:
            pe = _parse_period_end(c_clean)
            period_ends.append(pe.isoformat() if pe else None)
            pub_dates.append(_conservative_pub_date(pe, is_annual=is_annual).isoformat() if pe else None)
            is_ttm.append(False)

    rows: dict[str, list[float | None]] = {}
    for tr in tbl.select("tbody tr"):
        tds = tr.select("td")
        if len(tds) < 2:
            continue
        rname = _clean_row_name(tds[0].get_text(" ", strip=True))
        if not rname or rname == "Raw PDF":
            continue
        vals = [_clean_num(td.get_text(" ", strip=True)) for td in tds[1 : 1 + len(cols)]]
        while len(vals) < len(cols):
            vals.append(None)
        rows[rname] = vals

    return {
        "columns": [re.sub(r"\s+", " ", c.strip()) for c in cols],
        "period_ends": period_ends,
        "pub_dates": pub_dates,
        "is_ttm": is_ttm,
        "rows": rows,
    }


def parse_screener_html(html: str, symbol: str, source_sha256: str = "", retrieved_on: str | None = None) -> dict[str, Any]:
    """Parse Screener.in HTML into a structured consolidated fundamentals dict."""
    soup = BeautifulSoup(html, "html.parser")
    canonical = (soup.select_one("link[rel=canonical]") or {}).get("href", "") or ""
    if "/consolidated" in canonical.lower():
        fin_type = "consolidated"
    elif canonical:
        fin_type = "standalone"
    else:
        fin_type = "unknown"

    top_ratios: dict[str, float | None] = {}
    for li in soup.select("#top-ratios li"):
        name_el = li.select_one(".name")
        val_el = li.select_one(".value")
        if not name_el or not val_el:
            continue
        k = re.sub(r"\s+", " ", name_el.get_text(" ", strip=True))
        v_txt = val_el.get_text(" ", strip=True)
        if k == "High / Low":
            continue
        top_ratios[k] = _clean_num(v_txt)

    # Extract Screener-reported Sales/Profit/ROE CAGR ranges if present
    cagr_ranges: dict[str, dict[str, str]] = {}
    for tbl in soup.select("#profit-loss table.ranges-table"):
        th = tbl.select_one("th")
        if not th:
            continue
        title = re.sub(r"\s+", " ", th.get_text(" ", strip=True))
        vals: dict[str, str] = {}
        for tr in tbl.select("tr"):
            tds = tr.select("td")
            if len(tds) == 2:
                vals[tds[0].get_text(" ", strip=True).rstrip(":")] = tds[1].get_text(" ", strip=True)
        cagr_ranges[title] = vals

    quarters = _parse_table(soup, "quarters", is_annual=False)
    profit_loss = _parse_table(soup, "profit-loss", is_annual=True)
    balance_sheet = _parse_table(soup, "balance-sheet", is_annual=True)
    cash_flow = _parse_table(soup, "cash-flow", is_annual=True)
    ratios = _parse_table(soup, "ratios", is_annual=True)

    return {
        "symbol": symbol.upper().strip(),
        "source": "Screener.in",
        "sourceUrl": canonical or f"https://www.screener.in/company/{symbol}/consolidated/",
        "sourceSha256": source_sha256,
        "retrievedOn": retrieved_on,
        "financialType": fin_type,
        "topRatios": top_ratios,
        "cagrRanges": cagr_ranges,
        "quarters": quarters,
        "profitLoss": profit_loss,
        "balanceSheet": balance_sheet,
        "cashFlow": cash_flow,
        "ratios": ratios,
    }


def _init_parsed_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS screener_parsed (
            symbol TEXT PRIMARY KEY,
            source_sha256 TEXT NOT NULL,
            financial_type TEXT NOT NULL,
            retrieved_on TEXT,
            payload_json TEXT NOT NULL,
            parsed_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


def load_all_screener_fundamentals(
    raw_dir: Path = RAW_SCREENER_DIR,
    db_path: Path = PARSED_DB_PATH,
    cache_json_path: Path | None = None,
) -> dict[str, dict[str, Any]]:
    """Load and incrementally parse all cached Screener.in consolidated HTML files."""
    if cache_json_path is None:
        cache_json_path = ROOT / "data" / "business-fundamentals" / "cache.json"

    retrieved_map: dict[str, str] = {}
    reported_source_hashes: dict[str, str] = {}
    if cache_json_path.exists():
        try:
            bf_cache = json.loads(cache_json_path.read_text(encoding="utf-8"))
            if isinstance(bf_cache, dict):
                for sym, entry in bf_cache.items():
                    if isinstance(entry, dict) and entry.get("retrievedOn"):
                        retrieved_map[sym.upper()] = str(entry["retrievedOn"])
                        digest = entry.get("sourceSha256")
                        if isinstance(digest, str) and re.fullmatch(r"[a-f0-9]{64}", digest):
                            reported_source_hashes[sym.upper()] = digest
        except Exception:
            pass

    if not raw_dir.exists():
        return {}

    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    _init_parsed_db(conn)

    existing_rows = {
        row[0]: (row[1], row[2])
        for row in conn.execute("SELECT symbol, source_sha256, payload_json FROM screener_parsed").fetchall()
    }

    results: dict[str, dict[str, Any]] = {}
    to_upsert: list[tuple[str, str, str, str | None, str, str]] = []
    now_iso = datetime.utcnow().isoformat() + "Z"

    # A filename hash does not encode observation time. Prefer the reported
    # snapshot's exact source when the cache identifies it.
    files_by_sym: dict[str, Path] = {}
    for p in sorted(raw_dir.glob("*.html.gz")):
        stem = p.name.removesuffix(".html.gz")
        symbol, separator, digest = stem.rpartition("-")
        if not separator or not re.fullmatch(r"[a-f0-9]{64}", digest):
            symbol = stem.split("-", 1)[0]
        sym = symbol.upper().strip()
        if sym:
            files_by_sym[sym] = p
    for sym, digest in reported_source_hashes.items():
        source = raw_dir / f"{sym}-{digest}.html.gz"
        if source.is_file():
            files_by_sym[sym] = source
        else:
            files_by_sym.pop(sym, None)

    for sym, path in files_by_sym.items():
        # Extract sha from filename if present: SYM-<sha256>.html.gz
        sha = path.name.removesuffix(".html.gz").rpartition("-")[2]
        if not re.fullmatch(r"[a-f0-9]{64}", sha):
            sha = ""

        cached = existing_rows.get(sym)
        if cached and sha and cached[0] == sha:
            try:
                results[sym] = json.loads(cached[1])
                continue
            except Exception:
                pass

        try:
            with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
                html = f.read()
        except OSError:
            continue

        if not sha:
            sha = hashlib.sha256(html.encode("utf-8", errors="replace")).hexdigest()
        parsed = parse_screener_html(html, sym, source_sha256=sha, retrieved_on=retrieved_map.get(sym))
        results[sym] = parsed
        to_upsert.append(
            (
                sym,
                sha,
                parsed["financialType"],
                parsed.get("retrievedOn"),
                json.dumps(parsed, separators=(",", ":")),
                now_iso,
            )
        )

    if to_upsert:
        conn.executemany(
            """
            INSERT OR REPLACE INTO screener_parsed
            (symbol, source_sha256, financial_type, retrieved_on, payload_json, parsed_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            to_upsert,
        )
        conn.commit()
    conn.close()
    return results


def _safe_growth_pct(curr: float | None, prev: float | None) -> tuple[float | None, bool]:
    """Compute YoY % growth. Returns (growth_pct_or_None, turnaround_flag).

    Strict rule:
    - If comparison denominator (prev) <= 0 or None, growth is undefined (None).
    - If prev < 0 and curr > 0, flag turnaround_flag = True.
    """
    if curr is None or prev is None:
        return None, False
    if prev <= 0:
        return None, (prev < 0 and curr > 0)
    return ((curr / prev) - 1.0) * 100.0, False


def _cagr_pct(end_val: float | None, start_val: float | None, years: int) -> float | None:
    if end_val is None or start_val is None or years <= 0:
        return None
    if start_val <= 0 or end_val <= 0:
        return None
    return ((end_val / start_val) ** (1.0 / years) - 1.0) * 100.0


def _filter_table_as_of(tbl: dict[str, Any], as_of_date: date | None, include_ttm: bool = True) -> dict[str, Any]:
    """Return a point-in-time slice of a parsed Screener table as of `as_of_date`."""
    cols = tbl.get("columns", [])
    pub_dates = tbl.get("pub_dates", [])
    is_ttm = tbl.get("is_ttm", [])
    keep_idx: list[int] = []
    for i, col in enumerate(cols):
        ttm_flag = is_ttm[i] if i < len(is_ttm) else (col.upper() == "TTM")
        if ttm_flag:
            if include_ttm and as_of_date is None:
                keep_idx.append(i)
            continue
        pd_str = pub_dates[i] if i < len(pub_dates) else None
        if as_of_date is not None:
            if pd_str is None:
                continue
            if date.fromisoformat(pd_str) > as_of_date:
                continue
        keep_idx.append(i)

    return {
        "columns": [cols[i] for i in keep_idx],
        "period_ends": [tbl["period_ends"][i] for i in keep_idx],
        "pub_dates": [pub_dates[i] for i in keep_idx],
        "is_ttm": [is_ttm[i] for i in keep_idx],
        "rows": {k: [v[i] for i in keep_idx] for k, v in tbl.get("rows", {}).items()},
    }


def _pick_row(rows: dict[str, list[float | None]], *candidates: str) -> list[float | None]:
    for c in candidates:
        if c in rows:
            return rows[c]
    return []


def extract_pit_metrics(
    parsed: dict[str, Any],
    as_of_date: str | date | None = None,
    current_price: float | None = None,
    is_lender: bool = False,
) -> dict[str, Any]:
    """Extract point-in-time fundamental metrics from a parsed Screener record.

    Never silently substitutes standalone when ``financialType != 'consolidated'``.
    """
    as_of_d: date | None = None
    if as_of_date is not None:
        as_of_d = date.fromisoformat(str(as_of_date)[:10]) if isinstance(as_of_date, str) else as_of_date

    fin_type = parsed.get("financialType", "unknown")
    if fin_type != "consolidated":
        return {
            "symbol": parsed.get("symbol"),
            "financialType": fin_type,
            "consolidatedAvailable": False,
            "asOfDate": as_of_d.isoformat() if as_of_d else None,
            "missingFields": [f"consolidated_statements_unavailable (found {fin_type})"],
        }

    q = _filter_table_as_of(parsed.get("quarters", {}), as_of_d, include_ttm=False)
    pl = _filter_table_as_of(parsed.get("profitLoss", {}), as_of_d, include_ttm=(as_of_d is None))
    bs = _filter_table_as_of(parsed.get("balanceSheet", {}), as_of_d, include_ttm=False)
    cf = _filter_table_as_of(parsed.get("cashFlow", {}), as_of_d, include_ttm=False)
    rat = _filter_table_as_of(parsed.get("ratios", {}), as_of_d, include_ttm=False)

    q_cols = q["columns"]
    q_rows = q["rows"]
    q_sales = _pick_row(q_rows, "Sales", "Revenue")
    q_pat = _pick_row(q_rows, "Net Profit")
    q_eps = _pick_row(q_rows, "EPS in Rs")
    q_opm = _pick_row(q_rows, "OPM %", "Financing Margin %")
    q_int = _pick_row(q_rows, "Interest")
    q_op = _pick_row(q_rows, "Operating Profit", "Financing Profit")
    q_gnpa = _pick_row(q_rows, "Gross NPA %")
    q_nnpa = _pick_row(q_rows, "Net NPA %")

    # TTM from last 4 quarters if available (safe for point-in-time)
    ttm_sales = None
    ttm_pat = None
    ttm_eps = None
    ttm_int = None
    ttm_op = None
    if len(q_cols) >= 4:
        s4 = q_sales[-4:]
        p4 = q_pat[-4:]
        e4 = q_eps[-4:]
        if len(s4) == 4 and all(x is not None for x in s4):
            ttm_sales = float(sum(s4))
        if len(p4) == 4 and all(x is not None for x in p4):
            ttm_pat = float(sum(p4))
        if len(e4) == 4 and all(x is not None for x in e4):
            ttm_eps = float(sum(e4))
        if len(q_int) >= 4 and all(x is not None for x in q_int[-4:]):
            ttm_int = float(sum(q_int[-4:]))
        if len(q_op) >= 4 and all(x is not None for x in q_op[-4:]):
            ttm_op = float(sum(q_op[-4:]))

    # Quarterly YoY comparisons (latest vs t-4)
    latest_q_period = q_cols[-1] if q_cols else None
    latest_q_pub = q["pub_dates"][-1] if q["pub_dates"] else None
    q_sales_yoy = None
    q_pat_yoy = None
    q_pat_abs_diff = None
    q_turnaround = False
    q_opm_now = q_opm[-1] if q_opm else None
    q_opm_yoy_diff = None
    q_gnpa_now = q_gnpa[-1] if q_gnpa else None
    q_gnpa_yoy_diff = None

    if len(q_cols) >= 5:
        q_sales_yoy, _ = _safe_growth_pct(q_sales[-1] if q_sales else None, q_sales[-5] if len(q_sales) >= 5 else None)
        p_now = q_pat[-1] if q_pat else None
        p_prev = q_pat[-5] if len(q_pat) >= 5 else None
        q_pat_yoy, q_turnaround = _safe_growth_pct(p_now, p_prev)
        if p_now is not None and p_prev is not None:
            q_pat_abs_diff = p_now - p_prev
        if len(q_opm) >= 5 and q_opm[-1] is not None and q_opm[-5] is not None:
            q_opm_yoy_diff = q_opm[-1] - q_opm[-5]
        if len(q_gnpa) >= 5 and q_gnpa[-1] is not None and q_gnpa[-5] is not None:
            q_gnpa_yoy_diff = q_gnpa[-1] - q_gnpa[-5]

    # TTM YoY EPS growth (last 4Q vs prior 4Q)
    ttm_eps_yoy = None
    if len(q_eps) >= 8 and all(x is not None for x in q_eps[-8:]):
        prev4 = sum(q_eps[-8:-4])
        curr4 = sum(q_eps[-4:])
        ttm_eps_yoy, _ = _safe_growth_pct(curr4, prev4)

    # Earnings reliability: last 8 quarters with positive PAT and YoY PAT growth
    reliable_q_count = 0
    reliable_q_eval = 0
    if len(q_pat) >= 5:
        max_k = min(8, len(q_pat) - 4)
        for offset in range(1, max_k + 1):
            idx = len(q_pat) - offset
            pn = q_pat[idx]
            pp = q_pat[idx - 4]
            if pn is not None and pp is not None:
                reliable_q_eval += 1
                g, _ = _safe_growth_pct(pn, pp)
                if pn > 0 and g is not None and g > 0:
                    reliable_q_count += 1

    # Annual P&L (exclude TTM column for FY indexing)
    pl_fy_idx = [i for i, flag in enumerate(pl["is_ttm"]) if not flag]
    pl_rows = pl["rows"]
    fy_sales = [_pick_row(pl_rows, "Sales", "Revenue")[i] for i in pl_fy_idx] if _pick_row(pl_rows, "Sales", "Revenue") else []
    fy_pat = [_pick_row(pl_rows, "Net Profit")[i] for i in pl_fy_idx] if _pick_row(pl_rows, "Net Profit") else []
    fy_eps = [_pick_row(pl_rows, "EPS in Rs")[i] for i in pl_fy_idx] if _pick_row(pl_rows, "EPS in Rs") else []
    fy_int = [_pick_row(pl_rows, "Interest")[i] for i in pl_fy_idx] if _pick_row(pl_rows, "Interest") else []
    fy_op = [_pick_row(pl_rows, "Operating Profit", "Financing Profit")[i] for i in pl_fy_idx] if _pick_row(pl_rows, "Operating Profit", "Financing Profit") else []

    latest_fy_sales = fy_sales[-1] if fy_sales else None
    latest_fy_pat = fy_pat[-1] if fy_pat else None
    latest_fy_period = pl["columns"][pl_fy_idx[-1]] if pl_fy_idx else None
    latest_fy_pub = pl["pub_dates"][pl_fy_idx[-1]] if pl_fy_idx else None

    sales_cagr_3y = _cagr_pct(fy_sales[-1], fy_sales[-4], 3) if len(fy_sales) >= 4 else None
    eps_cagr_3y = _cagr_pct(fy_eps[-1], fy_eps[-4], 3) if len(fy_eps) >= 4 else None

    # Interest coverage (Operating Profit / Interest)
    interest_coverage = None
    op_val = ttm_op if ttm_op is not None else (fy_op[-1] if fy_op else None)
    int_val = ttm_int if ttm_int is not None else (fy_int[-1] if fy_int else None)
    if op_val is not None and int_val is not None:
        if int_val > 0:
            interest_coverage = op_val / int_val
        elif op_val > 0 and int_val == 0:
            interest_coverage = 999.0  # debt-free / zero interest

    # Balance Sheet
    bs_rows = bs["rows"]
    eq_cap = _pick_row(bs_rows, "Equity Capital")
    reserves = _pick_row(bs_rows, "Reserves")
    borrowings = _pick_row(bs_rows, "Borrowings", "Borrowing")
    tot_assets = _pick_row(bs_rows, "Total Assets")

    net_worth = None
    debt_equity = None
    latest_assets = tot_assets[-1] if tot_assets else None
    if eq_cap and reserves and eq_cap[-1] is not None and reserves[-1] is not None:
        net_worth = eq_cap[-1] + reserves[-1]
        if net_worth > 0 and borrowings and borrowings[-1] is not None:
            debt_equity = borrowings[-1] / net_worth

    # Cash Flow
    cf_rows = cf["rows"]
    cfo_series = _pick_row(cf_rows, "Cash from Operating Activity")
    latest_fy_cfo = cfo_series[-1] if cfo_series else None
    cum_3y_cfo = None
    cum_3y_pat = None
    cfo_pat_3y_ratio = None
    if len(cfo_series) >= 3 and all(x is not None for x in cfo_series[-3:]):
        cum_3y_cfo = float(sum(cfo_series[-3:]))
    if len(fy_pat) >= 3 and all(x is not None for x in fy_pat[-3:]):
        cum_3y_pat = float(sum(fy_pat[-3:]))
    if cum_3y_cfo is not None and cum_3y_pat is not None and cum_3y_pat > 0:
        cfo_pat_3y_ratio = cum_3y_cfo / cum_3y_pat

    # Ratios (ROCE / ROE)
    rat_rows = rat["rows"]
    roce_series = _pick_row(rat_rows, "ROCE %")
    roe_series = _pick_row(rat_rows, "ROE %")
    top_ratios = parsed.get("topRatios", {})
    roce_latest = roce_series[-1] if roce_series else (top_ratios.get("ROCE") if as_of_d is None else None)
    roce_3y_ago = roce_series[-4] if len(roce_series) >= 4 else None
    roce_3y_avg = (
        float(sum(roce_series[-3:]) / 3.0)
        if len(roce_series) >= 3 and all(x is not None for x in roce_series[-3:])
        else None
    )
    roce_3y_change = (roce_latest - roce_3y_ago) if (roce_latest is not None and roce_3y_ago is not None) else None

    roe_latest = roe_series[-1] if roe_series else (top_ratios.get("ROE") if as_of_d is None else None)
    roe_prev = roe_series[-2] if len(roe_series) >= 2 else None
    roe_3y_avg = (
        float(sum(roe_series[-3:]) / 3.0)
        if len(roe_series) >= 3 and all(x is not None for x in roe_series[-3:])
        else None
    )
    roe_change = (roe_latest - roe_prev) if (roe_latest is not None and roe_prev is not None) else None

    # Lender ROA = TTM or latest FY PAT / Total Assets (%)
    roa_pct = None
    pat_for_roa = ttm_pat if ttm_pat is not None else latest_fy_pat
    if pat_for_roa is not None and latest_assets is not None and latest_assets > 0:
        roa_pct = (pat_for_roa / latest_assets) * 100.0

    # Valuation: P/E and P/B
    pe = None
    pb = None
    bvps = top_ratios.get("Book Value") if as_of_d is None else None
    if current_price is not None and current_price > 0:
        if ttm_eps is not None and ttm_eps > 0:
            pe = current_price / ttm_eps
        elif as_of_d is None and top_ratios.get("Stock P/E") is not None and top_ratios.get("Stock P/E", 0) > 0:
            pe = top_ratios["Stock P/E"]
        if bvps is not None and bvps > 0:
            pb = current_price / bvps
    elif as_of_d is None:
        pe = top_ratios.get("Stock P/E")
        cp = top_ratios.get("Current Price")
        if cp and bvps and bvps > 0:
            pb = cp / bvps

    return {
        "symbol": parsed.get("symbol"),
        "financialType": fin_type,
        "consolidatedAvailable": True,
        "asOfDate": as_of_d.isoformat() if as_of_d else None,
        "retrievedOn": parsed.get("retrievedOn"),
        "latestQuarterPeriod": latest_q_period,
        "latestQuarterPubDate": latest_q_pub,
        "latestFyPeriod": latest_fy_period,
        "latestFyPubDate": latest_fy_pub,
        "ttmSalesCr": ttm_sales,
        "ttmPatCr": ttm_pat,
        "ttmEps": ttm_eps,
        "ttmEpsYoyPct": ttm_eps_yoy,
        "latestFySalesCr": latest_fy_sales,
        "latestFyPatCr": latest_fy_pat,
        "latestFyCfoCr": latest_fy_cfo,
        "cum3yCfoCr": cum_3y_cfo,
        "cum3yPatCr": cum_3y_pat,
        "cfoPat3yRatio": cfo_pat_3y_ratio,
        "qSalesYoyPct": q_sales_yoy,
        "qPatYoyPct": q_pat_yoy,
        "qPatAbsDiffCr": q_pat_abs_diff,
        "qTurnaroundFlag": q_turnaround,
        "qOpmNowPct": q_opm_now,
        "qOpmYoyDiffPp": q_opm_yoy_diff,
        "qGnpaNowPct": q_gnpa_now,
        "qGnpaYoyDiffPp": q_gnpa_yoy_diff,
        "salesCagr3yPct": sales_cagr_3y,
        "epsCagr3yPct": eps_cagr_3y,
        "interestCoverage": interest_coverage,
        "debtEquity": debt_equity,
        "roceLatestPct": roce_latest,
        "roce3yAgoPct": roce_3y_ago,
        "roce3yAvgPct": roce_3y_avg,
        "roce3yChangePp": roce_3y_change,
        "roeLatestPct": roe_latest,
        "roePrevPct": roe_prev,
        "roe3yAvgPct": roe_3y_avg,
        "roeChangePp": roe_change,
        "roaPct": roa_pct,
        "pe": pe,
        "pb": pb,
        "bvps": bvps,
        "reliableQCount": reliable_q_count,
        "reliableQEval": reliable_q_eval,
        "earningsReliabilityScore": (10.0 * reliable_q_count / reliable_q_eval) if reliable_q_eval >= 4 else None,
        "fyEpsSeries": [
            {"period": pl["columns"][idx], "pubDate": pl["pub_dates"][idx], "eps": fy_eps[k]}
            for k, idx in enumerate(pl_fy_idx)
            if k < len(fy_eps)
        ],
        "qEpsSeries": [
            {"period": q["columns"][k], "pubDate": q["pub_dates"][k], "eps": q_eps[k]}
            for k in range(len(q["columns"]))
            if k < len(q_eps)
        ],
    }

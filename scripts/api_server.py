#!/usr/bin/env python3
"""Local HTTP API server for refreshing India/World/Multi-Asset/Macro RRG data and optional AI digest calls."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
from threading import Lock
from urllib.parse import parse_qs, urlsplit

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from generate_ath_breakouts import main as refresh_ath_breakouts  # noqa: E402
from generate_rrg_data import build_bootstrap_payload, refresh_official_prices  # noqa: E402
from generate_stage2_stocks import analyze_custom_symbols, main as refresh_stage2  # noqa: E402
from generate_terminal_intelligence import main as refresh_terminal  # noqa: E402
from generate_world_rrg_data import build_world_bootstrap_payload, refresh_world_prices  # noqa: E402
from risk_regime_engine import (  # noqa: E402
    generate_risk_regime_payload,
    recalculate_with_custom_config,
)
from sector_stocks_drilldown import build_sector_stocks_payload  # noqa: E402
from stock_mini_charts import build_stock_mini_charts  # noqa: E402
from dvm_cache import get_dvm_cache  # noqa: E402
from dvm_worker import collector_status, start_collector  # noqa: E402
from saved_stocks import get_saved_stocks, change_saved_stock, remember_custom_stocks, refresh_saved_stocks
from nifty500_screener import (  # noqa: E402
    build_industry_stocks_rrg_payload,
    build_sub_industries_index_rrg_payload,
    build_sub_industry_stocks_rrg_payload,
    find_top_down_leaders,
    screen_nifty500_stocks,
    screen_sectors_and_industries,
    screen_sub_industries,
)

_SECTOR_STOCKS_CACHE: dict[str, dict] = {}
_INDUSTRY_STOCKS_CACHE: dict[tuple[str, str], dict] = {}
_SUB_INDUSTRY_STOCKS_CACHE: dict[tuple[str, str], dict] = {}
_SUB_INDUSTRIES_RRG_CACHE: dict[tuple[str, str, int], dict] = {}

HOST = "127.0.0.1"
PORT = int(os.environ.get("RRG_API_PORT", "8787"))
_REFRESH_ALL_LOCK = Lock()
BOOTSTRAP_PATH = ROOT / "src" / "data" / "indianIndicesBootstrap.json"
WORLD_BOOTSTRAP_PATH = ROOT / "src" / "data" / "worldIndicesBootstrap.json"
TERMINAL_PATH = ROOT / "src" / "data" / "terminalIntelligence.json"
RISK_REGIME_PATH = ROOT / "src" / "data" / "riskRegimeData.json"


class RrgApiHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, body: dict) -> None:
        raw = json.dumps(body, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        if self.path == '/api/india/dvm':
            try:
                self._send_json(200, {'ok': True, **get_dvm_cache(), 'collector': collector_status()})
            except Exception:
                self._send_json(500, {'ok': False, 'error': 'DVM cache could not be read; existing file preserved.'})
            return
        if self.path == '/api/saved-stocks':
            try:
                self._send_json(200, {'ok': True, 'payload': get_saved_stocks()})
            except Exception as exc:
                self._send_json(500, {'ok': False, 'error': str(exc)})
            return
        if self.path == "/api/health":
            self._send_json(200, {"ok": True})
            return
        if self.path == "/api/data":
            payload = (
                json.loads(BOOTSTRAP_PATH.read_text(encoding="utf-8"))
                if BOOTSTRAP_PATH.exists()
                else build_bootstrap_payload()
            )
            self._send_json(200, {"ok": True, "payload": payload})
            return
        if self.path == "/api/world/data":
            payload = (
                json.loads(WORLD_BOOTSTRAP_PATH.read_text(encoding="utf-8"))
                if WORLD_BOOTSTRAP_PATH.exists()
                else build_world_bootstrap_payload()
            )
            self._send_json(200, {"ok": True, "payload": payload})
            return
        if self.path == "/api/risk-regime/data":
            payload = (
                json.loads(RISK_REGIME_PATH.read_text(encoding="utf-8"))
                if RISK_REGIME_PATH.exists()
                else generate_risk_regime_payload(refresh_cache=False)
            )
            self._send_json(200, {"ok": True, "payload": payload})
            return
        parsed = urlsplit(self.path)
        if parsed.path == "/api/india/sector-stocks":
            qs = parse_qs(parsed.query)
            sector_id = (qs.get("sectorId") or [""])[0].strip()
            if not sector_id:
                self._send_json(400, {"ok": False, "error": "Missing sectorId parameter"})
                return
            try:
                if sector_id not in _SECTOR_STOCKS_CACHE:
                    _SECTOR_STOCKS_CACHE[sector_id] = build_sector_stocks_payload(sector_id)
                self._send_json(200, {"ok": True, **_SECTOR_STOCKS_CACHE[sector_id]})
            except Exception as exc:
                self._send_json(404, {"ok": False, "error": str(exc)})
            return
        if parsed.path == "/api/india/industry-stocks":
            qs = parse_qs(parsed.query)
            industry = (qs.get("industry") or [""])[0].strip()
            benchmark = (qs.get("benchmark") or ["NIFTY_50"])[0].strip() or "NIFTY_50"
            if not industry:
                self._send_json(400, {"ok": False, "error": "Missing industry parameter"})
                return
            try:
                cache_key = (industry, benchmark)
                if cache_key not in _INDUSTRY_STOCKS_CACHE:
                    _INDUSTRY_STOCKS_CACHE[cache_key] = build_industry_stocks_rrg_payload(
                        industry, benchmark=benchmark
                    )
                self._send_json(200, {"ok": True, **_INDUSTRY_STOCKS_CACHE[cache_key]})
            except Exception as exc:
                self._send_json(404, {"ok": False, "error": str(exc)})
            return
        if parsed.path == "/api/india/sub-industry-stocks":
            qs = parse_qs(parsed.query)
            sub_industry = (qs.get("subIndustry") or [""])[0].strip()
            benchmark = (qs.get("benchmark") or ["NIFTY_50"])[0].strip() or "NIFTY_50"
            if not sub_industry:
                self._send_json(400, {"ok": False, "error": "Missing subIndustry parameter"})
                return
            try:
                cache_key = (sub_industry, benchmark)
                if cache_key not in _SUB_INDUSTRY_STOCKS_CACHE:
                    _SUB_INDUSTRY_STOCKS_CACHE[cache_key] = build_sub_industry_stocks_rrg_payload(
                        sub_industry, benchmark=benchmark
                    )
                self._send_json(200, {"ok": True, **_SUB_INDUSTRY_STOCKS_CACHE[cache_key]})
            except Exception as exc:
                self._send_json(404, {"ok": False, "error": str(exc)})
            return
        if parsed.path == "/api/india/sub-industries-rrg":
            qs = parse_qs(parsed.query)
            benchmark = (qs.get("benchmark") or ["NIFTY_50"])[0].strip() or "NIFTY_50"
            quad_raw = (qs.get("quadrants") or [""])[0].strip()
            quadrants = [q.strip() for q in quad_raw.split(",") if q.strip()] if quad_raw else None
            try:
                min_stocks = int((qs.get("minStocks") or ["2"])[0])
            except ValueError:
                min_stocks = 2
            try:
                cache_key = (benchmark, quad_raw, min_stocks)
                if cache_key not in _SUB_INDUSTRIES_RRG_CACHE:
                    _SUB_INDUSTRIES_RRG_CACHE[cache_key] = build_sub_industries_index_rrg_payload(
                        benchmark=benchmark,
                        quadrants=quadrants,
                        min_stocks=min_stocks,
                    )
                self._send_json(200, {"ok": True, **_SUB_INDUSTRIES_RRG_CACHE[cache_key]})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        if parsed.path == "/api/india/sub-industries-screen":
            qs = parse_qs(parsed.query)
            timeframe = (qs.get("timeframe") or ["weekly"])[0].strip().lower()
            if timeframe not in ("weekly", "monthly"):
                self._send_json(400, {"ok": False, "error": "Only 'weekly' and 'monthly' timeframes are supported"})
                return
            benchmark = (qs.get("benchmark") or ["NIFTY_50"])[0].strip() or "NIFTY_50"
            quad_raw = (qs.get("quadrants") or [""])[0].strip()
            quadrants = [q.strip() for q in quad_raw.split(",") if q.strip()] if quad_raw else None
            try:
                min_stocks = int((qs.get("minStocks") or ["1"])[0])
            except ValueError:
                min_stocks = 1
            parent_industry = (qs.get("parentIndustry") or [""])[0].strip() or None
            try:
                result = screen_sub_industries(
                    timeframe=timeframe,
                    benchmark=benchmark,
                    quadrants=quadrants,
                    min_stocks=min_stocks,
                    parent_industry=parent_industry,
                )
                self._send_json(200, {"ok": True, **result})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        if parsed.path == "/api/india/sectors-screen":
            qs = parse_qs(parsed.query)
            timeframe = (qs.get("timeframe") or ["weekly"])[0].strip().lower()
            if timeframe not in ("weekly", "monthly"):
                self._send_json(400, {"ok": False, "error": "Only 'weekly' and 'monthly' timeframes are supported"})
                return
            benchmark = (qs.get("benchmark") or ["NIFTY_50"])[0].strip() or "NIFTY_50"
            quad_raw = (qs.get("quadrants") or [""])[0].strip()
            quadrants = [q.strip() for q in quad_raw.split(",") if q.strip()] if quad_raw else None
            groups_raw = (qs.get("groups") or [""])[0].strip()
            groups = [g.strip() for g in groups_raw.split(",") if g.strip()] if groups_raw else None
            include_synth = (qs.get("includeSynthetic") or ["true"])[0].strip().lower() != "false"
            try:
                result = screen_sectors_and_industries(
                    timeframe=timeframe,
                    benchmark=benchmark,
                    quadrants=quadrants,
                    groups=groups,
                    include_synthetic_industries=include_synth,
                )
                self._send_json(200, {"ok": True, **result})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        if parsed.path == "/api/india/stocks-screen":
            qs = parse_qs(parsed.query)
            timeframe = (qs.get("timeframe") or ["weekly"])[0].strip().lower()
            if timeframe not in ("weekly", "monthly"):
                self._send_json(400, {"ok": False, "error": "Only 'weekly' and 'monthly' timeframes are supported"})
                return
            benchmark = (qs.get("benchmark") or ["NIFTY_50"])[0].strip() or "NIFTY_50"
            quad_raw = (qs.get("quadrants") or [""])[0].strip()
            quadrants = [q.strip() for q in quad_raw.split(",") if q.strip()] if quad_raw else None
            industry = (qs.get("industry") or [""])[0].strip() or None
            sub_industry = (qs.get("subIndustry") or [""])[0].strip() or None
            sector_id = (qs.get("sectorId") or [""])[0].strip() or None
            above_200dma = (qs.get("above200dma") or ["false"])[0].strip().lower() == "true"
            try:
                limit = int((qs.get("limit") or ["100"])[0])
            except ValueError:
                limit = 100
            try:
                result = screen_nifty500_stocks(
                    timeframe=timeframe,
                    benchmark=benchmark,
                    quadrants=quadrants,
                    industry=industry,
                    sub_industry=sub_industry,
                    sector_id=sector_id,
                    above_200dma_only=above_200dma,
                    limit=limit,
                )
                self._send_json(200, {"ok": True, **result})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        if parsed.path == "/api/india/top-down-leaders":
            qs = parse_qs(parsed.query)
            timeframe = (qs.get("timeframe") or ["weekly"])[0].strip().lower()
            if timeframe not in ("weekly", "monthly"):
                self._send_json(400, {"ok": False, "error": "Only 'weekly' and 'monthly' timeframes are supported"})
                return
            benchmark = (qs.get("benchmark") or ["NIFTY_50"])[0].strip() or "NIFTY_50"
            quad_raw = (qs.get("quadrants") or [""])[0].strip()
            quadrants = [q.strip() for q in quad_raw.split(",") if q.strip()] if quad_raw else None
            groups_raw = (qs.get("groups") or [""])[0].strip()
            groups = [g.strip() for g in groups_raw.split(",") if g.strip()] if groups_raw else None
            try:
                result = find_top_down_leaders(
                    timeframe=timeframe,
                    benchmark=benchmark,
                    quadrants=quadrants,
                    groups=groups,
                )
                self._send_json(200, {"ok": True, **result})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        self._send_json(404, {"ok": False, "error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path == '/api/india/dvm/collect':
            # Browser-start actions are same-origin UI/local CLI operations.
            origin = self.headers.get('Origin')
            if origin and urlsplit(origin).hostname not in ('127.0.0.1', 'localhost'):
                self._send_json(403, {'ok': False, 'error': 'Collector controls require the local dashboard'})
                return
            try:
                body = self._read_json_body()
                action = body.get('action', 'collect')
                if action not in ('collect', 'login'):
                    raise ValueError('Unknown collector action')
                self._send_json(200, {'ok': True, 'collector': start_collector(login=action == 'login')})
            except Exception as exc:
                self._send_json(400, {'ok': False, 'error': str(exc)})
            return
        if self.path == '/api/saved-stocks':
            try:
                body = self._read_json_body()
                self._send_json(200, {'ok': True, 'payload': change_saved_stock(body.get('action'), body.get('symbol'))})
            except Exception as exc:
                self._send_json(400, {'ok': False, 'error': str(exc)})
            return
        if self.path == '/api/india/trendlyne-login':
            try:
                from trendlyne_import import start_trendlyne_login
                body = self._read_json_body()
                self._send_json(200, {'ok':True, **start_trendlyne_login(body.get('screenUrl',''))})
            except Exception as exc:
                self._send_json(400, {'ok':False,'error':str(exc)})
            return
        if self.path == '/api/india/stage-rotation':
            try:
                from stage_rotation import build_stage_rotation
                body = self._read_json_body()
                self._send_json(200, {'ok': True, **build_stage_rotation(body.get('symbols'), body.get('asOf'))})
            except Exception as exc:
                self._send_json(400, {'ok': False, 'error': str(exc)})
            return
        if self.path == '/api/india/stock-mini-charts':
            try:
                body = self._read_json_body()
                self._send_json(200, {'ok': True, **build_stock_mini_charts(body.get('requests', []))})
            except Exception as exc:
                self._send_json(400, {'ok': False, 'error': str(exc)})
            return
        if self.path == "/api/refresh-all":
            if not _REFRESH_ALL_LOCK.acquire(blocking=False):
                self._send_json(409, {"ok": False, "error": "Refresh All is already running. Wait for it to finish."})
                return
            try:
                steps: list[dict[str, object]] = []
                all_warnings: list[str] = []
                payloads: dict[str, object] = {}

                try:
                    daily, warnings = refresh_official_prices()
                    india_payload = build_bootstrap_payload(daily)
                    payloads["india"] = india_payload
                    all_warnings.extend(warnings)
                    steps.append({"id": "india", "label": "India RRG", "ok": True, "asOfDate": india_payload.get("asOfDate")})
                except Exception as exc:
                    steps.append({"id": "india", "label": "India RRG", "ok": False, "error": str(exc)})

                try:
                    daily_w, warnings_w = refresh_world_prices()
                    world_payload = build_world_bootstrap_payload(daily_w)
                    payloads["world"] = world_payload
                    all_warnings.extend(warnings_w)
                    steps.append({"id": "world", "label": "World RRG", "ok": True, "asOfDate": world_payload.get("asOfDate")})
                except Exception as exc:
                    steps.append({"id": "world", "label": "World RRG", "ok": False, "error": str(exc)})

                try:
                    rr_payload = generate_risk_regime_payload(refresh_cache=True)
                    payloads["riskRegime"] = rr_payload
                    steps.append({"id": "riskRegime", "label": "Risk Regime", "ok": True, "asOfDate": rr_payload.get("asOfDate")})
                except Exception as exc:
                    steps.append({"id": "riskRegime", "label": "Risk Regime", "ok": False, "error": str(exc)})

                try:
                    refresh_terminal()
                    term = json.loads(TERMINAL_PATH.read_text(encoding="utf-8"))
                    payloads["terminal"] = term
                    steps.append({"id": "terminal", "label": "Macro, Breadth & Phase", "ok": True, "asOfDate": term.get("asOfDate")})
                except Exception as exc:
                    steps.append({"id": "terminal", "label": "Macro, Breadth & Phase", "ok": False, "error": str(exc)})

                try:
                    refresh_stage2()
                    s2 = json.loads((ROOT / "src" / "data" / "stage2Stocks.json").read_text(encoding="utf-8"))
                    payloads["stage2"] = s2
                    saved_warnings = refresh_saved_stocks()
                    all_warnings.extend(saved_warnings)
                    steps.append({"id": "stage2", "label": "Stage 2 & Saved Stocks", "ok": not saved_warnings, "asOfDate": s2.get("asOfDate"), **({'error': '; '.join(saved_warnings)} if saved_warnings else {})})
                except Exception as exc:
                    steps.append({"id": "stage2", "label": "Stage 2 Screener", "ok": False, "error": str(exc)})

                try:
                    refresh_ath_breakouts()
                    ath = json.loads((ROOT / "src" / "data" / "athBreakouts.json").read_text(encoding="utf-8"))
                    payloads["athBreakouts"] = ath
                    steps.append({"id": "athBreakouts", "label": "ATH Breakout", "ok": True, "asOfDate": ath.get("asOfDate")})
                except Exception as exc:
                    steps.append({"id": "athBreakouts", "label": "ATH Breakout", "ok": False, "error": str(exc)})

                if payloads:
                    _SECTOR_STOCKS_CACHE.clear()
                    _INDUSTRY_STOCKS_CACHE.clear()
                    _SUB_INDUSTRY_STOCKS_CACHE.clear()
                    _SUB_INDUSTRIES_RRG_CACHE.clear()
                ok_count = sum(1 for s in steps if s.get("ok"))
                self._send_json(
                    200 if ok_count > 0 else 500,
                    {
                        "ok": ok_count > 0,
                        "refreshedCount": ok_count,
                        "totalSteps": len(steps),
                        "steps": steps,
                        "warnings": all_warnings,
                        "payloads": payloads,
                    },
                )
                return
            finally:
                _REFRESH_ALL_LOCK.release()

        if self.path == "/api/refresh":
            try:
                daily, warnings = refresh_official_prices()
                payload = build_bootstrap_payload(daily)
                self._send_json(200, {"ok": True, "asOfDate": payload["asOfDate"], "count": len(payload["instruments"]), "warnings": warnings, "payload": payload})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if self.path == "/api/world/refresh":
            try:
                daily, warnings = refresh_world_prices()
                payload = build_world_bootstrap_payload(daily)
                self._send_json(200, {"ok": True, "asOfDate": payload["asOfDate"], "count": len(payload["instruments"]), "warnings": warnings, "payload": payload})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if self.path == "/api/terminal/refresh":
            try:
                refresh_terminal()
                term = json.loads(TERMINAL_PATH.read_text(encoding="utf-8"))
                self._send_json(200, {"ok": True, "terminal": term})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if self.path == "/api/risk-regime/refresh":
            try:
                payload = generate_risk_regime_payload(refresh_cache=True)
                self._send_json(200, {"ok": True, "payload": payload})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if self.path == "/api/risk-regime/recalculate":
            try:
                body = self._read_json_body()
                payload = recalculate_with_custom_config(
                    custom_weights=body.get("weights"),
                    thresholds=body.get("thresholds"),
                )
                self._send_json(200, {"ok": True, "payload": payload})
            except Exception as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            return

        if self.path == "/api/india/check-custom-stocks":
            try:
                body = self._read_json_body()
                from trendlyne_import import analyze_imported_screen
                payload = analyze_imported_screen(
                    symbols=body.get("symbols") or [],
                    screen_url=body.get("screenUrl") or body.get("screenerUrl"),
                )
                remember_custom_stocks(payload)
                self._send_json(200, {"ok": True, "payload": payload})
            except Exception as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            return

        self._send_json(404, {"ok": False, "error": "Not found"})


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), RrgApiHandler)
    print(f"RRG Terminal API listening on http://{HOST}:{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Local HTTP API server for refreshing India/World/Multi-Asset/Macro RRG data and optional AI digest calls."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import hashlib
import gzip
import re
import os
from pathlib import Path
import sys
import time
from threading import Lock
from refresh_step import run_refresh_step
from refresh_plan import MARKET_STEPS, MARKET_PHASE, PACED_PHASE
from refresh_stock_prices import refresh_stock_prices
from data_freshness import freshness_report, freshness_warnings
from business_fundamentals import payload as business_payload, start_collection as start_business_collection, queue_collection as queue_business_collection, status as business_collection_status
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
from saved_stocks import get_saved_stocks, change_saved_stock, remember_custom_stocks, refresh_saved_stocks, save_stocks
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
_REFRESH_ALL_STATUS = {}


def persist_refresh_status():
    snapshot=dict(_REFRESH_ALL_STATUS)
    started=snapshot.pop('started',None);finished=snapshot.pop('finished',None)
    snapshot['elapsedSeconds']=int((finished or time.monotonic())-started) if started else snapshot.get('elapsedSeconds',0)
    path=ROOT/'.runtime/refresh-all-status.json';path.parent.mkdir(exist_ok=True)
    temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(snapshot));temporary.replace(path)


def refresh_all_status():
    snapshot=dict(_REFRESH_ALL_STATUS)
    if not snapshot:
        try:snapshot=json.loads((ROOT/'.runtime/refresh-all-status.json').read_text())
        except (OSError,ValueError):snapshot={}
    started=snapshot.pop('started',None);finished=snapshot.pop('finished',None)
    elapsed=int((finished or time.monotonic())-started) if started else snapshot.pop('elapsedSeconds',0)
    market_running=_REFRESH_ALL_LOCK.locked();paced_running=False
    snapshot['marketState']=snapshot.get('state','idle')
    if snapshot.get('phase')==PACED_PHASE:
        collector=business_collection_status()
        snapshot['pacedSources']={'source':'Screener.in',**collector}
        paced_running=collector.get('state')=='running'
        if paced_running:snapshot.update(state='running',phaseLabel='Paced source updates',label='Screener.in fundamentals')
        elif collector.get('state') in ('blocked','interrupted') or collector.get('failures',0):snapshot['state']='partial'
    return {'ok':True,**snapshot,'refreshOrder':[MARKET_PHASE,PACED_PHASE],
            'marketRunning':market_running,'pacedRunning':paced_running,
            'running':market_running or paced_running,'elapsedSeconds':elapsed}
BOOTSTRAP_PATH = ROOT / "src" / "data" / "indianIndicesBootstrap.json"
WORLD_BOOTSTRAP_PATH = ROOT / "src" / "data" / "worldIndicesBootstrap.json"
TERMINAL_PATH = ROOT / "src" / "data" / "terminalIntelligence.json"
RISK_REGIME_PATH = ROOT / "src" / "data" / "riskRegimeData.json"


def perform_refresh_step(step_id):
    """Executed only in the bounded refresh worker; returns observed payloads."""
    warnings = []
    error = None
    if step_id == 'india':
        daily, warnings = refresh_official_prices()
        payload = build_bootstrap_payload(daily)
    elif step_id == 'world':
        daily, warnings = refresh_world_prices()
        payload = build_world_bootstrap_payload(daily)
    elif step_id == 'riskRegime':
        payload = generate_risk_regime_payload(refresh_cache=True)
    elif step_id == 'terminal':
        refresh_terminal()
        payload = json.loads(TERMINAL_PATH.read_text())
    elif step_id == 'stage2':
        warnings.extend(refresh_stock_prices())
        refresh_stage2()
        payload = json.loads((ROOT / 'src/data/stage2Stocks.json').read_text())
        saved_warnings = refresh_saved_stocks()
        warnings.extend(saved_warnings)
        error = '; '.join(saved_warnings) or None
    elif step_id == 'athBreakouts':
        refresh_ath_breakouts()
        payload = json.loads((ROOT / 'src/data/athBreakouts.json').read_text())
    else:
        raise ValueError('Unknown refresh step')
    warnings.extend(freshness_warnings(step_id,payload))
    return {'payload': payload, 'warnings': warnings, 'error': error}


class RrgApiHandler(BaseHTTPRequestHandler):
    timeout = 15

    def _send_json(self, status: int, body: dict) -> None:
        self.close_connection = True
        raw = json.dumps(body, separators=(",", ":"), allow_nan=False).encode("utf-8")
        headers=getattr(self,'headers',{})
        etag='"'+hashlib.sha256(raw).hexdigest()+'"'
        if self.command=='GET' and status==200 and headers.get('If-None-Match')==etag:
            self.send_response(304);self.send_header('ETag',etag);self.end_headers();return
        compressed=len(raw)>1024 and any(part.strip().split(';')[0]=='gzip' and 'q=0' not in part for part in headers.get('Accept-Encoding','').split(','))
        if compressed:raw=gzip.compress(raw,compresslevel=1)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header('Cache-Control','private, no-cache')
        self.send_header('Vary','Accept-Encoding, Origin')
        self.send_header('ETag',etag)
        self.send_header('X-Content-Type-Options','nosniff')
        if compressed:self.send_header('Content-Encoding','gzip')
        origin=headers.get('Origin','')
        if self._allowed_origin(origin) and origin:self.send_header('Access-Control-Allow-Origin',origin)
        self.end_headers()
        try:self.wfile.write(raw)
        except (BrokenPipeError,ConnectionResetError):pass

    def _allowed_origin(self,origin):
        host=getattr(self,'headers',{}).get('Host','')
        if host and urlsplit('//'+host).hostname not in ('localhost','127.0.0.1','::1'):return False
        if not origin:return True
        parsed=urlsplit(origin)
        return (parsed.scheme in ('http','https') and parsed.netloc==host) or bool(re.fullmatch(r'http://(?:127\.0\.0\.1|localhost)(?::[0-9]{1,5})?',origin))

    def _read_json_body(self) -> dict:
        try:length=int(self.headers.get('Content-Length','0'))
        except ValueError:raise ValueError('Invalid request length')
        if length<0 or length>1024*1024:raise ValueError('Request body exceeds the 1 MB limit')
        if length==0:return {}
        try:body=json.loads(self.rfile.read(length).decode('utf-8'))
        except (ValueError,UnicodeDecodeError):raise ValueError('Request must contain valid JSON')
        if not isinstance(body,dict):raise ValueError('Request must be a JSON object')
        return body

    def do_OPTIONS(self) -> None:
        origin=self.headers.get('Origin','')
        if not self._allowed_origin(origin):
            self._send_json(403,{'ok':False,'error':'This origin is not allowed'});return
        self.send_response(204)
        if origin:self.send_header('Access-Control-Allow-Origin',origin)
        self.send_header('Access-Control-Allow-Methods','GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers','Content-Type')
        self.send_header('Vary','Origin')
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        if not self._allowed_origin(getattr(self,'headers',{}).get('Origin','')):
            self._send_json(403,{'ok':False,'error':'This origin is not allowed'});return
        if self.path.startswith('/api/india/top-down/candles?'):
            try:
                from top_down import load_candles
                params = parse_qs(urlsplit(self.path).query)
                self._send_json(200, {'ok': True, 'payload': load_candles(params.get('symbol', [''])[0], params.get('asOf', [''])[0])})
            except Exception as exc:
                self._send_json(503, {'ok': False, 'error': str(exc)})
            return
        if self.path == '/api/india/top-down':
            try:
                from top_down_service import current_payload
                self._send_json(200, current_payload())
            except Exception as exc:
                self._send_json(503, {'ok': False, 'error': str(exc)})
            return
        if self.path == '/api/india/business-fundamentals':
            self._send_json(200, {'ok':True, **business_payload()})
            return
        if self.path == '/api/data-freshness':
            self._send_json(200, {'ok':True, **freshness_report()})
            return
        if self.path == '/api/refresh-jobs/status':
            try:
                from refresh_jobs import statuses
                self._send_json(200, statuses())
            except Exception:
                self._send_json(503, {'ok':False, 'error':'Refresh status unavailable; saved data is preserved'})
            return
        if self.path == '/api/refresh-jobs/result':
            from refresh_jobs import read, RUNTIME
            result = read(RUNTIME / 'refresh-market-result.json')
            files = {'india':'indianIndicesBootstrap', 'world':'worldIndicesBootstrap',
                     'terminal':'terminalIntelligence', 'riskRegime':'riskRegimeData',
                     'stage2':'stage2Stocks', 'athBreakouts':'athBreakouts'}
            # Serve current files, including later individual refreshes, never an older job's frozen copy.
            keys = result.get('datasets', result.get('payloads', {}).keys())
            payloads = {key:read(ROOT / f'src/data/{files[key]}.json') for key in keys if key in files}
            if result:
                _SECTOR_STOCKS_CACHE.clear()
                _INDUSTRY_STOCKS_CACHE.clear()
                _SUB_INDUSTRY_STOCKS_CACHE.clear()
                _SUB_INDUSTRIES_RRG_CACHE.clear()
            self._send_json(200, {'ok': True, 'id':result.get('id'), 'payloads':payloads})
            return
        if self.path == '/api/refresh-all/status':
            self._send_json(200,refresh_all_status())
            return
        if self.path == '/api/india/dvmg':
            base = ROOT / 'data/dvmg/current'
            path = base / 'snapshot.json'
            try:
                active_path=base/'active.json'
                if active_path.exists():
                    active=json.loads(active_path.read_text())
                    path=(base/active['snapshot']).resolve()
                    if not path.is_relative_to(base) or hashlib.sha256(path.read_bytes()).hexdigest()!=active['sha256']:
                        raise ValueError('Active snapshot changed or is outside the current-data directory')
                if not path.exists():
                    self._send_json(503, {'ok': False, 'error': 'Current DVMG snapshot unavailable. Build from verified source inputs first.'})
                else:
                    self._send_json(200, {'ok': True, 'payload': json.loads(path.read_text())})
            except (OSError, ValueError, KeyError, TypeError):
                self._send_json(503, {'ok': False, 'error': 'Current DVMG snapshot unreadable; no scores substituted.'})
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
        if parsed.path == '/api/india/stock-hub':
            from stock_hub import get_stock_hub_record, get_stock_hub_summary
            qs = parse_qs(parsed.query)
            sym = (qs.get('symbol') or [''])[0].strip()
            try:
                if sym:
                    self._send_json(200, {'ok': True, 'stock': get_stock_hub_record(sym)})
                else:
                    self._send_json(200, {'ok': True, 'summary': get_stock_hub_summary()})
            except (ValueError, KeyError) as exc:
                self._send_json(404, {'ok': False, 'error': str(exc)})
            except Exception as exc:
                self._send_json(500, {'ok': False, 'error': str(exc)})
            return
        if parsed.path in ('/api/india/nse-classification-rrg','/api/india/nse-classification-stocks'):
            from nse_industry_rrg import build_nse_rrg, build_nse_group_stocks
            qs=parse_qs(parsed.query)
            level=(qs.get('level') or ['basic'])[0]
            try:
                payload=build_nse_rrg(level) if parsed.path.endswith('-rrg') else build_nse_group_stocks(level,(qs.get('code') or [''])[0])
                self._send_json(200,{'ok':True,**payload})
            except ValueError as exc:
                self._send_json(400,{'ok':False,'error':str(exc)})
            except Exception as exc:
                self._send_json(500,{'ok':False,'error':str(exc)})
            return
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
        if parsed.path == "/api/ers/snapshot":
            try:
                from ers_pipeline import get_ers_snapshot
                from ers_engine import ErsConfig, load_ers_config
                qs = parse_qs(parsed.query)
                cfg = load_ers_config()
                if any(k in qs for k in ("universe_id", "benchmark", "min_market_cap_cr", "max_market_cap_cr", "min_liquidity_cr")):
                    min_mc = float(qs["min_market_cap_cr"][0]) if qs.get("min_market_cap_cr") and qs["min_market_cap_cr"][0] != "" else cfg.min_market_cap_cr
                    max_mc = float(qs["max_market_cap_cr"][0]) if qs.get("max_market_cap_cr") and qs["max_market_cap_cr"][0] != "" else cfg.max_market_cap_cr
                    if qs.get("universe_id") == ["india_eq_all"]:
                        min_mc, max_mc = None, None
                    cfg = ErsConfig(
                        benchmark=(qs.get("benchmark") or [cfg.benchmark])[0],
                        universe_id=(qs.get("universe_id") or [cfg.universe_id])[0],
                        min_market_cap_cr=min_mc,
                        max_market_cap_cr=max_mc,
                        min_liquidity_cr=float((qs.get("min_liquidity_cr") or [cfg.min_liquidity_cr])[0]),
                        exclude_non_equity=cfg.exclude_non_equity,
                        rs_weight=cfg.rs_weight,
                        accel_weight=cfg.accel_weight,
                        latest_accel_weight=cfg.latest_accel_weight,
                        prev_accel_weight=cfg.prev_accel_weight,
                        ers_high_threshold=cfg.ers_high_threshold,
                    )
                payload = get_ers_snapshot(cfg=cfg)
                self._send_json(200, {"ok": True, "payload": payload})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        if parsed.path == "/api/ers/stock":
            qs = parse_qs(parsed.query)
            symbol = (qs.get("symbol") or [""])[0].strip()
            if not symbol:
                self._send_json(400, {"ok": False, "error": "Missing symbol query parameter"})
                return
            try:
                from ers_pipeline import get_ers_stock_detail
                weeks = int((qs.get("weeks") or ["52"])[0])
                payload = get_ers_stock_detail(symbol, weeks=weeks)
                self._send_json(200, {"ok": True, "payload": payload})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        if parsed.path == "/api/ers/config":
            try:
                from dataclasses import asdict
                from ers_engine import load_ers_config
                self._send_json(200, {"ok": True, "config": asdict(load_ers_config())})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        if parsed.path == "/api/ers/backtest":
            try:
                from ers_backtest import BACKTEST_CACHE, run_ers_backtest
                if BACKTEST_CACHE.exists():
                    report = json.loads(BACKTEST_CACHE.read_text(encoding="utf-8"))
                else:
                    report = run_ers_backtest()
                self._send_json(200, {"ok": True, "report": report})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        if parsed.path == "/api/strategies/vlrt":
            try:
                from strategy_pipeline import get_vlrt_snapshot
                self._send_json(200, {"ok": True, "payload": get_vlrt_snapshot()})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        if parsed.path == "/api/strategies/bandhan":
            try:
                from strategy_pipeline import get_bandhan_snapshot
                self._send_json(200, {"ok": True, "payload": get_bandhan_snapshot()})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        if parsed.path == "/api/strategies/comparison":
            try:
                from strategy_pipeline import get_comparison_snapshot
                self._send_json(200, {"ok": True, "payload": get_comparison_snapshot()})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        if parsed.path == "/api/strategies/stock":
            try:
                from strategy_pipeline import get_strategy_stock_detail
                qs = parse_qs(parsed.query)
                symbol = (qs.get("symbol") or [""])[0].strip().upper()
                if not symbol:
                    self._send_json(400, {"ok": False, "error": "symbol is required"})
                    return
                self._send_json(200, get_strategy_stock_detail(symbol))
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        if parsed.path == "/api/strategies/config":
            try:
                from dataclasses import asdict
                from strategy_common import load_bandhan_config, load_vlrt_config
                self._send_json(200, {
                    "ok": True,
                    "vlrt": asdict(load_vlrt_config()),
                    "bandhan": asdict(load_bandhan_config()),
                })
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        self._send_json(404, {"ok": False, "error": "Not found"})

    def do_POST(self) -> None:
        if not self._allowed_origin(getattr(self,'headers',{}).get('Origin','')):
            self._send_json(403,{'ok':False,'error':'This origin is not allowed'});return
        try:self._handle_POST()
        except (ValueError,UnicodeDecodeError) as exc:self._send_json(400,{'ok':False,'error':str(exc)})

    def _handle_POST(self) -> None:  # noqa: N802
        if self.path == '/api/refresh-jobs/start':
            from refresh_jobs import start
            if _REFRESH_ALL_LOCK.locked():
                self._send_json(409, {'ok':False, 'error':'Refresh Everything is already running'})
                return
            result = start(self._read_json_body().get('mode'))
            self._send_json(202 if result['ok'] else 409, result)
            return
        if self.path == '/api/india/business-fundamentals/collect':
            origin=self.headers.get('Origin')
            if origin and urlsplit(origin).hostname not in ('127.0.0.1','localhost'):
                self._send_json(403, {'ok':False,'error':'Local dashboard required'});return
            try:
                body=self._read_json_body()
                from refresh_jobs import status as job_status, ACTIVE
                market_active = (_REFRESH_ALL_LOCK.locked() and _REFRESH_ALL_STATUS.get('phase')==MARKET_PHASE) or job_status('market').get('state') in ACTIVE
                collector=(queue_business_collection if market_active else start_business_collection)(body.get('symbols',[]))
                self._send_json(200, {'ok':True,'collector':collector})
            except Exception:
                self._send_json(503, {'ok':False,'error':'Screener fundamental collector unavailable'})
            return
        if self.path == '/api/saved-stocks':
            try:
                body = self._read_json_body()
                if body.get('action') == 'save' and 'symbols' in body:
                    payload = save_stocks(body['symbols'])
                else:
                    payload = change_saved_stock(body.get('action'), body.get('symbol'))
                self._send_json(200, {'ok': True, 'payload': payload})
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
            from refresh_jobs import reserve_legacy, release_legacy
            if not reserve_legacy():
                _REFRESH_ALL_LOCK.release()
                self._send_json(409, {'ok':False, 'error':'A refresh is already running'})
                return
            try:
                steps: list[dict[str, object]] = []
                all_warnings: list[str] = []
                payloads: dict[str, object] = {}

                labels = dict(MARKET_STEPS)
                _REFRESH_ALL_STATUS.clear()
                _REFRESH_ALL_STATUS.update(started=time.monotonic(), completed=0, total=len(labels), state='running', phase=MARKET_PHASE, phaseLabel='Market data first', pacedSources={'state':'waiting','source':'Screener.in'})
                for step_id, label in labels.items():
                    _REFRESH_ALL_STATUS.update(stepId=step_id, label=label)
                    try:
                        result = run_refresh_step(step_id)
                        payload = result['payload']
                        payloads[step_id] = payload
                        all_warnings.extend(result.get('warnings', []))
                        error = result.get('error')
                        steps.append({'id': step_id, 'label': label, 'ok': not error,
                                      'asOfDate': payload.get('asOfDate'), **({'error': error} if error else {})})
                    except Exception as exc:
                        steps.append({'id': step_id, 'label': label, 'ok': False, 'error': str(exc)})
                    _REFRESH_ALL_STATUS['completed'] = len(steps)
                    print(f"Refresh All: {label}: {'complete' if steps[-1]['ok'] else steps[-1].get('error', 'failed')}", flush=True)

                if payloads:
                    _SECTOR_STOCKS_CACHE.clear()
                    _INDUSTRY_STOCKS_CACHE.clear()
                    _SUB_INDUSTRY_STOCKS_CACHE.clear()
                    _SUB_INDUSTRIES_RRG_CACHE.clear()
                _REFRESH_ALL_STATUS.update(phase=PACED_PHASE,phaseLabel='Starting paced source updates',label='Screener.in fundamentals')
                try:fundamentals = start_business_collection()
                except Exception:fundamentals = {'state':'unavailable','message':'Fundamental collector unavailable'}
                _REFRESH_ALL_STATUS['pacedSources']={'source':'Screener.in',**fundamentals}
                ok_count = sum(1 for s in steps if s.get("ok"))
                response_status=200 if ok_count > 0 else 500
                response_body={
                    "ok":ok_count>0,"refreshedCount":ok_count,"fundamentals":fundamentals,
                    "refreshOrder":[MARKET_PHASE,PACED_PHASE],"marketPhaseComplete":True,
                    "totalSteps":len(steps),"steps":steps,"warnings":all_warnings,"payloads":payloads,
                }
                _REFRESH_ALL_STATUS.update(state='complete' if ok_count==len(labels) else 'partial' if ok_count else 'failed',
                    refreshedCount=ok_count,warningCount=len(all_warnings),steps=steps)
            finally:
                # Provider jobs are complete before response delivery. A slow or
                # disconnected browser must not hold the shared refresh lock.
                _REFRESH_ALL_STATUS.update(finished=time.monotonic())
                _REFRESH_ALL_LOCK.release()
                release_legacy()
                try:persist_refresh_status()
                except OSError:print('Refresh status could not be saved; live results remain available.',flush=True)
            self._send_json(response_status,response_body)
            return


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

        if self.path == "/api/ers/config":
            try:
                from dataclasses import asdict
                from ers_engine import ErsConfig, load_ers_config, save_ers_config
                from ers_pipeline import get_ers_snapshot, run_ers_refresh
                body = self._read_json_body()
                cur = load_ers_config()
                min_mc = body.get("min_market_cap_cr", cur.min_market_cap_cr)
                max_mc = body.get("max_market_cap_cr", cur.max_market_cap_cr)
                uid = str(body.get("universe_id", cur.universe_id))
                if uid == "india_eq_all":
                    min_mc, max_mc = None, None
                elif uid == "india_eq_500_50000" and "min_market_cap_cr" not in body and "max_market_cap_cr" not in body:
                    min_mc, max_mc = 500.0, 50000.0
                new_cfg = ErsConfig(
                    benchmark=str(body.get("benchmark", cur.benchmark)),
                    universe_id=uid,
                    min_market_cap_cr=float(min_mc) if min_mc is not None and min_mc != "" else None,
                    max_market_cap_cr=float(max_mc) if max_mc is not None and max_mc != "" else None,
                    min_liquidity_cr=float(body.get("min_liquidity_cr", cur.min_liquidity_cr) or 0.0),
                    exclude_non_equity=bool(body.get("exclude_non_equity", cur.exclude_non_equity)),
                    rs_weight=float(body.get("rs_weight", cur.rs_weight)),
                    accel_weight=float(body.get("accel_weight", cur.accel_weight)),
                    latest_accel_weight=float(body.get("latest_accel_weight", cur.latest_accel_weight)),
                    prev_accel_weight=float(body.get("prev_accel_weight", cur.prev_accel_weight)),
                    ers_high_threshold=float(body.get("ers_high_threshold", cur.ers_high_threshold)),
                    max_stale_sessions=int(body.get("max_stale_sessions", cur.max_stale_sessions)),
                )
                new_cfg = ErsConfig(**{**asdict(new_cfg), "config_version": new_cfg.canonical_version()})
                new_cfg.validate()
                save_ers_config(new_cfg)
                run_ers_refresh(cfg=new_cfg, backfill_weeks=52)
                payload = get_ers_snapshot(cfg=new_cfg)
                self._send_json(200, {"ok": True, "payload": payload})
            except Exception as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            return

        if self.path == "/api/ers/refresh":
            try:
                from ers_pipeline import get_ers_snapshot, run_ers_refresh
                body = self._read_json_body() if int(self.headers.get("Content-Length", "0") or "0") > 0 else {}
                refresh_bench = bool(body.get("refreshBenchmark", True))
                weeks = int(body.get("backfillWeeks", 156))
                result = run_ers_refresh(backfill_weeks=weeks, refresh_benchmark=refresh_bench)
                payload = get_ers_snapshot()
                self._send_json(200, {"ok": True, "refresh": result, "payload": payload})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if self.path == "/api/strategies/refresh":
            try:
                from strategy_pipeline import run_strategies_refresh
                body = self._read_json_body() if int(self.headers.get("Content-Length", "0") or "0") > 0 else {}
                run_bt = bool(body.get("runBacktest", False))
                result = run_strategies_refresh(run_backtest=run_bt)
                self._send_json(200, result)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if self.path == "/api/strategies/evidence":
            try:
                from bandhan_engine import save_analyst_evidence
                from strategy_pipeline import run_strategies_refresh
                body = self._read_json_body()
                symbol = str(body.get("symbol") or "").strip().upper()
                if not symbol:
                    self._send_json(400, {"ok": False, "error": "symbol is required"})
                    return
                save_analyst_evidence(symbol, body)
                res = run_strategies_refresh(run_backtest=False)
                self._send_json(200, {"ok": True, "symbol": symbol, "refresh": res})
            except Exception as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            return

        if self.path == "/api/strategies/backtest":
            try:
                from strategy_pipeline import run_strategies_refresh, get_comparison_snapshot
                run_strategies_refresh(run_backtest=True)
                self._send_json(200, {"ok": True, "payload": get_comparison_snapshot()})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        self._send_json(404, {"ok": False, "error": "Not found"})


def main() -> None:
    try:
        import resource
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        target = 4096 if hard == resource.RLIM_INFINITY else min(4096, hard)
        if soft < target:
            resource.setrlimit(resource.RLIMIT_NOFILE, (target, hard))
    except Exception:
        pass
    ThreadingHTTPServer.daemon_threads = True
    server = ThreadingHTTPServer((HOST, PORT), RrgApiHandler)
    print(f"RRG Terminal API listening on http://{HOST}:{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()

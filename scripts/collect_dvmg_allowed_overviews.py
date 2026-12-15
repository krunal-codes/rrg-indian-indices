#!/usr/bin/env python3
"""Write-once exact-symbol Screener MCP overviews for the saved local universe."""
import asyncio
import argparse
import csv
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import tomllib
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from collect_dvmg_current_screener import write

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data/dvmg/current/screener-yfinance'
REUSE_SAVED_STATEMENTS = True


async def main():
    metadata=BASE/'universe-metadata.csv'
    if not metadata.exists():metadata.write_bytes((ROOT/'data/nifty500_constituents.csv').read_bytes())
    members = list(csv.DictReader(metadata.open()))
    state = {'provider': 'Screener.in MCP', 'running': True, 'total': len(members), 'completed': 0}
    state_path = BASE / 'overview-acquisition.json'
    write(state_path, state)
    connection = tomllib.loads((Path.home() / '.codex/config.toml').read_text())['mcp_servers']['screener']
    params = StdioServerParameters(command=connection['command'], args=connection.get('args', []),
                                   env={**os.environ, **connection.get('env', {})})
    try:
        async with stdio_client(params) as (reader, writer):
            async with ClientSession(reader, writer, read_timeout_seconds=180.0) as session:
                await session.initialize()
                for member in members:
                    symbol = member['Symbol']
                    path = BASE / 'overviews' / f'{symbol}.json'
                    if not path.exists():
                        result = await session.call_tool('get_company_overview', {'symbol': symbol, 'financial_type': 'consolidated'})
                        payload = getattr(result, 'structuredContent', None)
                        if payload is None:
                            payload = json.loads(next(c.text for c in result.content if getattr(c, 'type', '') == 'text'))
                        data = payload.get('data') or {}
                        if data.get('symbol') and (data['symbol'] != symbol or data.get('nse_code') != symbol):
                            raise ValueError('Requested exact NSE identity not served')
                        payload['_retrieved_at'] = datetime.now(timezone.utc).isoformat()
                        write(path, payload)
                        error = payload.get('error') or {}
                        reason = str(payload.get('reason', '')) + ' ' + str(error.get('message', ''))
                        if error.get('http_status') in (401, 403, 405, 429) or any(
                                s in reason.lower() for s in ('captcha', 'rate limit', 'login required', 'access denied')):
                            raise RuntimeError('Provider access response; stopped without bypass or retry')
                    # Six annual endpoints are necessary for a five-year CAGR.
                    # Other preserved five-year tables can be reused byte-for-byte.
                    for statement in ('profit_loss','balance_sheet','cash_flow','ratios','quarterly'):
                        financial = BASE / 'screener' / f'{symbol}-{statement}.json'
                        if financial.exists():
                            continue
                        legacy = ROOT / 'data/dvmg/current/nifty500/screener' / financial.name
                        if REUSE_SAVED_STATEMENTS and statement!='profit_loss' and legacy.exists():
                            financial.parent.mkdir(parents=True,exist_ok=True)
                            financial.write_bytes(legacy.read_bytes())
                            continue
                        tool='get_quarterly_results' if statement=='quarterly' else 'get_financials'
                        arguments={'symbol':symbol,'financial_type':'consolidated'}
                        if statement!='quarterly':arguments.update(statement=statement,years=6)
                        result=await session.call_tool(tool,arguments)
                        payload=getattr(result,'structuredContent',None)
                        if payload is None:
                            payload=json.loads(next(c.text for c in result.content if getattr(c,'type','')=='text'))
                        if (payload.get('data') or {}).get('symbol') not in (None,symbol):
                            raise ValueError('Financial statement identity mismatch')
                        error=payload.get('error') or {}
                        reason=str(payload.get('reason',''))+' '+str(error.get('message',''))
                        if error.get('http_status') in (401,403,405,429) or any(s in reason.lower() for s in ('captcha','rate limit','login required','access denied')):
                            raise RuntimeError('Provider access response; stopped without bypass or retry')
                        payload['_retrieved_at']=datetime.now(timezone.utc).isoformat()
                        write(financial,payload)
                    state.update(completed=state['completed'] + 1, current_symbol=symbol)
                    write(state_path, state)
                    if state['completed'] % 25 == 0:
                        print(json.dumps(state), flush=True)
        state.update(running=False, status='completed')
    except BaseException as exc:
        state.update(running=False, status='stopped', error_type=type(exc).__name__)
        raise
    finally:
        write(state_path, state)


if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--directory',type=Path,default=BASE);parser.add_argument('--fresh-financials',action='store_true');args=parser.parse_args()
    BASE=args.directory.resolve();REUSE_SAVED_STATEMENTS=not args.fresh_financials
    if not BASE.is_relative_to(ROOT/'data/dvmg/current'):raise ValueError('Output outside current-data root')
    BASE.mkdir(parents=True, exist_ok=True)
    with (BASE / 'overview-acquisition.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        asyncio.run(main())

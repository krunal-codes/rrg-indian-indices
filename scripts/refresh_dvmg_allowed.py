#!/usr/bin/env python3
"""On-demand source-only refresh. New vintage, no overwriting saved evidence.

Collects data, builds and audits a candidate; activation requires --activate.
Uses the already configured Screener MCP connection and free yfinance only.
"""
import argparse
from datetime import datetime
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--activate',action='store_true');args=parser.parse_args()
    now=datetime.now(ZoneInfo('Asia/Kolkata'))
    directory=ROOT/'data/dvmg/current/source-only'/now.strftime('%Y%m%d-%H%M%S')
    def run(script,*arguments):
        subprocess.run([sys.executable,str(ROOT/'scripts'/script),*map(str,arguments)],cwd=ROOT,check=True)
    run('collect_dvmg_allowed_overviews.py','--directory',directory,'--fresh-financials')
    run('collect_dvmg_allowed_prices.py','--directory',directory)
    run('build_dvmg_allowed.py','--directory',directory,'--as-of',now.date().isoformat())
    run('audit_dvmg_allowed.py','--directory',directory)
    if args.activate:run('activate_dvmg_current.py','--directory',directory)
    print('Verified source-only snapshot: '+str(directory))


if __name__=='__main__':main()

"""Paired FII/DII provisional cash-market monthly history, in INR crore."""
from __future__ import annotations

import calendar
import csv
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re

from bs4 import BeautifulSoup
import requests

SOURCE_URL = 'https://www.moneycontrol.com/stocks/marketstats/fii_dii_activity/'
CACHE_PATH = Path(__file__).resolve().parents[1] / 'data/monthly_cash_fii_dii_history.csv'
MONTHS = {name: index for index, name in enumerate(calendar.month_name) if name}
MONTH_RE = re.compile(r'\b(' + '|'.join(MONTHS) + r')\s+(\d{4})\b')
FIELDS = ['monthIso', 'month', 'shortLabel', 'fiiNetCr', 'diiNetCr', 'combinedNetCr', 'isPartial', 'observedThrough', 'sourceUrl']


def _number(value: str) -> Decimal:
    return Decimal(value.replace(',', '').replace('−', '-').replace('₹', '').strip())


def parse_monthly_cash_history(html: str) -> list[dict]:
    soup = BeautifulSoup(html, 'html.parser')
    rows: dict[str, dict] = {}
    observed_dates = []
    partial = None
    for table in soup.find_all('table'):
        text = table.get_text(' ', strip=True)
        if 'FII Rs Crores' not in text or 'DII Rs Crores' not in text:
            continue
        for tr in table.find_all('tr'):
            cells = [td.get_text(' ', strip=True) for td in tr.find_all(['td', 'th'], recursive=False)]
            if len(cells) != 7:
                continue
            match = MONTH_RE.search(cells[0])
            daily = re.search(r'\b\d{2}-[A-Za-z]{3}-\d{4}\b', cells[0])
            if daily:
                try:
                    observed_dates.append(datetime.strptime(daily.group(), '%d-%b-%Y').date())
                except ValueError:
                    pass
            if not match and cells[0].lower() != 'month till date':
                continue
            try:
                buy_f, sell_f, net_f, buy_d, sell_d, net_d = map(_number, cells[1:])
            except InvalidOperation:
                continue
            if not all(v.is_finite() for v in [buy_f, sell_f, net_f, buy_d, sell_d, net_d]):
                continue
            # Reject changed/misaligned schemas rather than silently importing gross flows.
            if abs(buy_f - sell_f - net_f) > Decimal('.05') or abs(buy_d - sell_d - net_d) > Decimal('.05'):
                continue
            values = {'fiiNetCr': float(net_f), 'diiNetCr': float(net_d), 'combinedNetCr': float(net_f + net_d), 'sourceUrl': SOURCE_URL}
            if match:
                month, year = match.groups()
                iso = f'{year}-{MONTHS[month]:02d}'
                rows[iso] = dict(values, monthIso=iso, month=f'{month} {year}', shortLabel=f'{month[:3]} {year[2:]}', isPartial=False, observedThrough='')
            else:
                partial = values
    if observed_dates:
        last_day = max(observed_dates)
        observed = last_day.isoformat()
        for row in rows.values():
            row['observedThrough'] = observed
        iso = observed[:7]
        if partial is not None and iso not in rows:
            month = calendar.month_name[last_day.month]
            rows[iso] = dict(partial, monthIso=iso, month=f'{month} {last_day.year}', shortLabel=f'{month[:3]} {str(last_day.year)[2:]}', isPartial=True, observedThrough=observed)
    return [rows[key] for key in sorted(rows)]


def load_cached_history(path: Path = CACHE_PATH) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline='', encoding='utf-8') as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        for field in ['fiiNetCr', 'diiNetCr', 'combinedNetCr']:
            row[field] = float(row[field])
        row['isPartial'] = row['isPartial'].lower() == 'true'
    return rows


def fetch_monthly_cash_history(path: Path = CACHE_PATH, get=None) -> list[dict]:
    cached = load_cached_history(path)
    by_month = {row['monthIso']: row for row in cached}
    try:
        response = (get or requests.get)(SOURCE_URL, headers={'User-Agent': 'Mozilla/5.0'}, timeout=25)
        response.raise_for_status()
        fresh = parse_monthly_cash_history(response.text)
        if not fresh:
            raise ValueError('No validated paired cash-market monthly rows')
        for row in fresh:
            old = by_month.get(row['monthIso'])
            if old and (old['observedThrough'] > row['observedThrough'] or (not old['isPartial'] and row['isPartial'])):
                continue
            by_month[row['monthIso']] = row
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + '.tmp')
        with temporary.open('w', newline='', encoding='utf-8') as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(by_month[key] for key in sorted(by_month))
        temporary.replace(path)
    except (requests.RequestException, ValueError) as exc:
        print(f'Cash-flow history: using {len(cached)} cached months ({exc})')
    rows = [by_month[key] for key in sorted(by_month)]
    if not rows:
        return []
    # Ten years of completed months plus the current MTD observation, when supplied.
    latest_year, latest_month = map(int, rows[-1]['monthIso'].split('-'))
    cutoff = f'{latest_year - 10:04d}-{latest_month:02d}'
    return [row for row in rows if row['monthIso'] >= cutoff]

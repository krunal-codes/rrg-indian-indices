"""Offline comparison of bounded DalalOS responses with reviewed filing facts.

No provider requests, scores or historical availability inference.
"""
from decimal import Decimal
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    base = ROOT / 'research/dvmg/reports'
    output = base / 'pilot-dalalos'
    facts = json.loads((base / 'pilot-coverage-extension/curated-financial-facts.json').read_text())['facts']
    mapping = {
        'total_income': ('income', 'total_income'),
        'profit_after_tax': ('income', 'net_income'),
        'profit_attributable_to_parent': ('income', 'net_income_owners'),
        'profit_attributable_to_non_controlling_interests': ('income', 'net_income_nci'),
        'profit_before_tax': ('income', 'pretax_income'),
        'total_assets': ('balance_sheet', 'total_assets'),
        'cash_flow_from_operations': ('cash_flow', 'operating_cash_flow'),
    }
    comparisons = []
    sources = []
    periods = []
    for symbol, filename in [('TCS', 'tcs-annual.json'), ('BAJFINANCE', 'bajaj-annual.json')]:
        path = output / filename
        raw = path.read_bytes()
        response = json.loads(raw, parse_float=Decimal)
        data = response['data']
        assert response['status'] == 'success'
        assert data['nse_symbol'] == symbol and data['currency'] == 'INR'
        assert data['statement_scope']['served'] == 'consolidated'
        assert len(data['periods']) == 1
        period = data['periods'][0]
        assert period['period_start'] == '2025-04-01' and period['period_end'] == '2026-03-31'
        assert period['months'] == 12 and period['flow_basis'] == 'annual'
        sources.append({'path': str(path.relative_to(ROOT)), 'sha256': hashlib.sha256(raw).hexdigest()})
        periods.append({'symbol': symbol, 'as_of': response['as_of'],
                        'cached_at': response['cached_at'], 'stale': response['stale'],
                        'freshness': response['freshness'], 'document_check': period['document_check'],
                        'credits_charged': response['meta']['credits_charged'],
                        'point_in_time_ready': False})
        selected = dict(mapping)
        if symbol == 'TCS':
            selected['revenue_from_operations'] = ('income', 'revenue_from_operations')
        else:
            selected['total_income'] = ('income', 'total_revenue')
            selected['interest_income'] = ('income', 'interest_income')
        for fact in facts:
            if fact['symbol'] != symbol or fact['metric'] not in selected:
                continue
            assert fact['statement_basis'] == 'consolidated'
            assert fact['period_end'] == period['period_end']
            if fact['period_kind'] == 'annual':
                assert fact['period_start'] == period['period_start']
            section, field = selected[fact['metric']]
            reported = Decimal(str(period[section][field])) / Decimal('10000000')
            reviewed = Decimal(fact['value_inr_crore'])
            comparisons.append({'symbol': symbol, 'fact_id': fact['fact_id'],
                                'vendor_field': f'{section}.{field}',
                                'vendor_value_inr_crore': str(reported),
                                'reviewed_value_inr_crore': str(reviewed),
                                'vendor_minus_reviewed_inr_crore': str(reported - reviewed),
                                'status': 'exact_match' if reported == reviewed else 'unresolved_basis_or_value_difference'})
    result = {'scope': 'Selected consolidated FY26 figures only; no general accuracy certification',
              'sources': sources, 'periods': periods, 'comparisons': comparisons,
              'exact_matches': sum(c['status'] == 'exact_match' for c in comparisons),
              'differences': sum(c['status'] != 'exact_match' for c in comparisons),
              'pit_ready': False}
    (output / 'crosscheck.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'comparisons': len(comparisons), 'exact_matches': result['exact_matches'], 'differences': result['differences']}))


if __name__ == '__main__':
    main()

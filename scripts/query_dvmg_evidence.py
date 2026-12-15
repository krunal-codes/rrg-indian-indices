"""Read-only, conflict-aware views over the Phase 3 local evidence store.

Knowledge cutoff and a claimed historical period are separate query arguments.
These views select evidence; they calculate no feature, score or execution price.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from decimal import Decimal
import json
from pathlib import Path

from dvmg_store import EvidenceStore, ROOT, canonical, now, utc, version_evidence_sources


def amount(value: str) -> str:
    number = Decimal(value)
    if not number.is_finite():
        raise ValueError('Non-finite evidence value')
    if number == 0:
        return '0'
    plain = format(number, 'f')
    return plain.rstrip('0').rstrip('.') if '.' in plain else plain


def candidates(store, as_of, kind, entity, mode):
    result = []
    for row in store.query(as_of, kind=kind, entity=entity, mode=mode):
        payload = json.loads(row['payload_json'])
        sources = [r['source_key'] for r in store.evidence_at(row['observation_key'], as_of)
                   if r['role'] == 'original' and r['status'] == 'verified']
        result.append({'observation_key': row['observation_key'], 'entity_ref': row['entity_ref'],
                       'available_observed_at': row['available_observed_at'], 'payload': payload,
                       'source_keys': sources, 'quality': json.loads(row['quality_json'])})
    return result


def eligible_versions(store, as_of):
    if store.schema_version < 2:
        return [], ['schema_v1_relationship_knowledge_time_unavailable']
    cutoff = utc(as_of)
    result, issues = [], []
    for row in store.db.execute('SELECT * FROM version_link_observations WHERE first_observed_at<=?', (cutoff,)):
        edge = dict(row)
        evidence = json.loads(edge['evidence_json'])
        try:
            keys = [edge['before_source_key'], edge['after_source_key'], *version_evidence_sources(evidence)]
        except ValueError:
            issues.append('version_relationship_evidence_incomplete')
            continue
        valid = True
        for key in keys:
            source = store.db.execute('SELECT * FROM sources WHERE source_key=?', (key,)).fetchone()
            if source is None or source['status'] != 'verified' or source['first_observed_at'] > cutoff or (source['retrieved_at'] and source['retrieved_at'] > cutoff):
                valid = False
                break
        if valid:
            edge['evidence'] = evidence
            result.append(edge)
    return result, sorted(set(issues))


def resolve(items, edges, *, revision=False):
    graph = defaultdict(set)
    for edge in edges:
        graph[edge['before_source_key']].add(edge['after_source_key'])

    def descendants(start):
        visited, pending = set(), list(graph[start])
        while pending:
            node = pending.pop()
            if node not in visited:
                visited.add(node)
                pending.extend(graph[node] - visited)
        return visited

    nodes = {key for item in items for key in item['source_keys']}
    reach = {key: descendants(key) for key in nodes}
    invalid_graph = any(key in reach[key] for key in nodes)
    winners = [item for item in items if not any((reach[key] & nodes) - {key} for key in item['source_keys'])]
    if any(not item['source_keys'] for item in items):
        status, state, value = 'evidence_unavailable', None, None
    elif invalid_graph or not winners:
        status, state, value = 'version_conflict', None, None
    else:
        values = set()
        for item in winners:
            payload = item['payload']
            if revision:
                state, value = payload['state'], payload.get('value')
            else:
                value = payload.get('value_inr_crore')
                state = 'missing' if value is None else 'numeric'
            if state == 'numeric':
                value = amount(value)
            elif state in ('nil', 'empty', 'missing', 'removed'):
                value = None
            values.add((state, value))
        if len(values) != 1:
            status, state, value = 'conflict', None, None
        else:
            state, value = next(iter(values))
            status = ('removed' if state == 'removed' else 'unavailable' if state in ('nil', 'empty', 'missing')
                      else 'selected' if len(winners) == 1 else 'consistent_observations')
    return {'status': status, 'state': state, 'value': value,
            'selected_observation_key': winners[0]['observation_key'] if len(winners) == 1 and status not in ('conflict', 'version_conflict', 'evidence_unavailable') else None,
            'candidate_observation_keys': [x['observation_key'] for x in items if x['observation_key']],
            'selected_source_keys': sorted({key for item in winners for key in item['source_keys']}) if status not in ('conflict','version_conflict','evidence_unavailable') else [],
            'quality': sorted({flag for item in items for flag in item['quality']})}


def financial_view(store, as_of, *, entity=None, mode='observed'):
    grouped, dimensions = defaultdict(list), {}
    for item in candidates(store, as_of, 'financial', entity, mode):
        f = item['payload']
        scope = {key: f.get(key) for key in ['statement_basis', 'accounting_regime', 'accounting_model',
                                           'period_start', 'period_end', 'period_kind', 'metric', 'metric_definition']}
        scope.update(entity_ref=item['entity_ref'], normalized_unit='INR crore')
        incomplete = any(not scope[k] for k in ['statement_basis','accounting_regime','accounting_model','period_kind'])
        scope['scope_status'] = 'incomplete' if incomplete else 'explicit'
        if incomplete:
            scope['unverified_scope_source_keys'] = item['source_keys']
        key = canonical(scope)
        grouped[key].append(item); dimensions[key] = scope
    edges, issues = eligible_versions(store, as_of) if mode == 'observed' else ([], [])
    return {'view': 'financial', 'as_of': utc(as_of), 'mode': mode, 'relationship_issues': issues,
            'groups': [{'dimensions': dimensions[key], **resolve(grouped[key], edges)} for key in sorted(grouped)],
            'limitation': 'Observed reported values and explicit conflicts; not certified financial quality or a complete statement'}


def revision_view(store, as_of, *, entity=None, mode='observed'):
    items = candidates(store, as_of, 'revision_fact', entity, mode)
    bases = defaultdict(set)
    for item in items:
        f = item['payload']
        if f['aspects']['concept'].endswith('}NatureOfReportStandaloneConsolidated') and f['state'] == 'text':
            for source in item['source_keys']:
                bases[source].add(f['value'])
    basis = {key: next(iter(value)) for key, value in bases.items() if len(value) == 1}
    edges, issues = eligible_versions(store, as_of) if mode == 'observed' else ([], [])
    # An edge does not supersede financial facts across reporting bases. Unknown
    # filing basis remains separated per source, rather than guessed from ticker.
    applicable = []
    for edge in edges:
        before, after = edge['before_source_key'], edge['after_source_key']
        if before not in basis or after not in basis or basis[before] != basis[after]:
            issues.append('version_filing_basis_unavailable_or_incompatible')
        else:
            applicable.append(edge)
    groups, dimensions = defaultdict(list), {}
    for item in items:
        sources = item['source_keys']
        scoped = {basis[source] for source in sources if source in basis}
        filing_basis = next(iter(scoped)) if len(scoped) == 1 else 'unverified:' + canonical(sources)
        scope = {'entity_ref': item['entity_ref'], 'filing_statement_basis': filing_basis,
                 'aspects': item['payload']['aspects']}
        key = canonical(scope); groups[key].append(item); dimensions[key] = scope
    for key, group in list(groups.items()):
        for edge in applicable:
            if not any(edge['before_source_key'] in item['source_keys'] for item in group):
                continue
            for change in edge['evidence'].get('changes', []):
                before, after = change.get('before'), change.get('after')
                if change.get('kind') == 'removed' and before and after is None and before['aspects'] == dimensions[key]['aspects']:
                    group.append({'observation_key': None, 'source_keys': [edge['after_source_key']],
                                  'quality': ['explicit_removed_fact_in_observed_revision'],
                                  'payload': {'state': 'removed', 'value': None}})
    return {'view': 'revision', 'as_of': utc(as_of), 'mode': mode,
            'eligible_version_relationships': len(applicable), 'relationship_issues': sorted(set(issues)),
            'groups': [{'dimensions': dimensions[key], **resolve(groups[key], applicable, revision=True)} for key in sorted(groups)],
            'limitation': 'Supported flat XML facts only; nil/empty/removal stay missing, and exchange labels do not certify first publication'}


def membership_view(store, as_of, claimed_date, *, mode='observed'):
    # Require an exact date; never interpolate backward from the post-event set.
    from datetime import date
    if date.fromisoformat(claimed_date).isoformat() != claimed_date:
        raise ValueError('Membership date must use YYYY-MM-DD')
    rows = [r for r in store.query(as_of, kind='membership', mode=mode)
            if r['entity_ref'] == 'index:nse:nifty_500' and r['period_end'] == claimed_date]
    variants, observations = {}, []
    for row in rows:
        members = [dict(r) for r in store.db.execute('''SELECT s.isin,s.series,s.instrument_kind,m.symbol_as_returned,m.identity_basis
            FROM membership_members m JOIN securities s USING(security_key)
            WHERE observation_key=? ORDER BY s.isin,m.symbol_as_returned''', (row['observation_key'],))]
        payload = json.loads(row['payload_json'])
        if len(members) != payload['members']:
            raise ValueError('Stored membership cardinality mismatch')
        variants[canonical(members)] = members
        observations.append(row['observation_key'])
    status = 'unavailable' if not variants else 'selected' if len(variants) == 1 else 'conflict'
    return {'view': 'membership', 'as_of': utc(as_of), 'claimed_date': claimed_date, 'mode': mode,
            'status': status, 'members': next(iter(variants.values())) if len(variants) == 1 else [],
            'candidate_observation_keys': observations,
            'limitation': 'Exact vendor-claimed date, known locally by cutoff; membership components do not imply tradability or certified historical aliases'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('view', choices=['financial','revision','membership'])
    parser.add_argument('--database', type=Path, default=ROOT/'data/dvmg/evidence.sqlite')
    parser.add_argument('--as-of', required=True, help='Aware knowledge cutoff or now')
    parser.add_argument('--mode', choices=['observed','original-vintage'], default='observed')
    parser.add_argument('--entity')
    parser.add_argument('--claimed-date')
    parser.add_argument('--summary', action='store_true')
    args = parser.parse_args()
    store = EvidenceStore.readonly(args.database)
    try:
        cutoff = now() if args.as_of == 'now' else args.as_of
        if args.view == 'membership':
            if not args.claimed_date:
                parser.error('--claimed-date is required for membership')
            result = membership_view(store,cutoff,args.claimed_date,mode=args.mode)
        else:
            fn = financial_view if args.view == 'financial' else revision_view
            result = fn(store,cutoff,entity=args.entity,mode=args.mode)
        if args.summary:
            if 'groups' in result:
                statuses = defaultdict(int)
                for group in result.pop('groups'):
                    statuses[group['status']] += 1
                result['status_counts'] = dict(statuses)
                result['groups_count'] = sum(statuses.values())
            else:
                result['members_count'] = len(result.pop('members'))
        print(json.dumps(result,indent=2))
    finally:
        store.close()


if __name__ == '__main__':
    main()

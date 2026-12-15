"""Import the already-reviewed bounded pilot; makes no provider/network requests."""
from __future__ import annotations

import argparse
import csv
from decimal import Decimal
import io
import json
from pathlib import Path
import subprocess
import zipfile

from audit_dvmg_revision import compare_instances, parse_instance
from audit_dvmg_financials import verify_archive_member
from audit_dvmg_terminal import select_equity_row, verify_document_identity
from audit_dvmg_transition import assemble_pages
from dvmg_pilot import amount_in_crore
from dvmg_store import EvidenceStore, ROOT, canonical, digest, now, rebuild

BASE = Path('research/dvmg/reports')
DEFAULT_DB = ROOT / 'data/dvmg/evidence.sqlite'


class PilotImport:
    def __init__(self, store: EvidenceStore):
        self.store = store
        self.reports = {}
        self.originals = []
        self.pages = {}

    def report(self, name):
        path = str(BASE / name)
        if path not in self.reports:
            self.reports[path] = self.store.report(path)
        return self.reports[path]

    def source_entry(self, entry, ref, *, quarantine=False):
        sha = None
        if all(entry.get(k) is not None for k in ['local_path', 'sha256', 'bytes']):
            sha = self.store.artifact(entry['local_path'], expected_sha=entry['sha256'], expected_bytes=entry['bytes'])
        state = 'quarantined' if quarantine or str(entry.get('status', '')).startswith('quarantined') else 'verified' if sha else 'unavailable'
        key = self.store.source(ref, entry, status=state, artifact_sha=sha)
        if state == 'verified':
            self.originals.append((entry, key))
        elif state == 'quarantined':
            self.store.observe('evidence_issue', 'evidence', ref, entry, links=[(key, 'quarantine')],
                               quality=['quarantined_document_identity', 'not_original_evidence'])
        return key

    def manifests(self):
        # Explicit input families only; do not crawl unrelated account/cache files.
        paths = [BASE / 'pilot/artifact-manifest.json', BASE / 'pilot-followup/artifact-manifest.json',
                 BASE / 'pilot-membership-transition/artifact-manifest.json',
                 BASE / 'pilot-membership-transition/browser-artifact-manifest.json',
                 BASE / 'pilot-dhfl-terminal/artifact-manifest.json',
                 BASE / 'pilot-dhfl-terminal/browser-artifact-manifest.json',
                 BASE / 'pilot-dhfl-terminal/bhavcopy-manifest.json',
                 *sorted((ROOT / BASE / 'pilot-coverage-extension').rglob('artifact-manifest.json'))]
        paths = sorted({str(p.relative_to(ROOT) if p.is_absolute() else p) for p in paths})
        for path in paths:
            data, _ = self.store.report(path)
            for i, entry in enumerate(data.get('artifacts', [])):
                self.source_entry(entry, f'{path}#/artifacts/{i}')
            for i, entry in enumerate(data.get('quarantined_exports', [])):
                self.source_entry(entry, f'{path}#/quarantined_exports/{i}', quarantine=True)
        for path in ['pilot-followup/corporate-action-source.json', 'pilot-followup/bhavcopy-sample.json',
                     'pilot-dhfl/exchange-archive-manifest.json']:
            data, _ = self.report(path)
            entries = data.get('sources', [data])
            for i, entry in enumerate(entries):
                self.source_entry(entry, f'{path}#/{i}')

    def original(self, *, sha=None, source_id=None, url=None):
        matches = [(e, k) for e, k in self.originals if
                   (sha is None or e.get('sha256') == sha) and
                   (source_id is None or e.get('id') == source_id) and
                   (url is None or e.get('url') == url)]
        if not matches:
            raise ValueError(f'No verified original source for {source_id or sha or url}')
        # Same immutable bytes/URL may occur in several reports; choose deterministically.
        return sorted(matches, key=lambda pair: pair[1])[0]

    def financials(self):
        count = 0
        for path in ['pilot/curated-financial-facts.json', 'pilot-coverage-extension/curated-financial-facts.json']:
            batch, report = self.report(path)
            for f in batch['facts']:
                source, key = self.original(sha=f['source_sha256'], source_id=f['source_id'], url=f['source_url'])
                verify_archive_member(self.store.root, source)
                if source.get('symbol') != f['symbol'] or amount_in_crore(f['reported_value'], f['reported_unit']) != f['value_inr_crore']:
                    raise ValueError('Financial issuer/unit/source mismatch')
                if source['sha256'] not in self.pages:
                    info = subprocess.check_output(['pdfinfo', str(self.store.root / source['local_path'])], text=True)
                    self.pages[source['sha256']] = int(next(line.split(':', 1)[1] for line in info.splitlines() if line.startswith('Pages:')))
                if not 1 <= f['pdf_page_1_based'] <= self.pages[source['sha256']]:
                    raise ValueError('Financial source page outside document')
                if f['value_inr_crore'] is not None and not Decimal(f['value_inr_crore']).is_finite():
                    raise ValueError('Non-finite financial value')
                quality = ['uncertified_publication', 'selected_periods_only']
                for field in ['accounting_regime', 'accounting_model', 'period_kind']:
                    if not f.get(field):
                        quality.append(field + '_unavailable')
                if f.get('audit_opinion') == 'disclaimer_of_opinion':
                    quality.append('audit_disclaimer')
                if f.get('period_heading_conflict'):
                    quality.append('period_heading_conflict')
                security = self.store.security(f['historical_isin'], 'EQ', 'equity') if f.get('historical_isin') else None
                natural = f.get('fact_id') or digest([f['symbol'], f['source_id'], f['statement_basis'], f['period_start'], f['period_end'], f['metric']])
                self.store.observe('financial', 'pilot:' + f['symbol'], natural, f,
                    links=[(key, 'original'), (report, 'curation')], quality=quality,
                    security=security, period_start=f['period_start'], period_end=f['period_end'],
                    reviewed_at=f.get('reviewed_at', batch.get('reviewed_at')))
                count += 1
        return count

    def revisions(self):
        manifest, report = self.report('pilot-kei-revision/xml-retrieval.json')
        comparison, compared = self.report('pilot-kei-revision/comparison.json')
        discovery, discovered = self.report('pilot/metadata-discovery.json')
        requests = [r for r in discovery['requests'] if r['symbol'] == 'KEI']
        metadata_links = []
        records = {}
        for i, request in enumerate(requests):
            metadata_links.append((self.source_entry(request, f'KEI-original-metadata:{i}'), 'supporting'))
            records.update({str(r['sequence_id']): r for r in request['records']})
        facts, keys = [], []
        for entry in sorted(manifest['attempts'], key=lambda e: e['sequence_id']):
            record = records.get(entry['sequence_id'])
            if record is None or record['xbrl_url'] != entry['url']:
                raise ValueError('Revision URL differs from original exchange metadata')
            source = self.source_entry(entry, 'KEI-XML:' + entry['sequence_id'])
            raw = (self.store.root / entry['local_path']).read_bytes()
            parsed = parse_instance(raw)
            # Do not depend on current ticker resolution for security identity.
            required = {'Symbol': 'KEI', 'ISIN': 'INE878B01027', 'NatureOfReportStandaloneConsolidated': 'Standalone'}
            for name, value in required.items():
                matches = [f for f in parsed if f['context_id'] == 'OneD' and f['aspects']['concept'].endswith('}' + name)]
                if len(matches) != 1 or matches[0]['value'] != value:
                    raise ValueError('Unexpected revision issuer/reporting basis')
            saved, curated = self.report(f'pilot-kei-revision/facts-{entry["sequence_id"]}.json')
            if canonical(saved) != canonical(parsed):
                raise ValueError('Parsed revision differs from curated snapshot')
            for f in parsed:
                self.store.observe('revision_fact', 'pilot:KEI', entry['sequence_id'] + ':' + digest(f['aspects']), f,
                    links=[(source, 'original'), (report, 'supporting'), (curated, 'curation'), *metadata_links],
                    quality=['uncertified_publication', 'flat_xbrl_only', 'not_taxonomy_validated'],
                    period_end='2026-06-30')
            facts.append(parsed); keys.append(source)
        actual = compare_instances(*facts)
        for field in ['before_facts', 'after_facts', 'unchanged_facts', 'changes']:
            if actual[field] != comparison[field]:
                raise ValueError('Revision comparison mismatch')
        self.store.record_version(*keys, 'exchange_labelled_revision_current_bytes',
            {'comparison_source': compared, 'metadata_source': discovered,
             'changes': actual['changes'], 'original_vintage_certified': False})

    def membership(self):
        transition, reconciliation = self.report('pilot-membership-transition/reconciliation.json')
        for label, date in [('pre', '20260929'), ('post', '20260930')]:
            reports = [self.report(f'pilot-membership-transition/dalalos-{label}-{date}{suffix}.json') for suffix in ['', '-page2']]
            as_of = f'{date[:4]}-{date[4:6]}-{date[6:]}'
            members = assemble_pages([d for d, _ in reports], as_of)
            obs = self.store.observe('membership', 'index:nse:nifty_500', as_of,
                {'claimed_as_of': as_of, 'members': len(members), 'membership_content_sha256': digest(members), 'weights_available': False,
                 'history_start_as_reported': reports[0][0]['data']['history_start'],
                 'point_in_time_ready': False},
                links=[(s, 'supporting') for _, s in reports] + [(reconciliation, 'curation')],
                quality=['uncertified_publication', 'vendor_historical_record', 'resolved_symbols_not_historical_aliases'], period_end=as_of)
            for row in members:
                # Index components do not certify a tradable equity series.
                component = self.store.security(row['isin'], 'INDEX_COMPONENT', 'index_component')
                self.store.db.execute('INSERT OR IGNORE INTO membership_members VALUES (?,?,?,?)',
                    (obs, component, row['nse_symbol'], 'vendor resolved identity; historical alias/tradability unverified'))
        for key, effective in [('inclusion', '2026-09-07'), ('exclusion', '2026-12-07')]:
            evidence, source = self.original(source_id='heg-dummy-' + key)
            self.store.observe('event', 'index:nse:nifty_500', 'heg-dummy-' + key,
                {'event_type': 'dummy_index_' + key, 'effective_date': effective,
                 **transition['dummy_component_evidence']}, links=[(source, 'original'), (reconciliation, 'curation')],
                quality=['uncertified_publication', 'index_accounting_not_trade_price', 'historical_isin_unverified'], period_end=effective)
        candidate, source = self.report('pilot-membership-transition/uti-candidate-table.json')
        original, key = self.original(sha=candidate['source']['sha256'])
        self.store.observe('evidence_issue', 'index:nse:nifty_500', 'uti-candidate-table', candidate,
            links=[(key, 'original'), (source, 'curation')], quality=['quarantined_date_and_scope', 'no_isin', 'no_historical_membership_admission'])

    def events_and_prices(self):
        terminal, report = self.report('pilot-dhfl-terminal/terminal-reconciliation.json')
        security = self.store.security(terminal['legacy_isin'], 'EQ', 'equity')
        for field, source_id in [('proposal', 'dhfl-no-equity-consideration'), ('suspension', 'dhfl-nse-suspension')]:
            entry, key = self.original(source_id=source_id)
            text = subprocess.check_output(['pdftotext', '-layout', str(self.store.root / entry['local_path']), '-'], text=True)
            verify_document_identity(text, entry['document_kind'])
            self.store.observe('event', 'pilot:DHFL', field, terminal[field],
                links=[(key, 'original'), (report, 'curation')], security=security,
                quality=['uncertified_publication', 'proposal_not_settlement'] if field == 'proposal' else ['uncertified_publication', 'suspension_not_extinguishment'])
        later = terminal['later_extinguishment_finding']
        key = self.source_entry(later['source'], 'DHFL-later-regulator-finding')
        self.store.observe('event', 'pilot:DHFL', 'later-extinguishment-finding', later,
            links=[(key, 'original'), (report, 'curation')], security=security,
            quality=['later_finding_not_contemporary_signal', 'terminal_cash_unavailable', 'exact_cancellation_date_unavailable'])
        for field in ['delisting', 'resolution_implementation']:
            self.store.observe('event', 'pilot:DHFL', field, terminal[field], links=[(report, 'curation')],
                security=security, quality=['web_only_source', 'exact_bytes_not_certified', 'not_share_cancellation_date'])
        for snapshot in terminal['bhavcopy_observations']:
            entry = snapshot['source']
            _, key = self.original(sha=entry['sha256'])
            with zipfile.ZipFile(io.BytesIO((self.store.root / entry['local_path']).read_bytes())) as archive:
                members = archive.infolist()
                if len(members) != 1 or members[0].file_size > 10_000_000:
                    raise ValueError('Unexpected bhavcopy members')
                rows = list(csv.DictReader(io.StringIO(archive.read(members[0]).decode())))
            selected = select_equity_row(rows, entry['requested_date'])
            if selected != snapshot['equity_row']:
                raise ValueError('Terminal quote does not match original security/session')
            self.store.observe('price', 'pilot:DHFL', entry['requested_date'], snapshot,
                links=[(key, 'original'), (report, 'curation')], security=security, period_end=entry['requested_date'],
                quality=['observed_close_not_executable_fill'] + (['equity_quote_unavailable'] if selected is None else []))
        split, report = self.report('pilot-followup/split-reconciliation.json')
        key = self.source_entry(split['source_circular'], 'TATASTEEL-split-circular')
        links = [(key, 'original'), (report, 'curation')]
        for i, source in enumerate(split['source_bhavcopies']):
            links.append((self.source_entry(source, f'TATASTEEL-split-bhavcopy:{i}'), 'supporting'))
        self.store.observe('event', 'pilot:TATASTEEL', '2022-07-28-split', split, links=links,
            quality=['one_split_only', 'cache_already_split_adjusted', 'historical_security_mapping_unverified'], period_end=split['ex_date'])

    def run(self):
        with self.store.db:
            self.manifests()
            financials = self.financials()
            self.revisions()
            self.membership()
            self.events_and_prices()
        return {'input_financial_facts': financials, **self.store.verify()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    build = sub.add_parser('import-pilot'); build.add_argument('--database', type=Path, default=DEFAULT_DB)
    build.add_argument('--snapshot', type=Path, default=ROOT / 'data/dvmg/evidence-snapshot.json')
    check = sub.add_parser('verify'); check.add_argument('--database', type=Path, default=DEFAULT_DB)
    query = sub.add_parser('query'); query.add_argument('--database', type=Path, default=DEFAULT_DB)
    query.add_argument('--as-of', required=True, help='Timezone-aware instant or now')
    query.add_argument('--kind'); query.add_argument('--entity'); query.add_argument('--mode', choices=['observed', 'original-vintage'], default='observed')
    query.add_argument('--count', action='store_true', help='Return count instead of full observations')
    restore = sub.add_parser('rebuild'); restore.add_argument('--snapshot', type=Path, required=True)
    restore.add_argument('--database', type=Path, required=True)
    args = parser.parse_args()
    store = None
    try:
        if args.command == 'import-pilot':
            store = EvidenceStore(args.database)
            result = PilotImport(store).run()
            args.snapshot.parent.mkdir(parents=True, exist_ok=True)
            args.snapshot.write_text(json.dumps(store.snapshot(), indent=2) + '\n')
        elif args.command == 'rebuild':
            store = rebuild(json.loads(args.snapshot.read_text()), args.database)
            result = store.verify()
        else:
            store = EvidenceStore.readonly(args.database)
            result = store.verify() if args.command == 'verify' else store.query(
                now() if args.as_of == 'now' else args.as_of, kind=args.kind, entity=args.entity, mode=args.mode)
            if args.command == 'query' and args.count:
                result = {'matching_observations': len(result), 'mode': args.mode, 'as_of': args.as_of}
        print(json.dumps(result, indent=2))
    finally:
        if store is not None:
            store.close()


if __name__ == '__main__':
    main()

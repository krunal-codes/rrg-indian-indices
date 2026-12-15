"""Local append-only evidence store. All Phase 3 v1 records are non-certified.

SQLite is an offline research layer, not a production score or trading service.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
TABLES_V1 = ('store_meta', 'artifacts', 'sources', 'securities', 'observations',
          'evidence_links', 'membership_members', 'version_links')
TABLES = (*TABLES_V1, 'version_link_observations')


def canonical(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def digest(value) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def utc(value: str) -> str:
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError('An explicit timezone is required')
    return parsed.astimezone(timezone.utc).isoformat(timespec='microseconds').replace('+00:00', 'Z')


def now() -> str:
    return utc(datetime.now(timezone.utc).isoformat())


def relative_file(root: Path, value: str) -> Path:
    path = Path(value)
    if path.is_absolute() or '..' in path.parts:
        raise ValueError('Evidence paths must be relative to the project')
    result = (root / path).resolve()
    if not result.is_relative_to(root.resolve()):
        raise ValueError('Evidence path escapes the project')
    return result


class EvidenceStore:
    def __init__(self, path: Path, *, root: Path = ROOT, observed_at: str | None = None,
                 schema_version: int = 2):
        self.root = root
        self.observed_at = utc(observed_at) if observed_at else now()
        existed = path.exists()
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript((ROOT / 'research/dvmg/schema/001_evidence.sql').read_text())
        self.schema_version = int(self.db.execute("SELECT value FROM store_meta WHERE key='schema_version'").fetchone()[0])
        if schema_version not in (1, 2) or self.schema_version not in (1, 2) or self.schema_version > schema_version:
            raise ValueError('Unsupported schema version')
        if self.schema_version == 1 and schema_version == 2:
            if existed:
                directory = path.parent / 'backups'
                directory.mkdir(exist_ok=True)
                backup_path = directory / (path.stem + '-v1-' + self.observed_at.replace(':', '').replace('.', '') + '.sqlite')
                if backup_path.exists():
                    raise ValueError('Refuse to overwrite a migration backup')
                backup = sqlite3.connect(backup_path)
                try:
                    self.db.backup(backup)
                finally:
                    backup.close()
            # SQL contains only DDL and the schema marker. Row imports below use
            # explicit bindings; legacy fact/source/link rows remain unchanged.
            self.db.executescript('BEGIN;\n' + (ROOT / 'research/dvmg/schema/002_version_knowledge.sql').read_text())
            try:
                for row in self.db.execute('SELECT * FROM version_links').fetchall():
                    self.db.execute('INSERT INTO version_link_observations VALUES (?,?,?,?,?,?,?)',
                        (row['before_source_key'],row['after_source_key'],row['relation'],
                         digest(json.loads(row['evidence_json'])),self.observed_at,
                         'migration_observation',row['evidence_json']))
                self.db.commit()
            except Exception:
                self.db.rollback()
                raise
            self.schema_version = 2
        for table in self.tables[1:]:
            for action in ['UPDATE', 'DELETE']:
                self.db.execute(f"CREATE TRIGGER IF NOT EXISTS immutable_{table}_{action.lower()} BEFORE {action} ON {table} BEGIN SELECT RAISE(ABORT, 'evidence is append-only'); END")

    @classmethod
    def readonly(cls, path: Path, *, root: Path = ROOT):
        obj = cls.__new__(cls)
        obj.root, obj.observed_at = root, now()
        obj.db = sqlite3.connect('file:' + quote(str(path.resolve())) + '?mode=ro', uri=True)
        obj.db.row_factory = sqlite3.Row
        obj.schema_version = int(obj.db.execute("SELECT value FROM store_meta WHERE key='schema_version'").fetchone()[0])
        if obj.schema_version not in (1, 2):
            obj.close()
            raise ValueError('Unsupported schema version')
        return obj

    @property
    def tables(self):
        return TABLES_V1 if self.schema_version == 1 else TABLES

    def close(self):
        self.db.close()

    def artifact(self, path: str, *, expected_sha: str | None = None, expected_bytes: int | None = None,
                 freeze: bool = False) -> str:
        file = relative_file(self.root, path)
        raw = file.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        if not raw or (expected_sha is not None and sha != expected_sha) or (expected_bytes is not None and len(raw) != expected_bytes):
            raise ValueError(f'Evidence hash/length mismatch: {path}')
        if freeze:
            # Freeze derived reports as well: later report edits cannot destroy a rebuild.
            target = self.root / 'data/dvmg/store_artifacts' / (sha + file.suffix)
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and target.read_bytes() != raw:
                raise ValueError('Content-addressed artifact collision')
            if not target.exists():
                target.write_bytes(raw)
            path = str(target.relative_to(self.root))
        self.db.execute('INSERT OR IGNORE INTO artifacts VALUES (?,?,?)', (sha, len(raw), path))
        existing = self.db.execute('SELECT bytes FROM artifacts WHERE sha256=?', (sha,)).fetchone()
        if existing['bytes'] != len(raw):
            raise ValueError('Artifact hash has conflicting size')
        return sha

    def source(self, evidence_ref: str, metadata: dict, *, status='verified', artifact_sha=None) -> str:
        retrieved = utc(metadata['retrieved_at']) if metadata.get('retrieved_at') else None
        key = digest([evidence_ref, status, artifact_sha, metadata])
        self.db.execute('INSERT OR IGNORE INTO sources VALUES (?,?,?,?,?,?,?,?)',
            (key, artifact_sha, metadata.get('url'), evidence_ref, status, retrieved,
             self.observed_at, canonical(metadata)))
        return key

    def report(self, relative_path: str) -> tuple[dict, str]:
        file = relative_file(self.root, relative_path)
        data = json.loads(file.read_text())
        sha = self.artifact(relative_path, freeze=True)
        key = self.source(relative_path, {'report_path': relative_path, 'evidence_kind': 'derived_report'}, artifact_sha=sha)
        return data, key

    def security(self, isin: str, series: str, kind: str) -> str:
        if not re.fullmatch(r'IN[A-Z0-9]{10}', isin) or not series:
            raise ValueError('Explicit ISIN and series required')
        key = f'{isin}:{series}:{kind}'
        self.db.execute('INSERT OR IGNORE INTO securities VALUES (?,?,?,?)', (key, isin, series, kind))
        return key

    def observe(self, kind: str, entity: str, natural_key: str, payload: dict, *, links: list[tuple[str, str]],
                quality: list[str], security: str | None = None, period_start: str | None = None,
                period_end: str | None = None, reviewed_at: str | None = None) -> str:
        if payload.get('point_in_time_ready') or payload.get('public_available_at') is not None:
            raise ValueError('Phase 3 v1 does not certify historical publication')
        if kind in ('financial', 'revision_fact') and not any(role == 'original' for _, role in links):
            raise ValueError('Financial observations require verified original evidence')
        for value in [period_start, period_end]:
            if value is not None:
                datetime.strptime(value, '%Y-%m-%d')
        if period_start and period_end and period_start > period_end:
            raise ValueError('Reversed statement period')
        clocks = [self.observed_at]
        if reviewed_at:
            clocks.append(utc(reviewed_at))
        if not links:
            raise ValueError('Observation needs explicit evidence')
        for key, _ in links:
            source = self.db.execute('SELECT retrieved_at, first_observed_at FROM sources WHERE source_key=?', (key,)).fetchone()
            if source is None:
                raise ValueError('Unknown evidence source')
            clocks.extend(t for t in source if t is not None)
        # Additional review/support links do not duplicate the same original fact.
        # Each link has its own observation clock, exposed only after that cutoff.
        originals = sorted(key for key, role in links if role == 'original')
        provenance = originals if originals else sorted(links)
        key = digest([kind, entity, natural_key, payload, provenance, sorted(set(quality)), security, period_start, period_end])
        self.db.execute('INSERT OR IGNORE INTO observations VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
            (key, kind, entity, security, natural_key, period_start, period_end,
             self.observed_at, max(clocks), None, canonical(sorted(set(quality))), canonical(payload)))
        for source, role in links:
            self.db.execute('INSERT OR IGNORE INTO evidence_links VALUES (?,?,?,?)', (key, source, role, self.observed_at))
        return key

    def evidence_at(self, observation_key: str, as_of: str) -> list[dict]:
        cutoff = utc(as_of)
        return [dict(r) for r in self.db.execute('''SELECT s.*,l.role,l.first_observed_at AS link_observed_at
            FROM evidence_links l JOIN sources s USING(source_key)
            JOIN observations o USING(observation_key)
            WHERE l.observation_key=? AND o.available_observed_at<=?
              AND l.first_observed_at<=? AND s.first_observed_at<=?
              AND (s.retrieved_at IS NULL OR s.retrieved_at<=?)
            ORDER BY s.source_key,l.role''', (observation_key,cutoff,cutoff,cutoff,cutoff))]

    def record_version(self, before: str, after: str, relation: str, evidence: dict):
        if self.schema_version < 2:
            raise ValueError('Version knowledge requires schema v2')
        clocks = [self.observed_at]
        for key in [before, after, *version_evidence_sources(evidence)]:
            source = self.db.execute('SELECT * FROM sources WHERE source_key=?', (key,)).fetchone()
            if source is None or source['status'] != 'verified':
                raise ValueError('Version relationship needs verified source evidence')
            clocks.extend(t for t in [source['first_observed_at'],source['retrieved_at']] if t)
        payload = canonical(evidence)
        self.db.execute('INSERT OR IGNORE INTO version_links VALUES (?,?,?,?)', (before,after,relation,payload))
        self.db.execute('INSERT OR IGNORE INTO version_link_observations VALUES (?,?,?,?,?,?,?)',
            (before,after,relation,digest(evidence),max(clocks),'import_observation',payload))

    def query(self, as_of: str, *, kind: str | None = None, entity: str | None = None,
              mode='observed') -> list[dict]:
        cutoff = utc(as_of)
        if mode not in ('observed', 'original-vintage'):
            raise ValueError('Unknown availability mode')
        clock = 'available_observed_at' if mode == 'observed' else 'certified_public_available_at'
        sql = f'SELECT * FROM observations WHERE {clock} IS NOT NULL AND {clock} <= ?'
        args = [cutoff]
        if kind:
            sql += ' AND kind=?'; args.append(kind)
        if entity:
            sql += ' AND entity_ref=?'; args.append(entity)
        sql += ' ORDER BY kind,entity_ref,natural_key,observation_key'
        return [dict(r) for r in self.db.execute(sql, args)]

    def snapshot(self) -> dict:
        tables = {}
        for table in self.tables:
            rows = [dict(r) for r in self.db.execute(f'SELECT * FROM {table}')]
            tables[table] = sorted(rows, key=canonical)
        payload = {'schema_version': self.schema_version, 'tables': tables}
        return {**payload, 'logical_sha256': digest(payload)}

    def verify(self) -> dict:
        if self.db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok' or self.db.execute('PRAGMA foreign_key_check').fetchall():
            raise ValueError('Database integrity/foreign-key check failed')
        for a in self.db.execute('SELECT * FROM artifacts'):
            raw = relative_file(self.root, a['local_path']).read_bytes()
            if len(raw) != a['bytes'] or hashlib.sha256(raw).hexdigest() != a['sha256']:
                raise ValueError('Stored evidence bytes changed')
        counts = {r['kind']: r['n'] for r in self.db.execute('SELECT kind,count(*) n FROM observations GROUP BY kind')}
        return {'schema_version': self.schema_version, 'integrity': 'ok', 'observation_counts': counts,
                'sources': self.db.execute('SELECT count(*) FROM sources').fetchone()[0],
                'artifacts': self.db.execute('SELECT count(*) FROM artifacts').fetchone()[0],
                'securities': self.db.execute('SELECT count(*) FROM securities').fetchone()[0],
                'certified_publication_observations': self.db.execute('SELECT count(*) FROM observations WHERE certified_public_available_at IS NOT NULL').fetchone()[0],
                'logical_sha256': self.snapshot()['logical_sha256']}


def rebuild(snapshot: dict, destination: Path, *, root: Path = ROOT) -> EvidenceStore:
    payload = {k: snapshot[k] for k in ['schema_version', 'tables']}
    version = snapshot['schema_version']
    tables = TABLES_V1 if version == 1 else TABLES
    if version not in (1, 2) or digest(payload) != snapshot['logical_sha256'] or set(snapshot['tables']) != set(tables):
        raise ValueError('Snapshot schema/hash mismatch')
    if destination.exists():
        raise ValueError('Rebuild requires a new destination; existing database preserved')
    store = EvidenceStore(destination, root=root, schema_version=version)
    try:
        with store.db:
            for table in tables:
                for row in snapshot['tables'][table]:
                    columns = [r[1] for r in store.db.execute(f'PRAGMA table_info({table})')]
                    if set(columns) != set(row):
                        raise ValueError('Snapshot row columns mismatch')
                    for column in ['retrieved_at', 'first_observed_at', 'available_observed_at']:
                        if row.get(column) is not None and utc(row[column]) != row[column]:
                            raise ValueError('Snapshot timestamps must be canonical aware UTC')
                    placeholders = ','.join('?' for _ in columns)
                    store.db.execute(f'INSERT OR IGNORE INTO {table} VALUES ({placeholders})', [row[c] for c in columns])
        store.verify()
        if store.snapshot()['logical_sha256'] != snapshot['logical_sha256']:
            raise ValueError('Rebuilt database differs from snapshot')
        return store
    except Exception:
        store.close()
        destination.unlink(missing_ok=True)
        raise


def version_evidence_sources(evidence: dict) -> list[str]:
    # The currently supported relationship is substantiated by a full comparison
    # and source metadata, not merely an order of filenames or retrieval times.
    keys = [evidence.get('comparison_source'), evidence.get('metadata_source')]
    if any(not isinstance(k, str) or not k for k in keys):
        raise ValueError('Comparison and metadata evidence are required for version selection')
    return keys

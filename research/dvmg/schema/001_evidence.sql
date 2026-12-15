PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS store_meta (
  key TEXT PRIMARY KEY, value TEXT NOT NULL
);
INSERT OR IGNORE INTO store_meta VALUES ('schema_version', '1');
CREATE TABLE IF NOT EXISTS artifacts (
  sha256 TEXT PRIMARY KEY CHECK(length(sha256) = 64),
  bytes INTEGER NOT NULL CHECK(bytes > 0),
  local_path TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sources (
  source_key TEXT PRIMARY KEY,
  artifact_sha256 TEXT REFERENCES artifacts(sha256),
  source_url TEXT,
  evidence_ref TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('verified', 'unavailable', 'quarantined', 'candidate')),
  retrieved_at TEXT,
  first_observed_at TEXT NOT NULL,
  metadata_json TEXT NOT NULL,
  CHECK(status != 'verified' OR artifact_sha256 IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS securities (
  security_key TEXT PRIMARY KEY,
  isin TEXT NOT NULL,
  series TEXT NOT NULL,
  instrument_kind TEXT NOT NULL CHECK(instrument_kind IN ('equity', 'debt', 'index_component')),
  UNIQUE(isin, series, instrument_kind)
);
CREATE TABLE IF NOT EXISTS observations (
  observation_key TEXT PRIMARY KEY,
  kind TEXT NOT NULL CHECK(kind IN ('financial', 'revision_fact', 'membership', 'event', 'price', 'evidence_issue')),
  entity_ref TEXT NOT NULL,
  security_key TEXT REFERENCES securities(security_key),
  natural_key TEXT NOT NULL,
  period_start TEXT,
  period_end TEXT,
  first_observed_at TEXT NOT NULL,
  available_observed_at TEXT NOT NULL CHECK(available_observed_at >= first_observed_at),
  certified_public_available_at TEXT,
  quality_json TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  -- This migration admits local observations only. Certification needs a future
  -- reviewed migration and evidence, never a vendor timestamp or importer flag.
  CHECK(certified_public_available_at IS NULL)
);
CREATE INDEX IF NOT EXISTS observations_asof ON observations(kind, available_observed_at);
CREATE TABLE IF NOT EXISTS evidence_links (
  observation_key TEXT NOT NULL REFERENCES observations(observation_key),
  source_key TEXT NOT NULL REFERENCES sources(source_key),
  role TEXT NOT NULL CHECK(role IN ('original', 'curation', 'supporting', 'quarantine')),
  first_observed_at TEXT NOT NULL,
  PRIMARY KEY(observation_key, source_key, role)
);
CREATE TRIGGER IF NOT EXISTS original_evidence_must_be_verified
BEFORE INSERT ON evidence_links
WHEN NEW.role = 'original' AND
 (SELECT status FROM sources WHERE source_key = NEW.source_key) != 'verified'
BEGIN SELECT RAISE(ABORT, 'original evidence must be verified'); END;
CREATE TABLE IF NOT EXISTS membership_members (
  observation_key TEXT NOT NULL REFERENCES observations(observation_key),
  security_key TEXT NOT NULL REFERENCES securities(security_key),
  symbol_as_returned TEXT NOT NULL,
  identity_basis TEXT NOT NULL,
  PRIMARY KEY(observation_key, security_key)
);
CREATE TABLE IF NOT EXISTS version_links (
  before_source_key TEXT NOT NULL REFERENCES sources(source_key),
  after_source_key TEXT NOT NULL REFERENCES sources(source_key),
  relation TEXT NOT NULL,
  evidence_json TEXT NOT NULL,
  PRIMARY KEY(before_source_key, after_source_key, relation),
  CHECK(before_source_key != after_source_key)
);

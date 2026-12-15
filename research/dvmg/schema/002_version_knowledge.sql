-- Version edges existed in v1 without a local knowledge clock. Keep them
-- unchanged; record the first conservative observation of each edge separately.
CREATE TABLE IF NOT EXISTS version_link_observations (
  before_source_key TEXT NOT NULL,
  after_source_key TEXT NOT NULL,
  relation TEXT NOT NULL,
  evidence_sha256 TEXT NOT NULL CHECK(length(evidence_sha256) = 64),
  first_observed_at TEXT NOT NULL,
  knowledge_basis TEXT NOT NULL CHECK(knowledge_basis IN ('migration_observation', 'import_observation')),
  evidence_json TEXT NOT NULL,
  PRIMARY KEY(before_source_key, after_source_key, relation, evidence_sha256),
  FOREIGN KEY(before_source_key, after_source_key, relation)
    REFERENCES version_links(before_source_key, after_source_key, relation)
);
UPDATE store_meta SET value='2' WHERE key='schema_version';

-- Two limited roles for the hosted database (docs/DEPLOY.md). Run once, as the
-- owner role, after the migrations, in the Neon SQL editor. There, replace
-- CHANGE_1 and CHANGE_2 with your own long passwords. Never save them in this file.

CREATE ROLE catalogue_reader WITH LOGIN PASSWORD 'CHANGE_1';
CREATE ROLE catalogue_writer WITH LOGIN PASSWORD 'CHANGE_2';

GRANT USAGE ON SCHEMA public TO catalogue_reader, catalogue_writer;

-- The public API reads these two tables and nothing else.
GRANT SELECT ON scholarship_schemes, scholarships TO catalogue_reader;

-- Imports and the page checks. No tracker tables, no deleting, no schema changes.
GRANT SELECT, INSERT, UPDATE
    ON scholarship_schemes, scholarships, catalogue_sources, source_snapshots TO catalogue_writer;
GRANT USAGE
    ON SEQUENCE scholarship_schemes_id_seq, scholarships_id_seq, catalogue_sources_id_seq, source_snapshots_id_seq
    TO catalogue_writer;

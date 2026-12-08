-- E-DLTRA research schema v1.0.0; SQLite >= 3.37.
PRAGMA foreign_keys = ON;
BEGIN IMMEDIATE;
CREATE TABLE schema_metadata (
 version TEXT PRIMARY KEY CHECK(version='1.0.0'),
 installed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
) STRICT;
INSERT INTO schema_metadata(version) VALUES ('1.0.0');
CREATE TABLE sources (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE CHECK(length(trim(name))>0),
 base_url TEXT NOT NULL, terms_reviewed_at TEXT,
 collection_allowed INTEGER NOT NULL DEFAULT 0 CHECK(collection_allowed IN (0,1)),
 CHECK(collection_allowed=0 OR terms_reviewed_at IS NOT NULL)
) STRICT;
CREATE TABLE employers (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL CHECK(length(trim(name))>0),
 city TEXT, sector TEXT
) STRICT;
CREATE TABLE occupations (
 id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, title TEXT NOT NULL
) STRICT;
CREATE TABLE job_ads (
 id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL REFERENCES sources(id),
 employer_id INTEGER REFERENCES employers(id), occupation_id INTEGER REFERENCES occupations(id),
 original_url TEXT NOT NULL UNIQUE CHECK(original_url LIKE 'https://%' OR original_url LIKE 'http://%'),
 title TEXT NOT NULL CHECK(length(trim(title))>0), city TEXT, zone TEXT,
 contract_type TEXT, education TEXT, experience_text TEXT,
 experience_min_years REAL CHECK(experience_min_years>=0),
 experience_max_years REAL CHECK(experience_max_years>=0),
 beginner_accepted INTEGER CHECK(beginner_accepted IN (0,1)),
 internship_accepted INTEGER CHECK(internship_accepted IN (0,1)),
 published_date TEXT, collected_at TEXT NOT NULL,
 description_original TEXT NOT NULL CHECK(length(trim(description_original))>0),
 content_sha256 TEXT NOT NULL CHECK(length(content_sha256)=64 AND content_sha256 NOT GLOB '*[^0-9a-f]*'),
 validation_status TEXT NOT NULL DEFAULT 'pending' CHECK(validation_status IN ('pending','validated','rejected')),
 CHECK(experience_max_years IS NULL OR experience_min_years IS NULL OR experience_max_years>=experience_min_years)
) STRICT;
CREATE INDEX job_ads_hash_idx ON job_ads(content_sha256);
CREATE INDEX job_ads_market_idx ON job_ads(city,validation_status);
CREATE TABLE skills (
 id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, label TEXT NOT NULL,
 category TEXT NOT NULL CHECK(category IN ('technical','digital','language','soft_skill','regulatory','management'))
) STRICT;
CREATE TABLE job_skills (
 id INTEGER PRIMARY KEY, job_id INTEGER NOT NULL REFERENCES job_ads(id),
 skill_id INTEGER NOT NULL REFERENCES skills(id),
 evidence_text TEXT NOT NULL CHECK(length(trim(evidence_text))>0),
 requirement_level TEXT NOT NULL DEFAULT 'unknown' CHECK(requirement_level IN ('required','preferred','unknown')),
 extraction_method TEXT NOT NULL CHECK(extraction_method IN ('manual','rule','local_llm')),
 confidence REAL CHECK(confidence BETWEEN 0 AND 1),
 validation_status TEXT NOT NULL DEFAULT 'pending' CHECK(validation_status IN ('pending','validated','rejected')),
 UNIQUE(job_id,skill_id,evidence_text)
) STRICT;
CREATE TRIGGER job_skill_evidence_insert BEFORE INSERT ON job_skills
WHEN NOT EXISTS (SELECT 1 FROM job_ads WHERE id=NEW.job_id AND instr(description_original,NEW.evidence_text)>0)
BEGIN SELECT RAISE(ABORT,'Evidence must occur in original description'); END;
CREATE TRIGGER job_skill_evidence_update BEFORE UPDATE OF job_id,evidence_text ON job_skills
WHEN NOT EXISTS (SELECT 1 FROM job_ads WHERE id=NEW.job_id AND instr(description_original,NEW.evidence_text)>0)
BEGIN SELECT RAISE(ABORT,'Evidence must occur in original description'); END;
CREATE TRIGGER job_original_immutable BEFORE UPDATE OF description_original,content_sha256 ON job_ads
WHEN OLD.description_original<>NEW.description_original OR OLD.content_sha256<>NEW.content_sha256
BEGIN SELECT RAISE(ABORT,'Original evidence is immutable'); END;
CREATE TABLE curriculum_units (
 id INTEGER PRIMARY KEY, programme_code TEXT NOT NULL, academic_year INTEGER NOT NULL CHECK(academic_year IN (1,2)),
 unit_code TEXT NOT NULL, title TEXT NOT NULL, official_source TEXT NOT NULL,
 UNIQUE(programme_code,academic_year,unit_code)
) STRICT;
CREATE TABLE curriculum_sequences (
 id INTEGER PRIMARY KEY, unit_id INTEGER NOT NULL REFERENCES curriculum_units(id),
 sequence_code TEXT NOT NULL, title TEXT NOT NULL, official_hours REAL NOT NULL CHECK(official_hours>=0),
 UNIQUE(unit_id,sequence_code)
) STRICT;
CREATE TABLE curriculum_skills (
 sequence_id INTEGER NOT NULL REFERENCES curriculum_sequences(id),
 skill_id INTEGER NOT NULL REFERENCES skills(id), evidence_text TEXT NOT NULL CHECK(length(trim(evidence_text))>0),
 validation_status TEXT NOT NULL DEFAULT 'pending' CHECK(validation_status IN ('pending','validated','rejected')),
 PRIMARY KEY(sequence_id,skill_id)
) STRICT;
CREATE TABLE missions (
 id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, title TEXT NOT NULL,
 academic_year INTEGER NOT NULL CHECK(academic_year IN (1,2)),
 proposed_hours REAL CHECK(proposed_hours>0),
 status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','approved','retired'))
) STRICT;
CREATE TABLE mission_skills (
 mission_id INTEGER NOT NULL REFERENCES missions(id), skill_id INTEGER NOT NULL REFERENCES skills(id),
 assessment_criterion TEXT NOT NULL CHECK(length(trim(assessment_criterion))>0),
 PRIMARY KEY(mission_id,skill_id)
) STRICT;
CREATE TABLE employer_feedback (
 id INTEGER PRIMARY KEY, employer_id INTEGER NOT NULL REFERENCES employers(id),
 occupation_id INTEGER REFERENCES occupations(id), skill_id INTEGER REFERENCES skills(id),
 recorded_at TEXT NOT NULL, evidence_text TEXT NOT NULL CHECK(length(trim(evidence_text))>0),
 validation_status TEXT NOT NULL DEFAULT 'pending' CHECK(validation_status IN ('pending','validated','rejected'))
) STRICT;
CREATE TABLE validation_log (
 id INTEGER PRIMARY KEY, entity_type TEXT NOT NULL CHECK(entity_type IN ('job_ads','job_skills','curriculum_skills','employer_feedback')),
 entity_key TEXT NOT NULL, decision TEXT NOT NULL CHECK(decision IN ('validated','rejected','pending')),
 reviewer_ref TEXT NOT NULL CHECK(length(trim(reviewer_ref))>0),
 reason TEXT NOT NULL CHECK(length(trim(reason))>0),
 reviewed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
) STRICT;
PRAGMA user_version = 1;
COMMIT;

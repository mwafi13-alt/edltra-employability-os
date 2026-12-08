# Research database v1.0.0

SQLite 3.37+; Python standard library only. Run from repository root:
```sh
python3 -m unittest discover -s tests -v
python3 -m pipelines.database.initialize
```
The initializer creates only the ignored local research database. Existing nonempty schemas are validated, not migrated. Tests use isolated in-memory fixtures, not market evidence.

The 14 tables cover metadata, sources, employers, occupations, job ads, skills, job-skill evidence, curriculum units and sequences, curriculum-skill mapping, missions, mission-skill mapping, employer feedback and validation logs.

Original text is immutable and evidence must be an exact substring. URL uniqueness and a hash index support deduplication. Hash calculation, source permission enforcement during ingestion, date normalization and reviewer authorization require subsequent application workflows. Validation status alone is not proof of human review. No collection or production integration is enabled.

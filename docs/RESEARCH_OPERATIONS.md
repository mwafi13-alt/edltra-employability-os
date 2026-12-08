# Research operations CLI

Run from repository root: python3 -m pipelines.collection.research_center --help

Commands: dashboard, sources, register NAME URL, approve ID REVIEWER REASON, import-json FILE, review ID DECISION REVIEWER REASON, export FILENAME.csv.

JSON input is an array of objects with source_id, url, title, description and optional city. Each row commits separately; inspect per-row results. Keep input in ignored local directories. No real sources are preapproved. Review terms before approval. Source approval reviewer/reason is returned but not persisted by this version: retain the approval record separately. Reviewer identity is operator-asserted, not authenticated. Export includes validated metadata only, not original descriptions. Exact duplicates only; fuzzy matching, CSV input, browser UI and ANAPEC integration remain future work. No network access or automatic collection.

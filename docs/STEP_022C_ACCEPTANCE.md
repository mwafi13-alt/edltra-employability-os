# STEP 022C — controlled local readiness candidate

Run from a disposable checkout: python3 -m unittest discover -s tests -v.
Run python3 -m pipelines.extraction.rule_benchmark.
For CLI acceptance use only a disposable checkout with private data/database, config/private and backups directories. Initialize, status, report, audit, backup, restore-check; verify denied import and repeated init. No real data.

Operational audit is a separate optional v2 extension. Triggers prevent ordinary update/delete, not privileged SQL or schema changes. Existing 022B databases are not automatically migrated. Reviewer references are attestations, not authenticated identities. Source permissions require actual documented authorization, scope, dates and privacy review; the registry is not evidence of permission. CLI remains closed for real imports. Local backup is not offsite disaster recovery. No production activation or migration authorized. Tests pending execution on dscenter. Previous research references in STEP 020 were not independently verified in that development session; do not treat them as reviewed evidence.

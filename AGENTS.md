# E-DLTRA Agent Instructions

## Mission

The primary objective is graduate employability,
not software deployment for its own sake.

## Mandatory Rules

1. Never invent job advertisements or market statistics.
2. Never fabricate employer feedback.
3. Preserve evidence and source provenance.
4. Require human validation of extracted competencies.
5. Never modify production systems without approval.
6. Never access production databases without approval.
7. Never upload restricted data to GitHub.
8. Never expose credentials or private keys.
9. Never enable automatic collection without approval.
10. Never call external LLM APIs without approval.
11. Never claim tests passed unless they were executed.
12. Never install dependencies without approval.
13. Never overwrite existing files without review.
14. Never use force push without explicit approval.
15. Never treat proposed architecture as implemented.

## Development Workflow

DESIGN
DEVELOP
REVIEW
TEST
VALIDATE
COMMIT
PUSH
DOCUMENT

Each step must have a clear acceptance criterion.

Stop on failed validation.
Inspect the actual state before attempting recovery.

## Technical Standards

- Prefer Python standard library initially.
- Use explicit error handling.
- Use parameterized SQL queries.
- Enable SQLite foreign keys on every connection.
- Preserve original data separately from derived data.
- Use deterministic transformations where possible.
- Keep operational data outside version control.
- Review the exact staged files before committing.

## Educational Standards

- Preserve the official curriculum.
- Do not silently modify official teaching hours.
- Distinguish official requirements from proposals.
- Validate competency requirements with employers.
- Prefer practical professional missions.
- Assess demonstrated competence using evidence.
- Do not promise employment guarantees.

## Human Approval Required

Production changes, external integrations,
new dependencies, data publication, automated collection
and processing of student personal data.

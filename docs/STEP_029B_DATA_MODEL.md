# Integration data model — proposed contract

029A inventory accepted: baseline a6efd69c3a85455dd86ef413104bb9254a642f18; dscenter 8 CPUs, 30 GiB RAM, 23 GiB available, 252G free, Python 3.14.4, SQLite 3.46.1. Local detached checkout 90b3853. Existing database 122880 bytes mode 600. No production writes. Inventory is not a security audit.

## Authority and identity
ERPNext owns student and enrollment records; ILIAS owns learning activity; Nextcloud owns document content. These are proposed authorities pending interface verification. Employability owns competency evidence, employer feedback, opportunities, outcomes and learning decisions. Use internal immutable IDs and unique (source instance, entity type, external ID) mappings; never match people by name alone. Programme and cohort scope mandatory. No personal data copied until approved.

## Migration mapping
- Existing employers/company: reconcile explicitly, retain original IDs in mapping; never silently merge.
- Company review and HR review: distinct namespaces company_review and hr_review.
- Market sources, permissions and provenance: preserve permission scope, expiration and revocation.
- Curriculum units/sequences/skills: preserve source/version and mapping decisions.
- CBE rubrics/attempts/reviews and mission deliveries: preserve versions, artifact links and reviewer separation.
- Internship/offer/reservation: reference canonical enrollment and company; enforce capacity transactionally.
- Graduate snapshots: canonical cohort membership and dated observations, unknown distinct from unemployment.
- Advisory and learning events: retain historical evidence and decision links; no destructive history rewrite.

## Persistence decision
Keep accepted SQLite baseline intact. Evaluate isolated PostgreSQL for operational service, not existing application databases. No database engine migration authorized. First build migration rehearsal on synthetic copies, reconcile counts and foreign keys, test recovery. Do not relax demo guards. Authentication, permissions, retention, external interfaces and real data authorization remain mandatory gates.

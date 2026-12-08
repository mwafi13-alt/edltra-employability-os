# Security Policy

## Environment

Development only.

## Access Control

- Private GitHub repository.
- Dedicated project SSH deploy key.
- Strict SSH host key verification.
- Project-local Git configuration.
- No automatic production deployment.

## Restricted Data

Never commit:

- Credentials and private keys.
- Student personal information.
- Original job advertisements.
- Operational databases.
- Employer interview records.
- Backups and logs.
- Unapproved curriculum source documents.

## Commit Policy

Use explicit file allowlists.

Review staged filenames and contents.

Gitignore is not a complete security control.

## Incident Handling

Stop affected operations.
Preserve relevant evidence.
Revoke compromised credentials.
Assess exposure before resuming development.

Report security incidents privately to project ownership.

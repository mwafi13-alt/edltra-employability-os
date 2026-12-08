# Technical Architecture

## Current Implementation

Isolated local project directory.
Validated JSON project configuration.
Private GitHub repository.
Local Git configuration.

## Initial Design

Python standard library.
SQLite research database.
JSON source records.
CSV validation and export.

## Data Flow

Source Registry
    -> Job Collection
    -> Data Quality
    -> Deduplication
    -> Competency Extraction
    -> Human Validation
    -> Market Analysis
    -> Curriculum Mapping
    -> Professional Missions

## Isolation

No production database access.
No shared operational database.
No additional Docker containers initially.

## Future Integrations

ILIAS, ERPNext, Nextcloud, Ollama, Dify,
Mahara and Metabase.

These are candidates, not implemented integrations.

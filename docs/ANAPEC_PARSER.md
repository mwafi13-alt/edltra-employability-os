# ANAPEC offline discovery parser

Based on operator-reported search-page audit: 15 distinct detail-link IDs, pagination links, GET search fields motclee, appcle and region. Region labels and detail-page content are not verified.

The parser accepts HTML text supplied by the caller. It extracts only observed same-host HTTPS detail and pagination link patterns, deduplicates IDs, and marks empty results unverified. No HTTP client, database writes, source approval, or automatic collection. Tests use fictional HTML fixtures, not research records.

Table field extraction and detail parsing require inspected samples. Source permission remains unresolved: robots.txt returned a redirect to https://anapec.ma/ and the discovered employer charter does not establish third-party collection permission. Do not enable collection until reviewed and explicitly authorized. No schema migration in this module.

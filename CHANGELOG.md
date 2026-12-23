# Changelog

## Unreleased

- Bound CSV ingestion to 25 MiB and 100,000 data rows, and cap historical output at 100,000 weekly results.
- Optimize latest-only analysis to calculate one result per series without iterating over intervening calendar weeks.
- Handle calendar boundary dates safely and reject dates that cannot be normalized to a Monday-start week.

## 1.0.0 - 2026-12-23

- Added a local-first aggregate disease surveillance engine with rolling weekly baselines.
- Added strict CSV validation, optional population rates, configurable screening thresholds, and CSV/JSON reports.
- Added a command-line interface, synthetic example data, automated tests, and GitHub Actions CI.
- Documented architecture, input schema, security boundary, setup, and operational limitations.

# DAWN implementation plan

## Project scope

DAWN is a local-first, aggregate disease-pattern surveillance and early-warning tool. It accepts daily or weekly aggregate CSV observations and highlights unusual increases by region and disease. It is a screening and decision-support aid, not a diagnostic system, outbreak declaration authority, or substitute for public-health review.

## Definition of done

- [x] A documented CSV contract validates dates, dimensions, counts, and optional population values.
- [x] A deterministic weekly aggregation engine calculates rolling historical baselines.
- [x] Alerts are generated only when minimum count, rate-ratio, and deviation thresholds are all met.
- [x] Missing weeks inside a series are treated as zero reports; missing history before the first observation is not fabricated.
- [x] Reports are written as CSV and JSON with clear statuses and configuration metadata.
- [x] The command-line interface validates input and configuration and returns useful exit codes.
- [x] Unit and CLI integration tests cover normal, invalid, sparse, and alerting data.
- [x] A synthetic example dataset is clearly identified as synthetic.
- [x] Installation, operation, configuration, architecture, deployment posture, limitations, and troubleshooting are documented.
- [x] CI is configured for Ruff lint checks, tests, packaging, CLI smoke checks, and sample execution across Python 3.11–3.15.
- [x] No credentials, patient identifiers, or individual-level health records are added.
- [x] CSV ingestion and historical output have explicit resource limits; latest-only analysis avoids walking unused calendar history.
- [ ] Latest GitHub Actions matrix completes successfully across Python 3.11–3.15.
- [ ] A signed or annotated Git release tag is created when a tag-capable repository interface is available.

## Prioritized milestones

1. **P0 - Preserve and inspect:** record the original revision, inspect repository contents/history, and establish baseline behavior. Complete; the original commit is preserved on the `backup-before-agent` branch.
2. **P1 - Core engine:** implement strict CSV validation, weekly aggregation, rolling baselines, and explainable alert statuses. Complete.
3. **P2 - Runtime interface:** implement CLI, configuration via flags/environment variables, and CSV/JSON report generation. Complete.
4. **P3 - Quality:** add unit and end-to-end CLI tests; run compile, package-install, sample, and test checks. Complete locally on Python 3.13; latest remote matrix is being verified.
5. **P4 - Delivery:** add CI, synthetic data, security guidance, architecture/data dictionary, README, changelog, environment example, and ignore rules. Complete.
6. **P5 - Verification and release:** GitHub Actions must pass on the current main head. The runtime could not resolve github.com for a separate manual clone; Actions does perform a fresh checkout. Release tagging remains pending because the available GitHub connector exposes no tag-creation operation.

## Design decisions

- Python 3.11+ and the standard library are the only runtime requirements. CSV, dates, validation, aggregation, and report generation do not require a network service or database.
- The initial C++ hello-world and CMake scaffold were removed because they did not implement the project workflow and would imply an unsupported second runtime. Python is the single supported application runtime.
- Inputs are aggregate counts only. The tool does not accept patient identifiers or clinical notes and rejects unknown CSV columns.
- CSV ingestion is capped at 25 MiB and 100,000 data rows; historical output is capped at 100,000 weekly results per run.
- Latest-only analysis evaluates one week per series directly, avoiding iteration through a long unused calendar span.
- Baselines use the previous N calendar weeks for each region/disease series. Missing weeks inside the observed period count as zero; weeks before a series begins are not inferred.
- A signal requires all configured thresholds to be met. Scores are screening indicators, not calibrated probabilities.
- Population is optional and is used only to calculate a descriptive weekly incidence per 100,000.
- The default report evaluates the latest available week for each region/disease series. Historical evaluation is available explicitly.
- No cloud deployment is configured because no hosting requirement or credentials are present, and public-health data should not be sent to a third-party service by default.
- The repository has no license file or existing license metadata; licensing remains unchanged.

# DAWN implementation plan

## Project scope

DAWN is a local-first, aggregate disease-pattern surveillance and early-warning tool. It accepts weekly or daily aggregate CSV observations and highlights unusual increases by region and disease. It is a decision-support signal generator, not a diagnostic system, not an outbreak declaration authority, and not a substitute for public-health review.

## Definition of done

- [ ] A documented CSV contract validates dates, dimensions, counts, and optional population values.
- [ ] A deterministic weekly aggregation engine calculates rolling historical baselines.
- [ ] Alerts are generated only when minimum count, rate-ratio, and deviation thresholds are all met.
- [ ] Missing weeks inside a series are treated as zero reports; missing history before the first observation is not fabricated.
- [ ] Reports are written as CSV and JSON with clear statuses and configuration metadata.
- [ ] The command-line interface validates input and configuration and returns useful exit codes.
- [ ] Unit and CLI integration tests cover normal, invalid, sparse, and alerting data.
- [ ] A synthetic example dataset is clearly identified as synthetic.
- [ ] Installation, operation, configuration, architecture, limitations, and troubleshooting are documented.
- [ ] CI runs tests and packaging checks on supported Python versions.
- [ ] No credentials, patient identifiers, or individual-level health records are added.
- [ ] A fresh-checkout verification and release tag are completed when the available execution and repository interfaces permit them.

## Prioritized milestones

1. **P0 - Preserve and inspect:** record the original revision, inspect repository contents/history, and establish baseline behavior.
2. **P1 - Core engine:** implement strict CSV validation, weekly aggregation, rolling baselines, and explainable alert statuses.
3. **P2 - Runtime interface:** implement CLI, configuration via flags/environment variables, and CSV/JSON report generation.
4. **P3 - Quality:** add unit and end-to-end CLI tests; run compile and test checks.
5. **P4 - Delivery:** add CI, synthetic data, security guidance, architecture/data dictionary, README, changelog, environment example, and ignore rules.
6. **P5 - Verification:** verify the committed tree and CI status; perform clean-checkout validation and tag a release where tooling permits.

## Design decisions

- Python 3.10+ and the standard library are the only runtime requirements. CSV, dates, validation, aggregation, and report generation do not require a network service or database.
- Inputs are aggregated counts only. The tool does not accept patient identifiers or clinical notes.
- Baselines use the previous N calendar weeks for each region/disease series. Missing weeks inside the observed period count as zero; weeks before a series begins are not inferred.
- A signal requires all configured thresholds to be met. Scores are screening indicators, not calibrated probabilities.
- Population is optional and is used only to calculate a descriptive weekly incidence per 100,000.
- The default report evaluates the latest available week for each region/disease series. Historical evaluation is available explicitly.
- No cloud deployment is configured because no hosting requirement or credentials are present, and public-health data should not be sent to a third-party service by default.

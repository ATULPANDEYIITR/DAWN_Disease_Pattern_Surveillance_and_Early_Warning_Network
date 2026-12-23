# DAWN: Disease Pattern Surveillance and Early Warning Network

DAWN is a local-first command-line tool for screening aggregate disease counts for unusual weekly increases across regions. It validates a CSV file, groups observations into calendar weeks, compares each region/disease series with its preceding weeks, and writes CSV and JSON reports.

DAWN is an early-warning aid. It does not diagnose individuals, confirm outbreaks, estimate clinical risk, or replace review by qualified public-health personnel.

## Features

- Strict CSV validation for aggregate dates, regions, diseases, case counts, and optional population.
- Weekly aggregation of daily or weekly input rows.
- Rolling baseline using the previous configurable number of calendar weeks.
- Missing weeks within an observed series are treated as zero reports.
- ALERT, CLEAR, and INSUFFICIENT_BASELINE statuses with HIGH or MODERATE alert severity.
- Optional descriptive cases per 100,000 population.
- CSV and JSON reports, written atomically.
- Configuration through command-line options or environment variables.
- Input guardrails: 25 MiB maximum CSV size and 100,000 data rows.
- Historical output guardrail: at most 100,000 weekly results per run.
- Latest-week analysis evaluates only the latest week per series, even when the input spans many years.
- No database, network service, or runtime third-party dependency.

## Requirements

- Python 3.11 or newer.
- Windows, macOS, or Linux.

## Installation

From the repository root:

    python -m venv .venv

Activate the environment:

    # Windows PowerShell
    .venv\Scripts\Activate.ps1

    # macOS / Linux
    source .venv/bin/activate

Install DAWN:

    python -m pip install --upgrade pip
    python -m pip install .

The project uses the Python standard library at runtime. Installation uses the standard Python package build tooling.

## Quick start

Run the synthetic example:

    dawn example-data/sample_observations.csv --output-dir reports

The equivalent source-checkout command is:

    python main.py example-data/sample_observations.csv --output-dir reports

Or run the installed module:

    python -m dawn example-data/sample_observations.csv --output-dir reports

The example data is synthetic and exists only to demonstrate the workflow. The command prints the number of input rows, results, alerts, and report paths.

## Input format

DAWN accepts a UTF-8 CSV with these columns:

| Column | Required | Description |
|---|---|---|
| date | Yes | Observation date in YYYY-MM-DD format |
| region | Yes | Region or reporting area |
| disease | Yes | Disease or syndrome category |
| cases | Yes | Non-negative aggregate count |
| population | No | Positive region population for descriptive incidence rates |

Column names are case-insensitive. Additional columns are rejected. Rows with the same region, disease, and calendar week are added together. Population values must be consistent for all records in the same region/week.

**Do not provide patient-level data.** Names, contact details, patient or medical-record identifiers, clinical notes, and any other personal health information are outside the input contract. CSV files are limited to 25 MiB and 100,000 data rows per run. See docs/DATA_DICTIONARY.md for validation limits and output fields.

## Usage

    dawn INPUT [--output-dir DIR] [--baseline-weeks N]
         [--minimum-cases N] [--minimum-rate-ratio R]
         [--minimum-z-score Z] [--all-weeks]

Example with a longer baseline and stricter alert thresholds:

    dawn observations.csv --baseline-weeks 8 --minimum-cases 10
      --minimum-rate-ratio 2.5 --minimum-z-score 2.5 --output-dir reports

By default, DAWN evaluates only the latest available week for each region/disease series, without walking the full calendar span. Use --all-weeks to produce results for every calendar week in each observed series, including INSUFFICIENT_BASELINE rows for early weeks without enough history. Historical mode is capped at 100,000 output rows per run; narrow the date range if the limit is reached.

## Configuration

Command-line options override environment variables. Defaults are shown below.

| Environment variable | CLI option | Default |
|---|---|---:|
| DAWN_OUTPUT_DIR | --output-dir | reports |
| DAWN_BASELINE_WEEKS | --baseline-weeks | 4 |
| DAWN_MINIMUM_CASES | --minimum-cases | 5 |
| DAWN_MINIMUM_RATE_RATIO | --minimum-rate-ratio | 2.0 |
| DAWN_MINIMUM_Z_SCORE | --minimum-z-score | 2.0 |

.env.example documents the available variables. DAWN does not load .env files automatically; configure variables in the shell or process manager. In PowerShell:

    $env:DAWN_BASELINE_WEEKS = "6"
    $env:DAWN_MINIMUM_CASES = "8"
    dawn .\observations.csv --output-dir .\reports

In macOS/Linux shells:

    export DAWN_BASELINE_WEEKS=6
    export DAWN_MINIMUM_CASES=8
    dawn observations.csv --output-dir reports

## Detection method

For every region/disease pair, DAWN groups the reported counts into Monday-start calendar weeks. The baseline for a week is the immediately preceding N calendar weeks. Missing weeks after the first observation are counted as zero. DAWN does not assume that weeks before the first observation had zero cases.

An alert is raised only when all of the following conditions are true:

1. The observed weekly count is at least minimum_cases.
2. The observed count divided by max(baseline_mean, 0.5) is at least minimum_rate_ratio.
3. The standardized deviation is at least minimum_z_score.

The standardized deviation uses the larger of the baseline standard deviation, sqrt(baseline_mean + 1), and 1 as its denominator. This floor reduces unstable scores when counts are small. An alert is HIGH when both the rate ratio and standardized deviation are at least 3; otherwise it is MODERATE.

These thresholds are transparent heuristics, not calibrated probabilities or validated outbreak definitions. They should be reviewed and calibrated for the disease, reporting system, population, and local epidemiological context before operational use. Reporting delays, seasonality, changes in case definitions, testing volume, and data quality can affect the results.

## Reports

The output directory contains:

- signals.csv: result rows with observed counts, baseline statistics, rate ratio, standardized deviation, incidence (when population is provided), status, severity, and reason.
- report.json: generation time, configuration, result counts, and alert records.

Each output file is replaced atomically. The default report directory is reports/, which is excluded from version control.

## Architecture

See docs/ARCHITECTURE.md. DAWN is a single-process local CLI:

1. Validate aggregate CSV input.
2. Aggregate by region, disease, and calendar week.
3. Calculate rolling baseline statistics.
4. Evaluate the configured thresholds.
5. Write CSV and JSON output.

There is no hosted endpoint or automatic upload. No deployment credentials or hosting infrastructure are required. For environments handling sensitive surveillance data, keep inputs and reports on approved storage and apply local access controls.

## Testing

Run the standard-library test suite:

    python -m unittest discover -s tests -v

Compile-check the source and tests:

    python -m compileall -q src tests main.py

GitHub Actions runs the same checks across Python 3.11 through 3.15 and executes the synthetic example.

## Troubleshooting

- **input file does not exist**: verify the path and current working directory.
- **missing required column(s)**: include date, region, disease, and cases in the header.
- **unsupported column(s)**: remove columns outside the aggregate input contract; do not include patient identifiers or free-text data.
- **invalid date**: use YYYY-MM-DD values such as 2026-02-02.
- **conflicting population values**: use one consistent population value for each region/calendar week.
- **INSUFFICIENT_BASELINE**: supply at least the configured number of prior calendar weeks for the series.
- **No alerts**: verify that the CSV contains the intended region/disease categories, date span, and thresholds. A CLEAR result means the configured screening conditions were not all met; this does not establish that disease activity is normal.
- **dawn is not recognized**: activate the virtual environment or use python -m dawn / python main.py from the repository root.

## Safety and responsible use

DAWN is not a medical device, clinical decision system, diagnostic tool, or official outbreak declaration system. Signals require independent data-quality checks and public-health interpretation. Do not use the output as the sole basis for individual treatment, resource denial, public communication, or emergency action. See SECURITY.md for the supported data boundary.

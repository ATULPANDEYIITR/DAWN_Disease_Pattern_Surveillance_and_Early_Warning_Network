# Input and output data dictionary

## Input CSV

The input is UTF-8 CSV with one header row. Column names are case-insensitive and surrounding whitespace is ignored.

| Column | Required | Type | Rules |
|---|---|---|---|
| `date` | Yes | ISO date | `YYYY-MM-DD`; observation date, converted to its Monday-start calendar week |
| `region` | Yes | Text | Non-empty, at most 120 characters |
| `disease` | Yes | Text | Non-empty, at most 120 characters |
| `cases` | Yes | Integer | Aggregate count from 0 through 2,147,483,647 |
| `population` | No | Integer | Positive population up to 1,000,000,000,000; must be consistent within a region/week |

Rows for the same region, disease, and calendar week are added together. Unknown columns are rejected. A file is limited to 25 MiB and 100,000 data rows. Historical mode is limited to 100,000 output weeks across all series; latest-only mode emits one row per series. Do not include names, addresses, medical record numbers, patient IDs, free-text notes, or individual-level records.

## Status values

- `ALERT`: all configured screening thresholds were met.
- `CLEAR`: enough baseline history exists, but at least one alert threshold was not met.
- `INSUFFICIENT_BASELINE`: the series does not yet have the required number of prior calendar weeks.

Severity is `HIGH`, `MODERATE`, or `NONE`. A status is not a clinical conclusion or an official outbreak classification.

## Output files

- `signals.csv`: one result row per region/disease series by default, or per eligible week with `--all-weeks`.
- `report.json`: configuration, generation timestamp, record and status counts, and the alert records.

Scores are rounded to four decimal places in exports. A missing population produces an empty incidence value.

# Architecture

DAWN is a local command-line application with no network listener, database, or external runtime service.

```text
Aggregate CSV
    |
    v
Input validation (strict allow-list schema)
    |
    v
Weekly aggregation by region and disease
    |
    v
Rolling historical baseline (prior calendar weeks)
    |
    v
Threshold evaluation (count + rate ratio + deviation)
    |
    v
CSV report + JSON summary
```

## Components

- `dawn.io`: reads CSV input, rejects unsupported columns and invalid values, and writes reports atomically.
- `dawn.models`: immutable observations, validated configuration, and output signal records.
- `dawn.engine`: calendar-week aggregation, missing-week handling, baseline statistics, and explainable statuses.
- `dawn.cli`: command-line argument and environment configuration.

## Detection method

For each region/disease series, DAWN evaluates the latest reported week by default. Its baseline is the immediately preceding N calendar weeks. Unreported weeks between the first and latest observed weeks contribute zero counts. DAWN does not manufacture history before the first observation.

A screening alert requires all three conditions:

1. Observed weekly cases meet `minimum_cases`.
2. Observed cases divided by `max(baseline_mean, 0.5)` meet `minimum_rate_ratio`.
3. The standardized deviation meets `minimum_z_score`. The denominator is the maximum of baseline standard deviation, `sqrt(baseline_mean + 1)`, and 1 to avoid unstable low-count scores.

`HIGH` severity is assigned when an alert also meets a rate ratio of at least 3 and a standardized deviation of at least 3. Other alerts are `MODERATE`. These are configurable screening heuristics, not probabilities or validated epidemiological thresholds.

When a population is supplied consistently for a region/week, the report includes descriptive cases per 100,000 population. It does not age-standardize, adjust for reporting delays, model seasonality, or infer transmission.

## Trust boundaries

The application processes aggregate counts and optional region population only. It rejects any CSV column outside the documented allow-list. Keep source data in an access-controlled location and share reports according to local public-health data rules. No input data is uploaded by DAWN.

"""Weekly aggregation and explainable early-warning screening."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from math import sqrt
from collections.abc import Iterable

from .models import Observation, SurveillanceConfig, SurveillanceSignal


def analyze(
    observations: Iterable[Observation],
    config: SurveillanceConfig | None = None,
    *,
    latest_only: bool = True,
) -> list[SurveillanceSignal]:
    """Calculate rolling-baseline signals for each region/disease series.

    Each week's baseline consists of the preceding ``baseline_weeks`` calendar
    weeks. Missing weeks within an observed series count as zero reports. Weeks
    before that series' first observation are not assumed to be zero.
    """
    selected_config = config or SurveillanceConfig()
    input_rows = list(observations)
    if not input_rows:
        raise ValueError("at least one observation is required")

    series: dict[tuple[str, str], dict[date, int]] = defaultdict(dict)
    population_by_region_week: dict[tuple[str, date], int] = {}

    for row in input_rows:
        if not isinstance(row, Observation):
            raise TypeError("observations must contain Observation instances")
        week_start = row.observed_on - timedelta(days=row.observed_on.weekday())
        region_week = (row.region, week_start)
        if row.population is not None:
            existing_population = population_by_region_week.get(region_week)
            if existing_population is not None and existing_population != row.population:
                raise ValueError(
                    f"conflicting population values for region {row.region!r} "
                    f"in week {week_start.isoformat()}"
                )
            population_by_region_week[region_week] = row.population

        key = (row.region, row.disease)
        series[key][week_start] = series[key].get(week_start, 0) + row.cases

    signals: list[SurveillanceSignal] = []
    for (region, disease), observed_weeks in sorted(series.items()):
        first_week = min(observed_weeks)
        latest_week = max(observed_weeks)
        current_week = first_week

        while current_week <= latest_week:
            observed = observed_weeks.get(current_week, 0)
            if not latest_only or current_week == latest_week:
                elapsed_weeks = (current_week - first_week).days // 7
                population = population_by_region_week.get((region, current_week))
                incidence = (observed / population) * 100_000 if population else None

                if elapsed_weeks < selected_config.baseline_weeks:
                    signals.append(
                        SurveillanceSignal(
                            region=region,
                            disease=disease,
                            week_start=current_week,
                            observed_cases=observed,
                            population=population,
                            baseline_weeks_used=elapsed_weeks,
                            baseline_mean=None,
                            baseline_stddev=None,
                            rate_ratio=None,
                            z_score=None,
                            incidence_per_100k=incidence,
                            status="INSUFFICIENT_BASELINE",
                            severity="NONE",
                            reason=(
                                f"requires {selected_config.baseline_weeks} complete prior "
                                f"calendar weeks; only {elapsed_weeks} available"
                            ),
                        )
                    )
                else:
                    baseline = [
                        observed_weeks.get(current_week - timedelta(weeks=offset), 0)
                        for offset in range(selected_config.baseline_weeks, 0, -1)
                    ]
                    mean = sum(baseline) / len(baseline)
                    variance = sum((value - mean) ** 2 for value in baseline) / len(baseline)
                    standard_deviation = sqrt(variance)
                    rate_ratio = observed / max(mean, 0.5)
                    # The Poisson floor avoids unstable z-scores for low counts.
                    denominator = max(standard_deviation, sqrt(mean + 1.0), 1.0)
                    z_score = (observed - mean) / denominator
                    is_alert = (
                        observed >= selected_config.minimum_cases
                        and rate_ratio >= selected_config.minimum_rate_ratio
                        and z_score >= selected_config.minimum_z_score
                    )
                    severity = (
                        "HIGH" if is_alert and rate_ratio >= 3.0 and z_score >= 3.0
                        else "MODERATE" if is_alert else "NONE"
                    )
                    signals.append(
                        SurveillanceSignal(
                            region=region,
                            disease=disease,
                            week_start=current_week,
                            observed_cases=observed,
                            population=population,
                            baseline_weeks_used=len(baseline),
                            baseline_mean=mean,
                            baseline_stddev=standard_deviation,
                            rate_ratio=rate_ratio,
                            z_score=z_score,
                            incidence_per_100k=incidence,
                            status="ALERT" if is_alert else "CLEAR",
                            severity=severity,
                            reason=(
                                "all screening thresholds met"
                                if is_alert else "one or more screening thresholds not met"
                            ),
                        )
                    )
            current_week += timedelta(weeks=1)

    return sorted(signals, key=lambda item: (item.week_start, item.region, item.disease))

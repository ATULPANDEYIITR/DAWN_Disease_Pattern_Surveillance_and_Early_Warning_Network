"""Core data models for DAWN."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from math import isfinite


@dataclass(frozen=True, slots=True)
class Observation:
    """One aggregate disease-count observation for a date and region."""

    observed_on: date
    region: str
    disease: str
    cases: int
    population: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.observed_on, date) or isinstance(self.observed_on, datetime):
            raise ValueError("observed_on must be a datetime.date, not a datetime")
        if not isinstance(self.region, str) or not self.region.strip():
            raise ValueError("region must be a non-blank string")
        if not isinstance(self.disease, str) or not self.disease.strip():
            raise ValueError("disease must be a non-blank string")
        region = self.region.strip()
        disease = self.disease.strip()
        for field, value in (("region", region), ("disease", disease)):
            if len(value) > 120 or any(ord(char) < 32 or ord(char) == 127 for char in value):
                raise ValueError(f"{field} must be at most 120 characters without control characters")
        object.__setattr__(self, "region", region)
        object.__setattr__(self, "disease", disease)
        if (
            isinstance(self.cases, bool)
            or not isinstance(self.cases, int)
            or not 0 <= self.cases <= 2_147_483_647
        ):
            raise ValueError("cases must be an integer from 0 through 2,147,483,647")
        if self.population is not None and (
            isinstance(self.population, bool)
            or not isinstance(self.population, int)
            or not 0 < self.population <= 1_000_000_000_000
        ):
            raise ValueError("population must be an integer from 1 through 1,000,000,000,000")


@dataclass(frozen=True, slots=True)
class SurveillanceConfig:
    """Thresholds used to calculate a screening signal."""

    baseline_weeks: int = 4
    minimum_cases: int = 5
    minimum_rate_ratio: float = 2.0
    minimum_z_score: float = 2.0

    def __post_init__(self) -> None:
        if (
            isinstance(self.baseline_weeks, bool)
            or not isinstance(self.baseline_weeks, int)
            or self.baseline_weeks < 2
        ):
            raise ValueError("baseline_weeks must be an integer of at least 2")
        if (
            isinstance(self.minimum_cases, bool)
            or not isinstance(self.minimum_cases, int)
            or self.minimum_cases < 1
        ):
            raise ValueError("minimum_cases must be an integer of at least 1")
        if (
            isinstance(self.minimum_rate_ratio, bool)
            or not isinstance(self.minimum_rate_ratio, (int, float))
            or not isfinite(self.minimum_rate_ratio)
            or self.minimum_rate_ratio < 1.0
        ):
            raise ValueError("minimum_rate_ratio must be a finite number of at least 1.0")
        if (
            isinstance(self.minimum_z_score, bool)
            or not isinstance(self.minimum_z_score, (int, float))
            or not isfinite(self.minimum_z_score)
            or self.minimum_z_score < 0.0
        ):
            raise ValueError("minimum_z_score must be a finite non-negative number")


@dataclass(frozen=True, slots=True)
class SurveillanceSignal:
    """A weekly observation with its historical baseline and screening status."""

    region: str
    disease: str
    week_start: date
    observed_cases: int
    population: int | None
    baseline_weeks_used: int
    baseline_mean: float | None
    baseline_stddev: float | None
    rate_ratio: float | None
    z_score: float | None
    incidence_per_100k: float | None
    status: str
    severity: str
    reason: str

    def to_dict(self) -> dict[str, str | int | float | None]:
        """Return a JSON/CSV-friendly representation."""
        return {
            "region": self.region,
            "disease": self.disease,
            "week_start": self.week_start.isoformat(),
            "observed_cases": self.observed_cases,
            "population": self.population,
            "baseline_weeks_used": self.baseline_weeks_used,
            "baseline_mean": _rounded(self.baseline_mean),
            "baseline_stddev": _rounded(self.baseline_stddev),
            "rate_ratio": _rounded(self.rate_ratio),
            "z_score": _rounded(self.z_score),
            "incidence_per_100k": _rounded(self.incidence_per_100k),
            "status": self.status,
            "severity": self.severity,
            "reason": self.reason,
        }


def _rounded(value: float | None) -> float | None:
    return round(value, 4) if value is not None else None
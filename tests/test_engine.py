from datetime import date, timedelta
import unittest

from dawn.engine import analyze
from dawn.models import Observation, SurveillanceConfig


class SurveillanceEngineTests(unittest.TestCase):
    def observations(self, counts, *, region="North", disease="Respiratory"):
        first_week = date(2026, 1, 5)
        return [
            Observation(first_week + timedelta(weeks=index), region, disease, count, 100_000)
            for index, count in enumerate(counts)
        ]

    def test_detects_large_increase_after_full_baseline(self):
        results = analyze(self.observations([2, 2, 3, 2, 14]))
        self.assertEqual(len(results), 1)
        signal = results[0]
        self.assertEqual(signal.status, "ALERT")
        self.assertEqual(signal.severity, "HIGH")
        self.assertEqual(signal.baseline_weeks_used, 4)
        self.assertGreaterEqual(signal.rate_ratio, 2.0)
        self.assertGreaterEqual(signal.z_score, 2.0)
        self.assertAlmostEqual(signal.incidence_per_100k, 14.0)

    def test_stable_series_is_clear(self):
        signal = analyze(self.observations([4, 4, 4, 4, 4]))[0]
        self.assertEqual(signal.status, "CLEAR")
        self.assertEqual(signal.severity, "NONE")
        self.assertEqual(signal.baseline_mean, 4.0)

    def test_every_threshold_is_required_for_an_alert(self):
        observations = self.observations([2, 2, 2, 2, 14])
        strict_count = analyze(
            observations, SurveillanceConfig(minimum_cases=15)
        )[0]
        strict_ratio = analyze(
            observations, SurveillanceConfig(minimum_rate_ratio=8.0)
        )[0]
        strict_deviation = analyze(
            observations, SurveillanceConfig(minimum_z_score=7.0)
        )[0]
        self.assertEqual(strict_count.status, "CLEAR")
        self.assertEqual(strict_ratio.status, "CLEAR")
        self.assertEqual(strict_deviation.status, "CLEAR")

    def test_rows_in_the_same_week_are_added(self):
        first_day = date(2026, 1, 5)
        observations = self.observations([1, 1, 1, 1, 1])
        observations.append(
            Observation(first_day + timedelta(weeks=4, days=2), "North", "Respiratory", 6)
        )
        signal = analyze(observations)[0]
        self.assertEqual(signal.observed_cases, 7)

    def test_missing_calendar_week_is_counted_as_zero(self):
        first = date(2026, 1, 5)
        observations = [
            Observation(first + timedelta(weeks=index), "North", "Respiratory", 1)
            for index in range(4)
        ]
        observations.append(Observation(first + timedelta(weeks=5), "North", "Respiratory", 10))
        signal = analyze(observations)[0]
        self.assertEqual(signal.week_start, first + timedelta(weeks=5))
        self.assertAlmostEqual(signal.baseline_mean, 0.75)
        self.assertEqual(signal.status, "ALERT")

    def test_does_not_invent_history_before_first_observation(self):
        signal = analyze(self.observations([3, 10]))[0]
        self.assertEqual(signal.status, "INSUFFICIENT_BASELINE")
        self.assertIsNone(signal.baseline_mean)

    def test_all_weeks_returns_historical_points(self):
        observations = self.observations([1, 1, 1, 1, 1, 10])
        latest = analyze(observations)
        historical = analyze(observations, latest_only=False)
        self.assertEqual(len(latest), 1)
        self.assertEqual(len(historical), 6)
        self.assertEqual(historical[-1].status, "ALERT")

    def test_separate_series_are_analyzed_independently(self):
        observations = self.observations([1, 1, 1, 1, 10])
        observations.extend(self.observations([3, 3, 3, 3, 3], disease="Gastrointestinal Illness"))
        results = analyze(observations)
        self.assertEqual(len(results), 2)
        statuses = {item.disease: item.status for item in results}
        self.assertEqual(statuses["Respiratory"], "ALERT")
        self.assertEqual(statuses["Gastrointestinal Illness"], "CLEAR")

    def test_conflicting_population_for_region_week_is_rejected(self):
        day = date(2026, 1, 5)
        observations = [
            Observation(day, "North", "Respiratory", 1, 100_000),
            Observation(day, "North", "Gastrointestinal", 1, 110_000),
        ]
        with self.assertRaisesRegex(ValueError, "conflicting population"):
            analyze(observations)

    def test_invalid_configuration_is_rejected(self):
        with self.assertRaises(ValueError):
            SurveillanceConfig(baseline_weeks=1)
        with self.assertRaises(ValueError):
            SurveillanceConfig(minimum_rate_ratio=0.5)
        with self.assertRaises(ValueError):
            SurveillanceConfig(minimum_z_score=float("nan"))
        with self.assertRaises(ValueError):
            SurveillanceConfig(baseline_weeks=2.5)


if __name__ == "__main__":
    unittest.main()

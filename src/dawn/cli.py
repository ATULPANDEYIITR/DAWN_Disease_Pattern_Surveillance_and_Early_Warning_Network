"""Command-line interface for DAWN."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .engine import analyze
from .io import InputDataError, read_observations, write_reports
from .models import SurveillanceConfig


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dawn",
        description="Screen aggregate disease counts for unusual weekly increases.",
        epilog=(
            "DAWN produces screening signals only. It does not diagnose disease, "
            "declare outbreaks, or replace public-health review."
        ),
    )
    parser.add_argument("input", type=Path, help="aggregate CSV input file")
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path(os.environ.get("DAWN_OUTPUT_DIR", "reports")),
        help="report directory (default: DAWN_OUTPUT_DIR or ./reports)",
    )
    parser.add_argument(
        "--baseline-weeks", type=int,
        default=os.environ.get("DAWN_BASELINE_WEEKS", "4"),
        help="number of prior calendar weeks in the baseline (minimum 2)",
    )
    parser.add_argument(
        "--minimum-cases", type=int,
        default=os.environ.get("DAWN_MINIMUM_CASES", "5"),
        help="minimum observed weekly cases for an alert",
    )
    parser.add_argument(
        "--minimum-rate-ratio", type=float,
        default=os.environ.get("DAWN_MINIMUM_RATE_RATIO", "2.0"),
        help="minimum observed-to-baseline ratio for an alert",
    )
    parser.add_argument(
        "--minimum-z-score", type=float,
        default=os.environ.get("DAWN_MINIMUM_Z_SCORE", "2.0"),
        help="minimum standardized deviation for an alert",
    )
    parser.add_argument(
        "--all-weeks", action="store_true",
        help="write results for every week with sufficient history, not only each series' latest week",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        config = SurveillanceConfig(
            baseline_weeks=args.baseline_weeks,
            minimum_cases=args.minimum_cases,
            minimum_rate_ratio=args.minimum_rate_ratio,
            minimum_z_score=args.minimum_z_score,
        )
        observations = read_observations(args.input)
        signals = analyze(observations, config, latest_only=not args.all_weeks)
        csv_path, json_path = write_reports(signals, args.output_dir, config)
    except (InputDataError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    alert_count = sum(signal.status == "ALERT" for signal in signals)
    insufficient_count = sum(signal.status == "INSUFFICIENT_BASELINE" for signal in signals)
    print(f"DAWN analyzed {len(observations)} input row(s) across {len(signals)} result(s).")
    print(f"Alerts: {alert_count}; insufficient baseline: {insufficient_count}.")
    print(f"CSV report: {csv_path}")
    print(f"JSON report: {json_path}")
    return 0

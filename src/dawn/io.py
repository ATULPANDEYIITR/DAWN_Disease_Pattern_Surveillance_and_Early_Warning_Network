"""Input validation and report writing for DAWN."""

from __future__ import annotations

import csv
import json
import os
import tempfile
from collections.abc import Iterable
from dataclasses import asdict
from datetime import UTC, date, datetime
from pathlib import Path

from .models import Observation, SurveillanceConfig, SurveillanceSignal


class InputDataError(ValueError):
    """Raised when an aggregate surveillance CSV violates the data contract."""


REQUIRED_COLUMNS = {"date", "region", "disease", "cases"}
OPTIONAL_COLUMNS = {"population"}
ALLOWED_COLUMNS = REQUIRED_COLUMNS | OPTIONAL_COLUMNS
MAX_COUNT = 2_147_483_647
MAX_POPULATION = 1_000_000_000_000
MAX_INPUT_BYTES = 25 * 1024 * 1024
MAX_INPUT_ROWS = 100_000


def read_observations(path: str | Path) -> list[Observation]:
    """Read and validate an aggregate CSV file.

    Only date, region, disease, cases, and optional population are accepted.
    Rejecting unknown columns helps prevent accidental ingestion of identifiers
    or other fields that do not belong in this aggregate-only tool.
    """
    source = Path(path)
    if not source.exists() or not source.is_file():
        raise InputDataError(f"input file does not exist or is not a file: {source}")

    observations: list[Observation] = []
    try:
        with source.open("r", encoding="utf-8-sig", newline="") as handle:
            if os.fstat(handle.fileno()).st_size > MAX_INPUT_BYTES:
                raise InputDataError(
                    f"input file exceeds the {MAX_INPUT_BYTES // (1024 * 1024)} MiB size limit"
                )
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                raise InputDataError("CSV is empty or has no header row")

            normalized = [name.strip().lower() if name else "" for name in reader.fieldnames]
            if any(not name for name in normalized):
                raise InputDataError("CSV contains a blank column name")
            if len(normalized) != len(set(normalized)):
                raise InputDataError("CSV contains duplicate column names")

            missing = REQUIRED_COLUMNS - set(normalized)
            unknown = set(normalized) - ALLOWED_COLUMNS
            if missing:
                raise InputDataError(f"missing required column(s): {', '.join(sorted(missing))}")
            if unknown:
                raise InputDataError(
                    "unsupported column(s): " + ", ".join(sorted(unknown))
                    + ". Only aggregate fields date, region, disease, cases, and population are accepted."
                )

            reader.fieldnames = normalized
            for line_number, row in enumerate(reader, start=2):
                if line_number - 1 > MAX_INPUT_ROWS:
                    raise InputDataError(
                        f"input exceeds the {MAX_INPUT_ROWS:,} data-row limit"
                    )
                if row is None or all(value is None or not str(value).strip() for value in row.values()):
                    continue
                if None in row:
                    raise InputDataError(f"line {line_number}: row has more values than the header")

                raw_date = _required_text(row, "date", line_number)
                if len(raw_date) != 10 or raw_date[4] != "-" or raw_date[7] != "-":
                    raise InputDataError(f"line {line_number}: date must use YYYY-MM-DD format")
                try:
                    observed_on = date.fromisoformat(raw_date)
                except ValueError as exc:
                    raise InputDataError(f"line {line_number}: invalid date {raw_date!r}") from exc

                region = _dimension(_required_text(row, "region", line_number), "region", line_number)
                disease = _dimension(_required_text(row, "disease", line_number), "disease", line_number)
                cases = _integer(_required_text(row, "cases", line_number), "cases", line_number, 0, MAX_COUNT)
                raw_population = (row.get("population") or "").strip()
                population = (
                    _integer(raw_population, "population", line_number, 1, MAX_POPULATION)
                    if raw_population
                    else None
                )
                observations.append(Observation(observed_on, region, disease, cases, population))
    except UnicodeDecodeError as exc:
        raise InputDataError("input must be valid UTF-8 CSV") from exc
    except csv.Error as exc:
        raise InputDataError(f"invalid CSV: {exc}") from exc
    except OSError as exc:
        raise InputDataError(f"cannot read input file {source}: {exc}") from exc

    if not observations:
        raise InputDataError("CSV contains no data rows")
    return observations


def _required_text(row: dict[str, str | None], field: str, line_number: int) -> str:
    value = (row.get(field) or "").strip()
    if not value:
        raise InputDataError(f"line {line_number}: {field} must not be blank")
    return value


def _dimension(value: str, field: str, line_number: int) -> str:
    if len(value) > 120:
        raise InputDataError(f"line {line_number}: {field} must be 120 characters or fewer")
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise InputDataError(f"line {line_number}: {field} contains a control character")
    return value


def _integer(value: str, field: str, line_number: int, minimum: int, maximum: int) -> int:
    try:
        parsed = int(value, 10)
    except ValueError as exc:
        raise InputDataError(f"line {line_number}: {field} must be an integer") from exc
    if parsed < minimum or parsed > maximum:
        raise InputDataError(
            f"line {line_number}: {field} must be between {minimum} and {maximum}"
        )
    return parsed


def write_reports(
    signals: Iterable[SurveillanceSignal],
    output_dir: str | Path,
    config: SurveillanceConfig,
) -> tuple[Path, Path]:
    """Write signals.csv and report.json atomically into the output directory."""
    results = list(signals)
    destination = Path(output_dir)
    try:
        destination.mkdir(parents=True, exist_ok=True)
        csv_path = destination / "signals.csv"
        json_path = destination / "report.json"
        rows = [signal.to_dict() for signal in results]
        columns = list(rows[0]) if rows else list(SurveillanceSignal.__dataclass_fields__)

        _atomic_write(csv_path, lambda handle: _write_csv(handle, columns, rows))
        payload = {
            "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "engine": "DAWN",
            "configuration": asdict(config),
            "record_count": len(rows),
            "alert_count": sum(row["status"] == "ALERT" for row in rows),
            "clear_count": sum(row["status"] == "CLEAR" for row in rows),
            "insufficient_baseline_count": sum(
                row["status"] == "INSUFFICIENT_BASELINE" for row in rows
            ),
            "alerts": [row for row in rows if row["status"] == "ALERT"],
        }
        _atomic_write(
            json_path,
            lambda handle: json.dump(payload, handle, indent=2, ensure_ascii=False, allow_nan=False),
        )
    except OSError as exc:
        raise InputDataError(f"cannot write reports to {destination}: {exc}") from exc
    return csv_path, json_path


def _write_csv(handle, columns: list[str], rows: list[dict]) -> None:
    writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="raise")
    writer.writeheader()
    writer.writerows(rows)


def _atomic_write(path: Path, write_callback) -> None:
    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=path.parent,
            prefix=f".{path.name}.", suffix=".tmp", delete=False
        ) as handle:
            temporary_path = handle.name
            write_callback(handle)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, path)
        temporary_path = None
    finally:
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass

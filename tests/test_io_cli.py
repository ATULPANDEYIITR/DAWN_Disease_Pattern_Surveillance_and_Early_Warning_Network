import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dawn.cli import main
from dawn.engine import analyze
from dawn.io import InputDataError, read_observations, write_reports
from dawn.models import SurveillanceConfig


class InputValidationTests(unittest.TestCase):
    def write_csv(self, directory, content):
        path = Path(directory) / "input.csv"
        path.write_text(content, encoding="utf-8")
        return path

    def test_reads_and_preserves_valid_aggregate_rows(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_csv(
                temporary,
                "date,region,disease,cases,population\n"
                "2026-01-05,North,Respiratory,2,100000\n"
                "2026-01-06,North,Respiratory,3,100000\n",
            )
            rows = read_observations(path)
            self.assertEqual(len(rows), 2)
            self.assertEqual(sum(row.cases for row in rows), 5)
            self.assertEqual(rows[0].population, 100_000)

    def test_rejects_unknown_columns_to_prevent_non_aggregate_ingestion(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_csv(
                temporary,
                "date,region,disease,cases,patient_id\n"
                "2026-01-05,North,Respiratory,2,person-1\n",
            )
            with self.assertRaisesRegex(InputDataError, "unsupported column"):
                read_observations(path)

    def test_rejects_duplicate_headers_after_normalization(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_csv(
                temporary,
                "date,Date,region,disease,cases\n2026-01-05,2026-01-05,North,Respiratory,2\n",
            )
            with self.assertRaisesRegex(InputDataError, "duplicate column"):
                read_observations(path)

    def test_rejects_rows_with_extra_values(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_csv(
                temporary,
                "date,region,disease,cases\n2026-01-05,North,Respiratory,2,unexpected\n",
            )
            with self.assertRaisesRegex(InputDataError, "more values than the header"):
                read_observations(path)

    def test_rejects_negative_count(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_csv(
                temporary,
                "date,region,disease,cases\n2026-01-05,North,Respiratory,-1\n",
            )
            with self.assertRaisesRegex(InputDataError, "between 0"):
                read_observations(path)

    def test_rejects_empty_data_section(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_csv(temporary, "date,region,disease,cases\n")
            with self.assertRaisesRegex(InputDataError, "no data rows"):
                read_observations(path)

    def test_rejects_invalid_date(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_csv(
                temporary,
                "date,region,disease,cases\n2026-99-40,North,Respiratory,2\n",
            )
            with self.assertRaisesRegex(InputDataError, "invalid date"):
                read_observations(path)

    def test_rejects_input_over_configured_row_limit(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_csv(
                temporary,
                "date,region,disease,cases\n"
                "2026-01-05,North,Respiratory,1\n"
                "2026-01-12,North,Respiratory,1\n",
            )
            with patch("dawn.io.MAX_INPUT_ROWS", 1), self.assertRaisesRegex(
                InputDataError, "1 data-row limit"
            ):
                read_observations(path)

    def test_rejects_input_over_configured_file_size_limit(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_csv(
                temporary,
                "date,region,disease,cases\n2026-01-05,North,Respiratory,1\n",
            )
            with patch("dawn.io.MAX_INPUT_BYTES", 8), self.assertRaisesRegex(
                InputDataError, "size limit"
            ):
                read_observations(path)

    def test_rejects_conflicting_population(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_csv(
                temporary,
                "date,region,disease,cases,population\n"
                "2026-01-05,North,Respiratory,2,100000\n"
                "2026-01-06,North,Gastrointestinal,1,110000\n",
            )
            with self.assertRaisesRegex(ValueError, "conflicting population"):
                analyze(read_observations(path))


class ReportAndCliTests(unittest.TestCase):
    def test_reports_include_machine_readable_counts(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "input.csv"
            path.write_text(
                "date,region,disease,cases,population\n"
                "2026-01-05,North,Respiratory,2,100000\n"
                "2026-01-12,North,Respiratory,2,100000\n"
                "2026-01-19,North,Respiratory,2,100000\n"
                "2026-01-26,North,Respiratory,2,100000\n"
                "2026-02-02,North,Respiratory,12,100000\n",
                encoding="utf-8",
            )
            rows = read_observations(path)
            output_dir = Path(temporary) / "reports"
            csv_path, json_path = write_reports(analyze(rows), output_dir, SurveillanceConfig())
            with json_path.open(encoding="utf-8") as handle:
                payload = json.load(handle)
            self.assertEqual(payload["record_count"], 1)
            self.assertEqual(payload["alert_count"], 1)
            with csv_path.open(encoding="utf-8", newline="") as handle:
                csv_rows = list(csv.DictReader(handle))
            self.assertEqual(csv_rows[0]["status"], "ALERT")

    def test_cli_writes_reports_and_returns_success(self):
        with tempfile.TemporaryDirectory() as temporary:
            input_path = Path(temporary) / "input.csv"
            input_path.write_text(
                "date,region,disease,cases\n"
                "2026-01-05,North,Respiratory,1\n"
                "2026-01-12,North,Respiratory,1\n"
                "2026-01-19,North,Respiratory,1\n"
                "2026-01-26,North,Respiratory,1\n"
                "2026-02-02,North,Respiratory,10\n",
                encoding="utf-8",
            )
            output_dir = Path(temporary) / "out"
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = main([str(input_path), "--output-dir", str(output_dir)])
            self.assertEqual(code, 0)
            self.assertTrue((output_dir / "signals.csv").is_file())
            self.assertTrue((output_dir / "report.json").is_file())
            self.assertIn("Alerts: 1", stdout.getvalue())

    def test_cli_returns_actionable_error_for_missing_file(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = main(["/path/that/does/not/exist.csv"])
        self.assertEqual(code, 2)
        self.assertIn("input file does not exist", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from export_pdf import run_preflight
from progress import ProgressReporter, format_duration


class ProgressReporterTests(unittest.TestCase):
    def test_reports_processed_remaining_and_eta(self):
        output = io.StringIO()
        with patch("progress.time.monotonic", side_effect=[10.0, 12.0, 14.0]):
            with redirect_stdout(output):
                progress = ProgressReporter("Scoring", 4)
                progress.update(2)
                progress.update(4)

        lines = output.getvalue().splitlines()
        self.assertIn("0/4 photos processed | 4 left | elapsed 0s | ETA calculating", lines[0])
        self.assertIn("2/4 photos processed | 2 left | elapsed 2s | ETA 2s", lines[1])
        self.assertIn("4/4 photos processed | 0 left | elapsed 4s | ETA 0s", lines[2])

    def test_throttles_intermediate_updates_but_emits_completion(self):
        output = io.StringIO()
        with patch("progress.time.monotonic", side_effect=[0.0, 0.5, 0.8, 1.0]):
            with redirect_stdout(output):
                progress = ProgressReporter("Rendering", 3, "spreads", interval_seconds=1.0)
                progress.update(1)
                progress.update(2)
                progress.update(3)

        lines = output.getvalue().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertIn("1/3 spreads", lines[1])
        self.assertIn("3/3 spreads", lines[2])

    def test_formats_elapsed_time(self):
        self.assertEqual(format_duration(61), "1m 1s")
        self.assertEqual(format_duration(3661), "1h 1m")

    def test_forwards_progress_to_callback(self):
        messages = []
        with patch("progress.time.monotonic", side_effect=[0.0, 1.0]):
            with redirect_stdout(io.StringIO()):
                progress = ProgressReporter("Face detection", 1, on_progress=messages.append)
                progress.update(1)

        self.assertEqual(len(messages), 2)
        self.assertIn("0/1 photos", messages[0])
        self.assertIn("1/1 photos", messages[1])

    def test_preflight_forwards_spread_progress(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            spreads_path = Path(temp_dir) / "spreads.json"
            spreads_path.write_text(json.dumps([
                {"spread": 1, "layout": "hero"},
                {"spread": 2, "layout": "hero"},
            ]), encoding="utf-8")
            messages = []
            with redirect_stdout(io.StringIO()):
                results = run_preflight(
                    str(Path(temp_dir) / "rendered"),
                    str(spreads_path),
                    on_progress=messages.append,
                )

        self.assertEqual(len(results), 2)
        self.assertIn("2/2 spreads processed", messages[-1])


if __name__ == "__main__":
    unittest.main()

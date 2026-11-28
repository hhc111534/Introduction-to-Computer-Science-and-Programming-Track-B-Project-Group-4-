import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from paper_term_explainer.cli import main

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "sample_input.json"


class CLIDiagnosticsTests(unittest.TestCase):
    def run_cli(self, *args, env=None):
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            patch.object(sys, "argv", ["paper-term-explainer", *map(str, args)]),
            patch.dict(os.environ, env or {}, clear=True),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            code = main()
        return code, stdout.getvalue(), stderr.getvalue()

    def test_missing_key_has_specific_error(self):
        code, out, err = self.run_cli(SAMPLE)
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertEqual(json.loads(err)["error"]["code"], "missing_api_key")

    def test_check_config_does_not_read_input_or_call_api(self):
        with (
            patch("paper_term_explainer.cli.load_input") as load,
            patch("paper_term_explainer.cli.DeepSeekClient") as client,
        ):
            code, out, err = self.run_cli(
                "--check-config", env={"DEEPSEEK_API_KEY": "test-only-secret"}
            )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertTrue(json.loads(out)["api_key_present"])
        self.assertNotIn("test-only-secret", out)
        load.assert_not_called()
        client.assert_not_called()

    def test_bad_config_is_actionable_and_redacted(self):
        cases = [
            ({"DEEPSEEK_TIMEOUT": "sensitive-invalid-value"}, "invalid_timeout"),
            ({"DEEPSEEK_TIMEOUT": "nan"}, "invalid_timeout"),
            ({"DEEPSEEK_BASE_URL": "http://example.com"}, "invalid_base_url"),
            ({"DEEPSEEK_BASE_URL": "https://example.com:bad"}, "invalid_base_url"),
            ({"DEEPSEEK_API_KEY": "密钥占位符"}, "invalid_api_key"),
            ({"DEEPSEEK_API_KEY": "secret\nvalue"}, "invalid_api_key"),
        ]
        for overrides, expected in cases:
            with self.subTest(expected=expected, overrides=overrides):
                code, out, err = self.run_cli(
                    "--check-config",
                    env={"DEEPSEEK_API_KEY": "test-only-secret", **overrides},
                )
                self.assertEqual(code, 2)
                self.assertEqual(json.loads(err)["error"]["code"], expected)
                self.assertNotIn("sensitive-invalid-value", err)
                self.assertNotIn("test-only-secret", out + err)

    def test_missing_file_is_distinct_from_missing_key(self):
        with tempfile.TemporaryDirectory() as directory:
            code, _, err = self.run_cli(Path(directory) / "missing.json", "--dry-run")
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(err)["error"]["code"], "input_not_found")

    def test_invalid_json_reports_line_and_not_document_content(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"
            path.write_text('{\n"sensitive-value"\n}', encoding="utf-8")
            code, _, err = self.run_cli(path, "--dry-run")
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(err)["error"]["code"], "invalid_json")
        self.assertIn("第 3 行", err)
        self.assertNotIn("sensitive-value", err)

    def test_invalid_schema_is_distinct_from_json_syntax(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"
            path.write_text('{"context": {}}', encoding="utf-8")
            code, _, err = self.run_cli(path, "--dry-run")
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(err)["error"]["code"], "invalid_input")

    def test_dry_run_needs_no_key(self):
        code, out, err = self.run_cli(SAMPLE, "--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("evidence", json.loads(out))

    def test_module_exit_two_preserves_reason_in_terminal(self):
        result = subprocess.run(
            [sys.executable, "-m", "paper_term_explainer", "--check-config"],
            check=False,
            cwd=ROOT,
            env={**os.environ, "DEEPSEEK_API_KEY": "", "DEEPSEEK_TIMEOUT": "30"},
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stderr)["error"]["code"], "missing_api_key")
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()

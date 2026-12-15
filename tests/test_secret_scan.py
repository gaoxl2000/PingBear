"""Credential scanner tests; generated values exist only in memory."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import secret_scan


class SecretScannerTests(unittest.TestCase):
    def test_provider_key_is_detected_without_returning_value(self):
        value = "sk-" + ("aB3dE6gH9jK2mN5pQ8sT1vW4yZ7cD0fR" * 2)
        findings = secret_scan.scan_text(f'key = "{value}"', "sample.txt")
        self.assertTrue(findings)
        rendered = findings[0].render(metadata=True)
        self.assertNotIn(value, rendered)
        self.assertIn("provider-api-key", rendered)
        self.assertIn("len=", rendered)

    def test_session_token_assignment_is_detected(self):
        value = "AbCdEf123456GhIjKl7890MnOpQrStUvWx"
        findings = secret_scan.scan_text(f"'xsec_token': '{value}'", "sample.py")
        self.assertTrue(any(item.category == "literal-xsec_token" for item in findings))

    def test_documentation_placeholders_are_ignored(self):
        text = (
            "PUSHPLUS_TOKEN=<your-token>\n"
            "api_key = 'replace-me'\n"
            "Authorization: Bearer YOUR_TOKEN_HERE\n"
        )
        self.assertEqual(secret_scan.scan_text(text, "README.md"), [])

    def test_redaction_never_replaces_ordinary_text(self):
        value = "ghp_" + "0123456789abcdefghijKLMNO"
        redacted, count = secret_scan.redact_text(f"before {value} after")
        self.assertEqual(count, 1)
        self.assertEqual(redacted, "before <REDACTED> after")


if __name__ == "__main__":
    unittest.main()

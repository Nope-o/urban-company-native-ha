"""Tests for the local, value-free HAR summarizer."""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

from urban_company_web.har_summary import main, summarize_har


class HarSummaryTests(unittest.TestCase):
    def test_summary_keeps_contract_shape_and_omits_private_values(self):
        private_values = (
            "919999888877",
            "123456",
            "cookie-secret-value",
            "auth-token-secret",
            "hidden-query-value",
            "Madhav Example",
        )
        document = {
            "log": {
                "entries": [{
                    "request": {
                        "method": "POST",
                        "url": (
                            "https://api.example.test/v2/profile/919999888877/details"
                            "?phone=hidden-query-value&source=web"
                        ),
                        "headers": [
                            {"name": "Authorization", "value": "Bearer auth-token-secret"},
                            {"name": "Cookie", "value": "cookie-secret-value"},
                        ],
                        "postData": {
                            "mimeType": "application/json",
                            "text": json.dumps({
                                "phone": private_values[0],
                                "otp": private_values[1],
                                "device": {"token": private_values[3]},
                            }),
                        },
                    },
                    "response": {
                        "status": 200,
                        "headers": [{"name": "Set-Cookie", "value": private_values[2]}],
                        "content": {
                            "mimeType": "application/json",
                            "text": json.dumps({
                                "user": {"name": private_values[5]},
                                "phone": private_values[0],
                            }),
                        },
                    },
                }],
            },
        }

        summary = summarize_har(document)
        rendered = json.dumps(summary)
        entry = summary["entries"][0]

        self.assertEqual(entry["path"], "/v2/profile/:id/details")
        self.assertEqual(entry["query_names"], ["phone", "source"])
        self.assertIn("authorization", entry["request_header_names"])
        self.assertEqual(entry["request_fields"]["phone"], "string")
        self.assertEqual(entry["request_fields"]["otp"], "string")
        self.assertEqual(entry["response_fields"]["user"]["name"], "string")
        for value in private_values:
            self.assertNotIn(value, rendered)

    def test_non_json_request_body_is_reported_without_its_contents(self):
        document = {
            "log": {
                "entries": [{
                    "request": {
                        "method": "POST",
                        "url": "https://api.example.test/login",
                        "headers": [],
                        "postData": {
                            "mimeType": "text/plain",
                            "text": "private content",
                        },
                    },
                    "response": {"status": 400, "headers": [], "content": {}},
                }],
            },
        }
        entry = summarize_har(document)["entries"][0]
        self.assertEqual(entry["request_fields"], {
            "type": "non_json", "mime_type": "text/plain",
        })

    def test_rejects_documents_without_har_entries(self):
        with self.assertRaisesRegex(ValueError, "HAR log.entries"):
            summarize_har({"log": {}})

    def test_cli_explains_an_empty_capture(self):
        with tempfile.TemporaryDirectory() as directory:
            har_path = Path(directory) / "empty.har"
            har_path.write_text(json.dumps({"log": {"entries": []}}), encoding="utf-8")
            stderr = io.StringIO()
            with patch.object(sys, "argv", ["har_summary", str(har_path)]):
                with redirect_stderr(stderr):
                    result = main()
        self.assertEqual(result, 2)
        self.assertIn("No HTTP requests were captured", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()

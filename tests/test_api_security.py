# Code produced by Thomas Serdioukov.

import os
import sys
import tempfile
import unittest
from uuid import uuid4
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
os.environ["AGENT_PROVIDER"] = "local"
os.environ["WORKFLOW_DB_PATH"] = str(Path(tempfile.gettempdir()) / f"regulated-agent-test-{uuid4()}.db")

from fastapi.testclient import TestClient

from regulated_document_agent.api import app


class ApiSecurityTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_rejects_unsupported_file_extension(self):
        response = self.client.post(
            "/documents/process",
            files={"file": ("payload.html", b"<script>alert(1)</script>", "text/plain")},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Only .txt and .pdf files are supported", response.text)

    def test_rejects_empty_upload(self):
        response = self.client.post(
            "/documents/process",
            files={"file": ("empty.txt", b"   ", "text/plain")},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Uploaded document is empty", response.text)

    def test_rejects_oversized_upload(self):
        content = b"x" * (2 * 1024 * 1024 + 1)
        response = self.client.post(
            "/documents/process",
            files={"file": ("large.txt", content, "text/plain")},
        )

        self.assertEqual(response.status_code, 413)

    def test_adds_security_headers(self):
        response = self.client.get("/main")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertEqual(response.headers["x-frame-options"], "DENY")
        self.assertIn("default-src 'self'", response.headers["content-security-policy"])
        self.assertNotIn("unsafe-inline", response.headers["content-security-policy"])

    def test_root_redirects_to_main_workspace(self):
        response = self.client.get("/", follow_redirects=False)

        self.assertEqual(response.status_code, 307)
        self.assertEqual(response.headers["location"], "/main")

    def test_docs_csp_allows_swagger_assets(self):
        response = self.client.get("/docs")

        self.assertEqual(response.status_code, 200)
        self.assertIn("https://cdn.jsdelivr.net", response.headers["content-security-policy"])

    def test_metrics_endpoint_returns_operational_summary(self):
        self.client.post("/documents/process-high-risk-sample")
        response = self.client.get("/metrics")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("decisions", data)
        self.assertIn("pending_reviews", data)
        self.assertIn("prompt_versions", data)

    def test_agent_status_does_not_expose_secrets(self):
        response = self.client.get("/agent/status")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("provider", data)
        self.assertNotIn("api_key", data)
        self.assertIn("api_key_configured", data)

    def test_review_item_can_be_resolved(self):
        self.client.post("/documents/process-high-risk-sample")
        reviews = self.client.get("/reviews").json()["items"]
        pending = next(review for review in reviews if review["status"] == "pending")

        response = self.client.patch(
            f"/reviews/{pending['review_id']}",
            json={"status": "approved", "reviewer": "Thomas Serdioukov", "notes": "Accepted for test."},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "approved")
        self.assertEqual(data["reviewer"], "Thomas Serdioukov")

    def test_review_queue_limit_is_bounded(self):
        self.client.post("/documents/process-high-risk-sample")
        self.client.post("/documents/process-high-risk-sample")

        response = self.client.get("/reviews?limit=1")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertLessEqual(len(data["items"]), 1)
        self.assertEqual(data["limit"], 1)
        self.assertEqual(data["offset"], 0)
        self.assertIn("total", data)
        self.assertIn("items", data)

    def test_review_queue_supports_offset(self):
        self.client.post("/documents/process-high-risk-sample")
        self.client.post("/documents/process-high-risk-sample")

        first_page = self.client.get("/reviews?limit=1&offset=0").json()
        second_page = self.client.get("/reviews?limit=1&offset=1").json()

        self.assertEqual(first_page["offset"], 0)
        self.assertEqual(second_page["offset"], 1)
        if first_page["items"] and second_page["items"]:
            self.assertNotEqual(first_page["items"][0]["review_id"], second_page["items"][0]["review_id"])

    def test_review_queue_rejects_excessive_limit(self):
        response = self.client.get("/reviews?limit=1000")

        self.assertEqual(response.status_code, 422)

    def test_invalid_review_status_is_rejected(self):
        response = self.client.patch(
            "/reviews/1",
            json={"status": "maybe", "reviewer": "Thomas Serdioukov", "notes": ""},
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()

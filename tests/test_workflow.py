# Code produced by Thomas Serdioukov.

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from regulated_document_agent.models import DocumentInput, ReviewDecision
from regulated_document_agent.workflow import RegulatedDocumentWorkflow


class WorkflowTests(unittest.TestCase):
    def test_workflow_approves_complete_medium_risk_document(self):
        content = b"""
        Document Type: Environmental Permit Application
        Applicant: Northern Grid Services Inc.
        Effective Date: 2026-06-01
        Expiry Date: 2027-06-01
        Requested Amount: $185,000
        Jurisdiction: Alberta
        Risk Rating: Medium
        Obligation: Maintain inspection records for seven years.
        """

        state = RegulatedDocumentWorkflow().run(
            DocumentInput(filename="sample.txt", content=content, content_type="text/plain")
        )

        self.assertEqual(state.decision, ReviewDecision.APPROVED)
        self.assertEqual(state.extracted.applicant_name, "Northern Grid Services Inc.")
        self.assertEqual(state.extracted.requested_amount, 185000.0)
        self.assertGreaterEqual(state.confidence, 0.82)

    def test_workflow_routes_high_risk_to_human_review(self):
        content = b"""
        Document Type: Infrastructure Funding Request
        Applicant: Prairie Water Authority
        Effective Date: 2026-07-01
        Expiry Date: 2028-07-01
        Requested Amount: $375,000
        Jurisdiction: Saskatchewan
        Risk Rating: High
        """

        state = RegulatedDocumentWorkflow().run(
            DocumentInput(filename="review.txt", content=content, content_type="text/plain")
        )

        self.assertEqual(state.decision, ReviewDecision.NEEDS_REVIEW)
        self.assertTrue(any(issue.field == "requested_amount" for issue in state.validation_issues))
        self.assertTrue(any(issue.field == "risk_rating" for issue in state.validation_issues))

    def test_workflow_rejects_missing_required_fields(self):
        content = b"""
        Document Type: Environmental Permit Application
        Applicant: Missing Fields Ltd.
        Requested Amount: $15,000
        """

        state = RegulatedDocumentWorkflow().run(
            DocumentInput(filename="bad.txt", content=content, content_type="text/plain")
        )

        self.assertEqual(state.decision, ReviewDecision.REJECTED)
        self.assertTrue(any(issue.severity == "error" for issue in state.validation_issues))

    def test_workflow_records_retry_attempts(self):
        workflow = RegulatedDocumentWorkflow(max_retries=1)
        attempts = {"count": 0}

        def flaky_node(state):
            attempts["count"] += 1
            if attempts["count"] == 1:
                raise RuntimeError("temporary failure")
            return state

        workflow.nodes = [("flaky_node", flaky_node)]
        state = workflow.run(DocumentInput(filename="sample.txt", content=b"Document Type: Test"))

        self.assertEqual(attempts["count"], 2)
        self.assertTrue(any(event["event_type"] == "node_failed" for event in state.audit_events))


if __name__ == "__main__":
    unittest.main()

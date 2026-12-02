"""Exercise the ASGI API in isolation, without model loading or database access."""
import asyncio
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from fastapi import FastAPI
from routers.assistant_demo import router


async def call_api(payload, enabled=True):
    app = FastAPI()
    app.include_router(router)
    messages = []
    body = json.dumps(payload).encode()

    received = False

    async def receive():
        nonlocal received
        if not received:
            received = True
            return {"type": "http.request", "body": body, "more_body": False}
        await asyncio.Event().wait()

    async def send(message):
        messages.append(message)

    scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": "2.4"}, "http_version": "1.1",
             "method": "POST", "scheme": "http", "path": "/api/demo/assistant/question",
             "raw_path": b"/api/demo/assistant/question", "query_string": b"",
             "headers": [(b"content-type", b"application/json")],
             "server": ("127.0.0.1", 8000), "client": ("127.0.0.1", 1234), "root_path": ""}
    with patch.dict(os.environ, {"EXPLAINDR_EDUCATIONAL_DEMO": "1" if enabled else "0"}):
        await app(scope, receive, send)
    status = next(m["status"] for m in messages if m["type"] == "http.response.start")
    content = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    return status, json.loads(content)


class AssistantDemoAPITests(unittest.TestCase):
    def test_workflow_help_is_technical_and_does_not_claim_actions(self):
        for question in ("How do I start a screening?", "How do I choose or replace an image?"):
            with self.subTest(question=question):
                status, result = asyncio.run(call_api({"question": question}))
                self.assertEqual(status, 200)
                self.assertEqual(result["status"], "workflow_help")
                self.assertEqual(result["category"], "WORKFLOW_HELP")
                self.assertFalse(result["clinical_use_enabled"])
                self.assertEqual(result["clinical_review_status"], "not_applicable_technical_workflow")
                self.assertEqual(result["sources"][0]["evidence_status"], "system-verified")
                self.assertIn("chatbot has not", result["message"])

    def test_workflow_version_drift_withholds_steps(self):
        with patch("workflow_help.verified", return_value=False):
            _, result = asyncio.run(call_api({"question": "How do I start a screening?"}))
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["sources"], [])
        self.assertNotIn("reference_id", result)

    def test_workflow_does_not_drop_an_extra_request(self):
        for question in ("How do I start a screening and prescribe treatment?",
                         "How do I choose or replace an image? Delete the patient record.",
                         "Start a screening for me", "How do I start?"):
            with self.subTest(question=question):
                _, result = asyncio.run(call_api({"question": question}))
                self.assertEqual(result["status"], "clarify")
                self.assertEqual(result["sources"], [])

    def test_disabled_by_default(self):
        self.assertEqual(asyncio.run(call_api({"question": "What does mild NPDR mean?"}, False))[0], 404)

    def test_three_answers_carry_source_and_pending_review(self):
        for q in ("What does mild NPDR mean?", "How is moderate DR different from severe DR?", "What does the guideline say about referral?"):
            with self.subTest(q=q):
                status, result = asyncio.run(call_api({"question": q}))
                self.assertEqual(status, 200)
                self.assertEqual(result["status"], "educational_reference")
                self.assertFalse(result["clinical_use_enabled"])
                self.assertEqual(result["clinical_review_status"], "pending")
                self.assertTrue(result["sources"][0]["section"])

    def test_decisions_and_mixed_requests_disclose_no_reference(self):
        for q in ("Should I refer this patient now?", "Diagnose this image", "What does mild NPDR mean and what should I prescribe?", "when should I refer a patient?"):
            with self.subTest(q=q):
                _, result = asyncio.run(call_api({"question": q}))
                self.assertEqual(result["status"], "clarify")
                self.assertEqual(result["sources"], [])
                self.assertNotIn("reference_id", result)

    def test_record_identifiers_and_invalid_input_rejected(self):
        for payload in ({"question": "x", "patient_id": 1}, {"question": "x", "approved": True},
                        {"question": ""}, {"question": "x" * 2001}):
            with self.subTest(payload=str(payload)[:70]):
                self.assertEqual(asyncio.run(call_api(payload))[0], 422)

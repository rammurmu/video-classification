"""RunAsh MVP tests using only the Python standard library."""

import json
import unittest
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from runash.api import RunAshHandler


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.handler = type("TestRunAshHandler", (RunAshHandler,), {"service": RunAshHandler.service.__class__()})
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), cls.handler)
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, method, path, payload=None, raw_data=None):
        if raw_data is not None:
            data = raw_data
        else:
            data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = Request(self.base_url + path, data=data, method=method)
        if data is not None:
            request.add_header("Content-Type", "application/json")
        try:
            response = urlopen(request, timeout=2)
        except HTTPError as response:
            pass
        return response.status, json.loads(response.read().decode("utf-8"))

    def create_session(self):
        return self.request("POST", "/sessions", {
            "product_id": "mug-1", "product_name": "Travel Mug", "product_context": "Insulated steel"
        })[1]

    def test_create_event_and_synthesis(self):
        status, created = self.request("POST", "/sessions", {
            "product_id": "mug-1", "product_name": "Travel Mug", "product_context": "Insulated steel"
        })
        self.assertEqual(status, 201)
        session_id = created["session_id"]
        status, result = self.request("POST", f"/sessions/{session_id}/events", {
            "type": "viewer_question", "text": "Does it keep drinks warm?"
        })
        self.assertEqual(status, 200)
        self.assertEqual(result["event"]["event_type"], "viewer_question")
        self.assertEqual(result["actions"][0]["kind"], "answer_question")
        self.assertEqual(result["synthesis"]["status"], "placeholder")
        self.assertEqual(len(result["synthesis"]["conditioning_vector"]), 16)
        status, plan = self.request("POST", f"/sessions/{session_id}/synthesis", {})
        self.assertEqual(status, 200)
        self.assertIn("Does it keep drinks warm?", plan["scene_brief"])

    def test_invalid_event_returns_400(self):
        created = self.create_session()
        status, error = self.request("POST", f"/sessions/{created['session_id']}/events", {"type": "unknown"})
        self.assertEqual(status, 400)
        self.assertIn("type must be one of", error["error"])

    def test_low_inventory_requires_explicit_approval(self):
        created = self.create_session()
        session_id = created["session_id"]
        _, result = self.request("POST", f"/sessions/{session_id}/events", {"type": "low_inventory"})
        action = result["actions"][0]
        self.assertTrue(action["requires_approval"])
        self.assertFalse(action["approved"])
        status, approved = self.request("POST", f"/sessions/{session_id}/actions/{action['action_id']}/approve", {})
        self.assertEqual(status, 200)
        self.assertTrue(approved["approved"])

    def test_approval_rejected_for_unrestricted_suggestion(self):
        created = self.create_session()
        session_id = created["session_id"]
        _, result = self.request("POST", f"/sessions/{session_id}/events", {"type": "product_demo"})
        action_id = result["actions"][0]["action_id"]
        status, error = self.request("POST", f"/sessions/{session_id}/actions/{action_id}/approve", {})
        self.assertEqual(status, 409)
        self.assertIn("does not require approval", error["error"])

    def test_malformed_json_returns_400(self):
        status, error = self.request("POST", "/sessions", raw_data=b"{")
        self.assertEqual(status, 400)
        self.assertIn("valid JSON", error["error"])

    def test_unknown_session_returns_404(self):
        status, error = self.request("GET", "/sessions/missing")
        self.assertEqual(status, 404)
        self.assertEqual(error["error"], "session not found")

    def test_health_ignores_query_string(self):
        status, body = self.request("GET", "/health?verbose=1")
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")

    def test_health(self):
        status, body = self.request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")


if __name__ == "__main__":
    unittest.main()

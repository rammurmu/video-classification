"""Service-level validation and bounded-history tests."""

import unittest

from runash.service import MAX_EVENTS_PER_SESSION, RunAshService


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = RunAshService()
        self.session = self.service.create_session({"product_id": "p1", "product_name": "Product"})
        self.session_id = self.session["session_id"]

    def test_context_limit_is_enforced(self):
        with self.assertRaisesRegex(ValueError, "product_context must be at most"):
            self.service.create_session({
                "product_id": "p2", "product_name": "Product", "product_context": "x" * 2001
            })

    def test_event_history_is_bounded(self):
        for index in range(MAX_EVENTS_PER_SESSION + 5):
            self.service.add_event(self.session_id, {"type": "silence", "text": str(index)})
        events = self.service.get_session(self.session_id)["events"]
        self.assertEqual(len(events), MAX_EVENTS_PER_SESSION)
        self.assertEqual(events[0]["text"], "5")
        self.assertEqual(events[-1]["text"], str(MAX_EVENTS_PER_SESSION + 4))


if __name__ == "__main__":
    unittest.main()

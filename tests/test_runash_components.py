"""Unit tests for deterministic latent conditioning and policy guardrails."""

import unittest

from runash.agent import CommerceAgent
from runash.models import CommerceEvent, LiveSession
from runash.synthesis import LatentConditioner, ScenePlanner


class SynthesisTests(unittest.TestCase):
    def test_conditioning_is_repeatable_and_bounded(self):
        session = LiveSession("s1", "p1", "Bottle", "Steel bottle")
        conditioner = LatentConditioner(8)
        first = conditioner.encode(session, [])
        second = conditioner.encode(session, [])
        self.assertEqual(first, second)
        self.assertEqual(len(first), 8)
        self.assertTrue(all(-1.0 <= value <= 1.0 for value in first))

    def test_planner_includes_product_and_question(self):
        session = LiveSession("s1", "p1", "Bottle", "Steel bottle")
        session.events.append(CommerceEvent("e1", "s1", "viewer_question", "Is it insulated?", "now"))
        plan = ScenePlanner().plan(session)
        self.assertIn("Bottle", plan["scene_brief"])
        self.assertIn("Is it insulated?", plan["scene_brief"])
        self.assertEqual(plan["status"], "placeholder")

    def test_agent_never_executes_offer(self):
        session = LiveSession("s1", "p1", "Bottle")
        event = CommerceEvent("e1", "s1", "low_inventory", "", "now")
        actions = CommerceAgent().recommend(session, event)
        self.assertEqual(len(actions), 1)
        self.assertTrue(actions[0].requires_approval)
        self.assertFalse(actions[0].approved)


if __name__ == "__main__":
    unittest.main()

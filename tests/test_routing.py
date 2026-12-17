"""Check the model-facing assertions without a client, account or listener."""
import json
import unittest

from tools import check_routing as routing


def reply(key, data):
    return {"type": "function_call_output", "call_id": key,
            "output": "Wall time: 0 seconds\nOutput:\n" + json.dumps(data)}


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.game = {"id": "fixture", "title": "Demo"}
        self.requests = [
            {"tools": [{"name": "mcp__snes", "tools": [{"name": k} for k in routing.TOOLS]}],
             "input": [{"role": "developer", "content": "snes-dev-kit:snes-starter"},
                       {"role": "user", "content": routing.PROMPT}]},
            {"input": [reply("call_1", {"projects": [self.game]})]},
            {"input": [reply("call_2", {"project": self.game, "last_tested": None})]},
            {"input": [{"role": "user", "content": routing.EXPLICIT}, {"content": routing.CACHED}]}
        ]

    def test_dispatch_uses_returned_id(self):
        routing.verify(self.requests, self.game)
        first = routing.action(1, self.requests[0])
        second = routing.action(2, self.requests[1])
        self.assertEqual(first["name"], "list_projects")
        self.assertEqual(second["name"], "inspect_project")
        self.assertEqual(json.loads(second["arguments"]), {"id": self.game["id"]})

    def test_catalog_is_not_skill_invocation(self):
        self.requests[-1]["input"].pop()
        with self.assertRaisesRegex(ValueError, "Explicit"):
            routing.verify(self.requests, self.game)

    def test_missing_tool(self):
        self.requests[0]["tools"][0]["tools"].pop()
        with self.assertRaisesRegex(ValueError, "tools"):
            routing.verify(self.requests, self.game)

    def test_duplicate_reply(self):
        self.requests[1]["input"] *= 2
        with self.assertRaisesRegex(ValueError, "repeated"):
            routing.verify(self.requests, self.game)

    def test_wrong_game(self):
        self.requests[2]["input"] = [reply("call_2", {"project": {}, "last_tested": None})]
        with self.assertRaisesRegex(ValueError, "selection"):
            routing.verify(self.requests, self.game)

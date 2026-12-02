import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "reply-capital" / "scripts"))
import replies


def reply(account="ada", **overrides):
    item = {
        "account": account,
        "post": "Most creators price their integrations too low.",
        "reply": "The integrations I logged got a higher floor once usage days were included.",
        "kind": "fact",
        "new_information": "usage days",
        "would_answer": True,
        "reason": "The post is about pricing and the reply adds usage days, so the author can answer with a number.",
    }
    item.update(overrides)
    return item


def batch(items, accounts=None):
    return {"accounts": accounts or [item["account"] for item in items], "replies": items}


class ReplyTests(unittest.TestCase):
    def test_fact_reply_is_sendable(self):
        result = replies.score(batch([reply()]))
        self.assertTrue(result["pass"])
        self.assertEqual(len(result["send"]), 1)
        self.assertGreaterEqual(result["send"][0]["score"], 4)
        self.assertFalse(result["needs_redraft"])
        example = ROOT / "skills" / "reply-capital" / "examples" / "batch.json"
        loaded = replies.score(json.loads(example.read_text(encoding="utf-8")))
        self.assertTrue(loaded["pass"])
        self.assertGreaterEqual(len(loaded["send"]), 1)

    def test_compliment_is_thrown_out(self):
        result = replies.score(batch([reply(reply="Love this, so true!", new_information="")]))
        self.assertTrue(result["pass"])
        self.assertEqual(result["send"], [])
        self.assertTrue(result["needs_redraft"])
        self.assertIn("compliment with no new information", result["thrown_out"][0]["reasons"])

    def test_new_information_must_be_in_the_reply(self):
        result = replies.score(batch([reply(new_information="usage days were billed extra")]))
        self.assertIn("compliment with no new information", result["thrown_out"][0]["reasons"])

    def test_disagreement_can_send(self):
        item = reply(
            kind="disagreement",
            reply="Creators do not price integrations too low when usage days are counted separately.",
            new_information="usage days are counted separately",
        )
        result = replies.score(batch([item]))
        self.assertEqual(result["send"][0]["kind"], "disagreement")

    def test_low_answer_chance_is_held(self):
        result = replies.score(batch([reply(would_answer=False)]))
        self.assertEqual(result["send"], [])
        self.assertEqual(len(result["hold"]), 1)
        self.assertTrue(result["needs_redraft"])

    def test_over_280_characters_is_thrown_out(self):
        result = replies.score(batch([reply(reply=("usage days " * 40).strip())]))
        self.assertIn("reply is over 280 characters", result["thrown_out"][0]["reasons"])

    def test_batch_is_capped_at_ten(self):
        items = [reply(account=f"user{i}") for i in range(11)]
        result = replies.score(batch(items))
        self.assertFalse(result["pass"])
        self.assertIn("batch is capped at 10", result["violations"])
        self.assertEqual(result["send"], [])

    def test_ten_accounts_can_send(self):
        items = []
        for index in range(10):
            items.append(reply(account=f"user{index}", post=f"Creator {index} prices integrations too low."))
        result = replies.score(batch(items))
        self.assertEqual(len(result["send"]), 10)
        self.assertEqual(result["notes"], [])

    def test_duplicate_account_keeps_the_higher_score(self):
        weak = reply(reason="short")
        strong = reply()
        result = replies.score({"accounts": ["ada"], "replies": [weak, strong]})
        self.assertEqual(len(result["send"]), 1)
        self.assertGreater(result["send"][0]["score"], 3)
        self.assertIn("duplicate account", result["thrown_out"][0]["reasons"])

    def test_cli_usage(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(replies.main([]), 2)


if __name__ == "__main__":
    unittest.main()

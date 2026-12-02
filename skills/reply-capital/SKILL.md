---
name: reply-capital
description: Scores X replies that add a fact or a disagreement, and throws out a compliment that has no new information. Use when drafting replies on X or Twitter, deciding which reply the author would answer, or trimming a reply batch to ten.
license: MIT
---

# Reply capital

The script is the gate. A compliment with no new information is thrown out. The batch is capped at 10. Nothing is posted.

## Ask for these inputs

- Up to ten accounts, and the post to reply to under each one. The working set is ten. Eleven is rejected.
- Whether the reply adds a fact or a disagreement.
- The new information, in the reply's own words.
- Whether the author would actually answer, and why, in at least eight words.

Paste posts the user already has. Do not scrape accounts, do not log into X, and do not post.

## Draft this JSON

```json
{
  "accounts": ["ada"],
  "replies": [
    {
      "account": "ada",
      "post": "the post being answered",
      "reply": "one reply under 280 characters",
      "kind": "fact",
      "new_information": "the phrase that is new, copied from the reply",
      "would_answer": true,
      "reason": "why the author would answer, at least eight words"
    }
  ]
}
```

`kind` is `fact` or `disagreement`. `new_information` must appear in the reply and must not be a compliment word (`love`, `great`, `amazing`, `true`, `facts`).

## Check

From this skill directory:

```bash
python scripts/replies.py score batch.json
```

- `send` is what the user may copy. Each item has a score from 3 to 5.
- `hold` passed the hard rule but `would_answer` is false. Do not lead with these.
- `thrown_out` failed. A compliment lands here.
- `needs_redraft` means `send` is empty. Write again and rerun.
- `pass` false with `batch is capped at 10` means the file is too big. Cut it to ten. Do not split it into hidden batches.

If `pass` is false, or `needs_redraft` is true, fix the drafts and run the script again.

## Show this, then stop

For each item in `send`: the account, the score, and the reply in a copy block.

Then the held and thrown-out accounts, one line each, with the reason.

Ask: Ship it, or change it?

Do not post, schedule, or reply on X.

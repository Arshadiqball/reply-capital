# reply-capital

X replies that add a fact or a disagreement. A compliment with no new information is thrown out.

The script is the gate. Claude drafts. The script scores. Nothing is posted.

## Hard rule

A compliment with no new information is thrown out. The batch is capped at ten replies.

## Install

```bash
npx skills add Arshadiqball/reply-capital
```

Manual:

```bash
cp -r skills/reply-capital ~/.claude/skills/reply-capital
```

## Command

```bash
python skills/reply-capital/scripts/replies.py score skills/reply-capital/examples/batch.json
```

`send` is safe to copy. `hold` passed the rule but the author would not answer. `thrown_out` failed. `needs_redraft` means the send list is empty. A reply over 280 characters is thrown out. The working set is ten accounts; eleven is rejected so this stays a drafting desk.

## Test

```bash
python -m unittest discover -s tests -v
```

Python 3.11 or newer. The standard library is enough.

## What it does not do

It does not log into X, scrape accounts, or post replies. The user copies a reply and sends it.

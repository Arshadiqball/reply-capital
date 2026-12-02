#!/usr/bin/env python3
"""reply-capital — keep a reply only when it adds a fact or a disagreement."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

MAX_BATCH = 10
LIMIT = 280
STOP = {
    "a", "an", "the", "and", "or", "but", "if", "then", "for", "to", "of", "in",
    "on", "at", "by", "with", "from", "as", "is", "are", "was", "were", "be",
    "it", "this", "that", "i", "you", "we", "they", "my", "your", "our", "do",
    "does", "did", "can", "could", "should", "would", "will", "just", "so",
    "about", "into", "not", "no", "what", "when", "where", "who", "why", "how",
    "have", "has", "had", "their", "them", "me", "us",
}
THIN = {
    "love", "great", "amazing", "awesome", "true", "facts", "yes", "same",
    "fire", "good", "nice", "cool", "wow", "congrats", "congratulations",
}
KINDS = {"fact", "disagreement"}


def fold(text: str) -> str:
    return text.casefold().replace("’", "'").replace("`", "'")


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", fold(text))


def content_words(text: str) -> set[str]:
    return {word for word in words(text) if word not in STOP and len(word) >= 4}


def substantive(new_information: str) -> bool:
    kept = [word for word in words(new_information) if word not in STOP and word not in THIN and len(word) >= 3]
    return bool(kept)


def score_reply(post: str, reply: str, reason: str, would_answer: bool) -> int:
    score = 2
    if content_words(post) & set(words(reply)):
        score += 1
    if len(reply) <= LIMIT:
        score += 1
    if would_answer and len(words(reason)) >= 8:
        score += 1
    return score


def score(packet: dict) -> dict:
    accounts = packet.get("accounts")
    replies = packet.get("replies")
    if not isinstance(accounts, list) or not accounts:
        raise ValueError("accounts required")
    if not isinstance(replies, list):
        raise ValueError("replies required")
    if len(accounts) > MAX_BATCH or len(replies) > MAX_BATCH:
        return {
            "pass": False,
            "send": [],
            "hold": [],
            "thrown_out": [],
            "needs_redraft": True,
            "violations": ["batch is capped at 10"],
        }
    cleaned: list[str] = []
    for account in accounts:
        if not isinstance(account, str) or not account.strip():
            raise ValueError("account name required")
        name = account.strip()
        if name in cleaned:
            raise ValueError("duplicate account in the batch")
        cleaned.append(name)
    allowed = set(cleaned)
    send: list[dict] = []
    hold: list[dict] = []
    thrown: list[dict] = []
    best: dict[str, dict] = {}
    duplicates: list[dict] = []
    for item in replies:
        if not isinstance(item, dict):
            raise ValueError("each reply must be an object")
        account = str(item.get("account", "")).strip()
        reply = str(item.get("reply", "")).strip()
        post = str(item.get("post", "")).strip()
        kind = str(item.get("kind", "")).strip()
        new_information = str(item.get("new_information", "")).strip()
        reason = str(item.get("reason", "")).strip()
        would = item.get("would_answer")
        reasons: list[str] = []
        if account not in allowed:
            reasons.append("account is not in the batch")
        if not post:
            reasons.append("post required")
        if not reply:
            reasons.append("reply required")
        if not substantive(new_information) or fold(new_information) not in fold(reply):
            reasons.append("compliment with no new information")
        if kind not in KINDS:
            reasons.append("kind must be fact or disagreement")
        if len(reply) > LIMIT:
            reasons.append("reply is over 280 characters")
        if not isinstance(would, bool):
            reasons.append("would_answer must be true or false")
        if reasons:
            thrown.append({"account": account, "reply": reply, "reasons": reasons})
            continue
        ranked = {
            "account": account,
            "reply": reply,
            "kind": kind,
            "score": score_reply(post, reply, reason, bool(would)),
            "would_answer": would,
        }
        previous = best.get(account)
        if previous is None:
            best[account] = ranked
        elif ranked["score"] > previous["score"]:
            duplicates.append({**previous, "reasons": ["duplicate account"]})
            best[account] = ranked
        else:
            duplicates.append({**ranked, "reasons": ["duplicate account"]})
    for account in cleaned:
        ranked = best.get(account)
        if ranked is None:
            continue
        if ranked["would_answer"]:
            send.append(ranked)
        else:
            hold.append(ranked)
    thrown.extend(duplicates)
    notes = []
    if len(cleaned) < MAX_BATCH:
        notes.append("batch has room for more accounts; the working set is 10")
    return {
        "pass": True,
        "send": send,
        "hold": hold,
        "thrown_out": thrown,
        "needs_redraft": not send,
        "notes": notes,
        "violations": [],
    }


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 2 or argv[0] != "score":
        payload = {"pass": False, "violations": ["usage: replies.py score <batch.json>"]}
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 2
    path = Path(argv[1])
    try:
        packet = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        payload = {"pass": False, "violations": [f"could not read {path.name}: {exc}"]}
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 2
    if not isinstance(packet, dict):
        payload = {"pass": False, "violations": ["expected a JSON object"]}
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 2
    try:
        result = score(packet)
    except ValueError as exc:
        result = {"pass": False, "violations": [str(exc)]}
        json.dump(result, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 1
    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

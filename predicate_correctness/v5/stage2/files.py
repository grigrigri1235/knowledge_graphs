"""Stage 2: file names and JSON writing for compiled/."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

RULE_SET = "rule_set.json"
FACTS = "facts.json"
QUESTIONS = "questions.json"
O_FILE = "O.json"
POLICY = "policy.txt"


def table_name(domain: str) -> str:
    return f"rule_table_{domain}.json"


def dumps(obj) -> str:
    return json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def write_json(path: Path, obj) -> None:
    Path(path).write_text(dumps(obj), encoding="utf-8")


def sha256_entry(entry: dict) -> str:
    body = {k: v for k, v in entry.items() if k != "text_sha256"}
    text = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def snum(s: str) -> int:
    try:
        return int(str(s)[1:])
    except ValueError:
        return 10 ** 9


def sort_sentences(ids) -> list[str]:
    return sorted(set(ids), key=snum)

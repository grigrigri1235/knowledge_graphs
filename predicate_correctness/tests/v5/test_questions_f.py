"""questions slice F: parse_answer fence info string (QS-192, QS-193)."""
from v5.questions import parse_answer


def test_qs_192_json_fence():
    assert parse_answer('```json\n{"answer":"no"}\n```') == ("no", "", "")
    assert parse_answer('```json\n{"answer":"no"}\n```') == parse_answer('```\n{"answer":"no"}\n```')


def test_qs_193_python_fence_invalid():
    assert parse_answer('```python\n{"answer":"no"}\n```') is None

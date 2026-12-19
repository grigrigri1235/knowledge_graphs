"""helpers Session C review FX-HL: O11-1, O11-3."""
from __future__ import annotations

import pytest

from v5.helpers import HelperSet, check_helper


def _run(src, args, params=("s",)):
    hs = HelperSet.from_items([{"name": "h", "params": list(params), "python": src}])
    return hs.call("h", args)


@pytest.mark.parametrize("src,args,expected", [
    ("from datetime import datetime\ndef h(s):\n    return datetime.strptime(s, '%Y-%m-%d').year\n",
     ["2026-01-02"], 2026),
    ("from datetime import datetime\ndef h(s):\n    return datetime.fromisoformat(s).strftime('%Y')\n",
     ["2026-01-02"], "2026"),
    ("from datetime import date\ndef h(s):\n    return date.fromisoformat(s).strftime('%A')\n",
     ["2026-01-02"], "Friday"),
    ("from datetime import date\ndef h(s):\n    d = date.fromisoformat(s)\n    return f\"{d:%Y}\"\n",
     ["2026-01-02"], "2026"),
])
def test_O11_1_datetime_formatting_runs(src, args, expected):
    assert check_helper(src, "h", ["s"]) == []
    assert _run(src, args) == expected


def test_O11_1_source_import_time_still_refused():
    probs = check_helper("import time\ndef h(s):\n    return s\n", "h", ["s"])
    assert any(p.startswith("import:") for p in probs)


def test_O11_3_from_import_missing_name():
    probs = check_helper("from math import tau2\ndef h(x):\n    return x\n", "h", ["x"])
    assert any(p.startswith("import:") and "tau2" in p for p in probs)


def test_O11_3_from_import_missing_datetime_name():
    probs = check_helper("from datetime import nope\ndef h(x):\n    return x\n", "h", ["x"])
    assert any(p.startswith("import:") and "nope" in p for p in probs)


def test_O11_3_valid_from_import_ok():
    assert check_helper("from math import floor\ndef h(x):\n    return floor(x)\n", "h", ["x"]) == []

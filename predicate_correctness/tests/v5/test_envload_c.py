"""envload cases ENV-79..118 (slice c). Contract: envload.md."""
from __future__ import annotations

import copy
import dataclasses
import json

import pytest

from v5.envload import DomainInputs, EnvLoadError, load_domain

POLICY = "# Airline Agent Policy\r\n\r\nThe current time is 2024-05-15 15:00:00 EST.\n  Café — naïve ✈  \n\n"

ORDERS = {"#A2": {"id": "#A2", "total": 5},
          "#A1": {"id": "#A1", "total": 7, "items": [{"sku": "x", "qty": 1}]}}
USERS = {"u_b": {"name": "Bo", "orders": ["#A2"]}, "u_a": {"name": "Al", "orders": []}}


def _info(name, params=None, required=None):
    return {"type": "function", "function": {
        "name": name, "description": "d",
        "parameters": {"type": "object", "properties": params or {}, "required": required or []}}}


def _tool_src(cls, name, params, required, body, sig="data"):
    info = _info(name, params, required)
    return (
        "from typing import Any, Dict\n"
        "from tau_bench.envs.tool import Tool\n\n"
        f"class {cls}(Tool):\n"
        "    @staticmethod\n"
        f"    def invoke({sig}):\n"
        f"{body}\n\n"
        "    @staticmethod\n"
        "    def get_info():\n"
        f"        return {info!r}\n"
    )


STR = {"type": "string", "description": "x"}

MIN_TOOLS = {
    "get_order": _tool_src(
        "GetOrderDetails", "get_order_details", {"order_id": STR}, ["order_id"],
        "        import json\n"
        "        orders = data['orders']\n"
        "        if order_id not in orders:\n"
        "            return 'Error: order not found'\n"
        "        return json.dumps(orders[order_id])", "data, order_id"),
    "cancel_order": _tool_src(
        "CancelOrder", "cancel_order_v2", {"order_id": STR}, ["order_id"],
        "        if order_id not in data['orders']:\n"
        "            return 'Error: order not found'\n"
        "        data['orders'][order_id]['status'] = 'cancelled'\n"
        "        return 'cancelled'", "data, order_id"),
    "count_orders": _tool_src(
        "CountOrders", "count_orders", {}, [], "        return len(data['orders'])"),
    "boom": _tool_src("Boom", "boom", {}, [], "        raise ValueError('kaput')"),
    "unknown_prefix": _tool_src(
        "Echo", "echo", {"text": STR}, ["text"], "        return text", "data, text"),
}


def _write_pkg(root, domain, tables, tools):
    pkg = root / domain
    (pkg / "data").mkdir(parents=True)
    (pkg / "tools").mkdir()
    for stem, tbl in tables.items():
        (pkg / "data" / f"{stem}.json").write_text(json.dumps(tbl), encoding="utf-8")
    (pkg / "tools" / "__init__.py").write_text("")
    for stem, src in tools.items():
        (pkg / "tools" / f"{stem}.py").write_text(src, encoding="utf-8")
    return pkg


def _policy(tmp_path):
    p = tmp_path / "policy.txt"
    p.write_bytes(POLICY.encode("utf-8"))
    return p


def _load(tmp_path, domain="shop", **kw):
    return load_domain(domain, env_root=tmp_path / "envs",
                       policy_path=_policy(tmp_path), **kw)


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "envs"
    r.mkdir()
    return r


@pytest.fixture
def shop(tmp_path, root):
    _write_pkg(root, "shop", {"orders": ORDERS, "users": USERS}, MIN_TOOLS)
    return _load(tmp_path)


def _bare(root, domain="bare"):
    _write_pkg(root, domain, {"t": {"k": {"v": 1}}},
               {"a": _tool_src("A", "a_tool", {}, [], "        return 'ok'")})


# ---- B11 fresh_db ----

def test_ENV_79_fresh_db_equal_independent(shop):
    a = shop.fresh_db()
    b = shop.fresh_db()
    assert a == b
    assert a is not b
    assert a["orders"] is not b["orders"]
    assert a == shop.tables
    assert a is not shop.tables


def test_ENV_80_fresh_db_mutation_isolated(shop):
    a = shop.fresh_db()
    b = shop.fresh_db()
    a["orders"]["#A1"]["items"].append("z")
    a["users"].clear()
    assert shop.tables == {"orders": ORDERS, "users": USERS}
    assert shop.fresh_db() == {"orders": ORDERS, "users": USERS}
    assert b == {"orders": ORDERS, "users": USERS}


def test_ENV_81_fresh_db_key_order(shop):
    db = shop.fresh_db()
    assert list(db) == ["orders", "users"]
    assert list(db["orders"]) == ["#A2", "#A1"]
    assert list(db["users"]) == ["u_b", "u_a"]


def test_ENV_82_run_does_not_touch_start_data(shop):
    a = shop.fresh_db()
    shop.run_tool(a, "cancel_order_v2", {"order_id": "#A1"})
    assert "status" not in shop.fresh_db()["orders"]["#A1"]


# ---- B12 run_tool ----

def test_ENV_83_get_order_exact_text(shop):
    db = shop.fresh_db()
    assert shop.run_tool(db, "get_order_details", {"order_id": "#A2"}) == '{"id": "#A2", "total": 5}'


def test_ENV_84_cancel_in_place(shop):
    db = shop.fresh_db()
    assert shop.run_tool(db, "cancel_order_v2", {"order_id": "#A1"}) == "cancelled"
    assert db["orders"]["#A1"]["status"] == "cancelled"
    assert "status" not in shop.tables["orders"]["#A1"]


def test_ENV_85_file_stem_is_unknown(shop):
    db = shop.fresh_db()
    before = copy.deepcopy(db)
    assert shop.run_tool(db, "cancel_order", {"order_id": "#A1"}) == "Unknown action cancel_order"
    assert db == before


def test_ENV_86_unknown_name(shop):
    out = shop.run_tool(shop.fresh_db(), "nope", {})
    assert isinstance(out, str)
    assert out == "Unknown action nope"


def test_ENV_87_empty_name(shop):
    assert shop.run_tool(shop.fresh_db(), "", {}) == "Unknown action "


def test_ENV_88_respond_is_not_a_tool(shop):
    assert shop.run_tool(shop.fresh_db(), "respond", {"content": "hi"}) == "Unknown action respond"


def test_ENV_89_tool_exception(shop):
    assert shop.run_tool(shop.fresh_db(), "boom", {}) == "Error: kaput"


def test_ENV_90_missing_arg(shop):
    out = shop.run_tool(shop.fresh_db(), "get_order_details", {})
    assert isinstance(out, str)
    assert out.startswith("Error: ")
    assert "order_id" in out


def test_ENV_91_unknown_arg(shop):
    out = shop.run_tool(shop.fresh_db(), "get_order_details", {"order_id": "#A1", "extra": 1})
    assert isinstance(out, str)
    assert out.startswith("Error: ")


def test_ENV_92_non_string_passthrough(shop):
    out = shop.run_tool(shop.fresh_db(), "count_orders", {})
    assert out == 2
    assert isinstance(out, int)


def test_ENV_93_tool_own_error_text(shop):
    assert shop.run_tool(shop.fresh_db(), "get_order_details", {"order_id": "#NOPE"}) == "Error: order not found"


def test_ENV_94_unicode_echo(shop):
    assert shop.run_tool(shop.fresh_db(), "echo", {"text": "héllo ✈"}) == "héllo ✈"


def test_ENV_95_args_not_mutated(shop):
    args = {"order_id": "#A1"}
    before = copy.deepcopy(args)
    shop.run_tool(shop.fresh_db(), "get_order_details", args)
    assert args == before
    args2 = {"order_id": "#A1", "extra": 1}
    before2 = copy.deepcopy(args2)
    shop.run_tool(shop.fresh_db(), "get_order_details", args2)
    assert args2 == before2


def test_ENV_96_empty_exception_text(tmp_path, root):
    tools = dict(MIN_TOOLS)
    tools["empty_exc"] = _tool_src("EmptyExc", "empty_exc", {}, [], "        raise ValueError()")
    _write_pkg(root, "shop", {"orders": ORDERS, "users": USERS}, tools)
    r = _load(tmp_path)
    assert r.run_tool(r.fresh_db(), "empty_exc", {}) == "Error: "


def test_ENV_97_multiline_exception_text(tmp_path, root):
    tools = dict(MIN_TOOLS)
    tools["ml_exc"] = _tool_src("MlExc", "ml_exc", {}, [], "        raise Exception('a\\nb')")
    _write_pkg(root, "shop", {"orders": ORDERS, "users": USERS}, tools)
    r = _load(tmp_path)
    assert r.run_tool(r.fresh_db(), "ml_exc", {}) == "Error: a\nb"


def test_ENV_98_caller_made_db(shop):
    db = {"orders": {"#Z": {"id": "#Z", "total": 1}}}
    assert shop.run_tool(db, "get_order_details", {"order_id": "#Z"}) == '{"id": "#Z", "total": 1}'


def test_ENV_99_read_after_write(shop):
    db = shop.fresh_db()
    shop.run_tool(db, "cancel_order_v2", {"order_id": "#A1"})
    out = shop.run_tool(db, "get_order_details", {"order_id": "#A1"})
    assert out == '{"id": "#A1", "total": 7, "items": [{"sku": "x", "qty": 1}], "status": "cancelled"}'


def test_ENV_100_error_text_passthrough(shop):
    assert shop.run_tool(shop.fresh_db(), "echo", {"text": "Error: x"}) == "Error: x"


# ---- B13 prefixes ----

def test_ENV_101_unknown_prefix(shop):
    out = shop.run_tool(shop.fresh_db(), "nope", {})
    assert out.startswith("Unknown action")


def test_ENV_102_exception_prefix(shop):
    out = shop.run_tool(shop.fresh_db(), "boom", {})
    assert out.startswith("Error")


def test_ENV_103_success_no_prefix(shop):
    out = shop.run_tool(shop.fresh_db(), "get_order_details", {"order_id": "#A2"})
    assert out == '{"id": "#A2", "total": 5}'
    assert not out.startswith(("Error", "Unknown action"))


# ---- B14 determinism, frozen ----

def test_ENV_104_deterministic(tmp_path, root):
    _write_pkg(root, "shop", {"orders": ORDERS, "users": USERS}, MIN_TOOLS)
    r1 = _load(tmp_path)
    r2 = _load(tmp_path)
    assert r1.tables == r2.tables
    assert r1.tool_schemas == r2.tool_schemas
    assert r1.policy_text == r2.policy_text
    assert list(r1.tables) == list(r2.tables)
    for k in r1.tables:
        assert list(r1.tables[k]) == list(r2.tables[k])


def test_ENV_106_frozen(shop):
    with pytest.raises(dataclasses.FrozenInstanceError):
        shop.domain = "x"


# ---- B15 domain names ----

def test_ENV_107_capital_domain(tmp_path, root):
    _bare(root, "Airline")
    with pytest.raises(EnvLoadError):
        _load(tmp_path, "Airline")


@pytest.mark.parametrize("bad", ["../shop", "a/b", "a\\b", "..", ".", ""])
def test_ENV_108_path_like_domain(tmp_path, root, bad):
    _bare(root, "shop")
    with pytest.raises(EnvLoadError):
        _load(tmp_path, bad)


@pytest.mark.parametrize("bad", ["1shop", "_shop", "shop-x", "shop x", "shöp"])
def test_ENV_109_bad_charset_domain(tmp_path, root, bad):
    try:
        _bare(root, bad)
    except OSError:
        pass
    with pytest.raises(EnvLoadError):
        _load(tmp_path, bad)


@pytest.mark.parametrize("good", ["a", "a1", "a_b_9"])
def test_ENV_110_good_domain(tmp_path, root, good):
    _bare(root, good)
    r = _load(tmp_path, good)
    assert r.domain == good
    assert r.has_package is True


def test_ENV_111_no_path_escape(tmp_path, root):
    _bare(tmp_path, "outside")
    assert (tmp_path / "outside" / "data" / "t.json").is_file()
    with pytest.raises(EnvLoadError):
        _load(tmp_path, "../outside")


def test_ENV_112_bad_domain_and_missing_policy(tmp_path, root):
    with pytest.raises(EnvLoadError):
        load_domain("Bad-Domain", env_root=root, policy_path=tmp_path / "missing.txt")


# ---- B7 error class / message ----

def test_ENV_113_error_names_path(tmp_path, root):
    pkg = _write_pkg(root, "bare", {"t": {"k": {"v": 1}}},
                     {"a": _tool_src("A", "a_tool", {}, [], "        return 'ok'")})
    (pkg / "data" / "bad.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(EnvLoadError) as ei:
        _load(tmp_path, "bare")
    assert str(root / "bare" / "data" / "bad.json") in str(ei.value)


def test_ENV_114_error_class(tmp_path, root):
    assert issubclass(EnvLoadError, Exception)
    assert not issubclass(EnvLoadError, OSError)
    assert not issubclass(EnvLoadError, FileNotFoundError)
    with pytest.raises(EnvLoadError) as ei:
        _load(tmp_path, "Bad-Domain")
    assert not isinstance(ei.value, OSError)


def test_ENV_115_run_tool_after_failure(shop):
    db = shop.fresh_db()
    assert shop.run_tool(db, "boom", {}) == "Error: kaput"
    assert shop.run_tool(db, "get_order_details", {"order_id": "#A2"}) == '{"id": "#A2", "total": 5}'


def test_ENV_118_unknown_action_text_passthrough(shop):
    assert shop.run_tool(shop.fresh_db(), "echo", {"text": "Unknown action y"}) == "Unknown action y"

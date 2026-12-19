"""envload cases ENV-32..78 (slice b): B7 errors, B8 tables, B9 tools, B10 stubs."""
from __future__ import annotations

import json
import os
import socket
import sys
import types
from pathlib import Path

import pytest

from v5.envload import DomainInputs, EnvLoadError, load_domain

POLICY = "# Policy\n"


def ok_info(name: str) -> dict:
    return {"type": "function", "function": {"name": name, "description": "d",
            "parameters": {"type": "object", "properties": {}, "required": []}}}


def tool_src(name: str, cls: str) -> str:
    return (
        "from tau_bench.envs.tool import Tool\n\n"
        f"class {cls}(Tool):\n"
        "    @staticmethod\n"
        "    def invoke(data):\n"
        "        return 'ok'\n\n"
        "    @staticmethod\n"
        "    def get_info():\n"
        f"        return {ok_info(name)!r}\n"
    )


def tool_src_info(info_expr: str, cls: str = "A") -> str:
    return (
        "from tau_bench.envs.tool import Tool\n\n"
        f"class {cls}(Tool):\n"
        "    @staticmethod\n"
        "    def invoke(data):\n"
        "        return 'ok'\n\n"
        "    @staticmethod\n"
        "    def get_info():\n"
        f"        return {info_expr}\n"
    )


@pytest.fixture
def env(tmp_path):
    root = tmp_path / "envs"
    root.mkdir()
    pol = tmp_path / "policy.txt"
    pol.write_bytes(POLICY.encode("utf-8"))
    return root, pol


def make_bare(root: Path, name: str = "bare") -> Path:
    pkg = root / name
    (pkg / "data").mkdir(parents=True)
    (pkg / "tools").mkdir()
    (pkg / "data" / "t.json").write_text(json.dumps({"k": {"v": 1}}), encoding="utf-8")
    (pkg / "tools" / "a.py").write_text(tool_src("a_tool", "A"), encoding="utf-8")
    return pkg


def make_min(root: Path, name: str = "shop") -> Path:
    pkg = root / name
    (pkg / "data").mkdir(parents=True)
    (pkg / "tools").mkdir()
    # created in non-sorted order on purpose
    (pkg / "data" / "users.json").write_text(
        '{"u_b": {"name": "Bo", "orders": ["#A2"]}, "u_a": {"name": "Al", "orders": []}}',
        encoding="utf-8")
    (pkg / "data" / "orders.json").write_text(
        '{"#A2": {"id": "#A2", "total": 5}, "#A1": {"id": "#A1", "total": 7, "items": [{"sku": "x", "qty": 1}]}}',
        encoding="utf-8")
    (pkg / "tools" / "__init__.py").write_text("", encoding="utf-8")

    def w(stem, cls, name_, params, body):
        src = (
            "from typing import Any, Dict\n"
            "from tau_bench.envs.tool import Tool\n\n"
            f"class {cls}(Tool):\n"
            "    @staticmethod\n"
            f"    def invoke(data{params[0]}):\n"
            f"{body}\n\n"
            "    @staticmethod\n"
            "    def get_info():\n"
            f"        return {ok_info(name_)!r}\n"
        )
        (pkg / "tools" / f"{stem}.py").write_text(src, encoding="utf-8")

    w("get_order", "GetOrderDetails", "get_order_details", (", order_id",),
      "        import json\n        o = data['orders']\n"
      "        if order_id not in o:\n            return 'Error: order not found'\n"
      "        return json.dumps(o[order_id])")
    w("cancel_order", "CancelOrder", "cancel_order_v2", (", order_id",),
      "        if order_id not in data['orders']:\n            return 'Error: order not found'\n"
      "        data['orders'][order_id]['status'] = 'cancelled'\n        return 'cancelled'")
    w("count_orders", "CountOrders", "count_orders", ("",), "        return len(data['orders'])")
    w("boom", "Boom", "boom", ("",), "        raise ValueError('kaput')")
    w("unknown_prefix", "Echo", "echo", (", text",), "        return text")
    return pkg


def load(env, domain="bare"):
    root, pol = env
    return load_domain(domain, env_root=root, policy_path=pol)


def write_tool(pkg: Path, fname: str, src: str) -> None:
    (pkg / "tools" / fname).write_text(src, encoding="utf-8")


# ---------------- B7: data errors ----------------

def test_ENV_32_data_dir_missing(env):
    pkg = make_bare(env[0])
    (pkg / "data" / "t.json").unlink()
    (pkg / "data").rmdir()
    with pytest.raises(EnvLoadError) as ei:
        load(env)
    assert str(pkg / "data") in str(ei.value)


def test_ENV_33_data_dir_empty(env):
    pkg = make_bare(env[0])
    (pkg / "data" / "t.json").unlink()
    with pytest.raises(EnvLoadError) as ei:
        load(env)
    assert str(pkg / "data") in str(ei.value)


def test_ENV_34_data_only_readme(env):
    pkg = make_bare(env[0])
    (pkg / "data" / "t.json").unlink()
    (pkg / "data" / "readme.txt").write_text("hi", encoding="utf-8")
    with pytest.raises(EnvLoadError):
        load(env)


def test_ENV_35_invalid_json(env):
    pkg = make_bare(env[0])
    (pkg / "data" / "bad.json").write_text('{"k": ', encoding="utf-8")
    with pytest.raises(EnvLoadError, match="bad.json"):
        load(env)


def test_ENV_36_top_level_list(env):
    pkg = make_bare(env[0])
    (pkg / "data" / "list.json").write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(EnvLoadError, match="list.json"):
        load(env)


@pytest.mark.parametrize("text", ['"text"', "null", "3"])
def test_ENV_37_top_level_scalar(env, text):
    pkg = make_bare(env[0])
    (pkg / "data" / "s.json").write_text(text, encoding="utf-8")
    with pytest.raises(EnvLoadError, match="s.json"):
        load(env)


def test_ENV_38_zero_byte_json(env):
    pkg = make_bare(env[0])
    (pkg / "data" / "empty.json").write_bytes(b"")
    with pytest.raises(EnvLoadError, match="empty.json"):
        load(env)


def test_ENV_39_empty_object_table(env):
    pkg = make_bare(env[0])
    (pkg / "data" / "e.json").write_text("{}", encoding="utf-8")
    r = load(env)
    assert r.tables["e"] == {}


# ---------------- B7: tools errors ----------------

def test_ENV_40_tools_dir_missing(env):
    pkg = make_bare(env[0])
    (pkg / "tools" / "a.py").unlink()
    (pkg / "tools").rmdir()
    with pytest.raises(EnvLoadError) as ei:
        load(env)
    assert str(pkg / "tools") in str(ei.value)


def test_ENV_41_tools_only_init(env):
    pkg = make_bare(env[0])
    (pkg / "tools" / "a.py").unlink()
    (pkg / "tools" / "__init__.py").write_text("", encoding="utf-8")
    with pytest.raises(EnvLoadError):
        load(env)


def test_ENV_42_tools_empty(env):
    pkg = make_bare(env[0])
    (pkg / "tools" / "a.py").unlink()
    with pytest.raises(EnvLoadError):
        load(env)


def test_ENV_43_tool_raises_on_load(env):
    pkg = make_bare(env[0])
    write_tool(pkg, "bad.py", 'raise RuntimeError("load fail")\n')
    with pytest.raises(EnvLoadError, match="bad.py"):
        load(env)


def test_ENV_44_tool_syntax_error(env):
    pkg = make_bare(env[0])
    write_tool(pkg, "syn.py", "def (:\n")
    with pytest.raises(EnvLoadError, match="syn.py"):
        load(env)


def test_ENV_45_get_info_no_function_key(env):
    pkg = make_bare(env[0])
    write_tool(pkg, "a.py", tool_src_info('{"type": "function"}'))
    with pytest.raises(EnvLoadError, match="a.py"):
        load(env)


def test_ENV_46_get_info_wrong_type(env):
    pkg = make_bare(env[0])
    info = ok_info("a_tool")
    info["type"] = "other"
    write_tool(pkg, "a.py", tool_src_info(repr(info)))
    with pytest.raises(EnvLoadError):
        load(env)


@pytest.mark.parametrize("missing", ["description", "parameters", "name"])
def test_ENV_47_48_49_get_info_missing_field(env, missing):
    # ENV-47 description, ENV-48 parameters, ENV-49 name
    pkg = make_bare(env[0])
    info = ok_info("a_tool")
    del info["function"][missing]
    write_tool(pkg, "a.py", tool_src_info(repr(info)))
    with pytest.raises(EnvLoadError):
        load(env)


def test_ENV_50_get_info_returns_list(env):
    pkg = make_bare(env[0])
    write_tool(pkg, "a.py", tool_src_info("[1, 2]"))
    with pytest.raises(EnvLoadError):
        load(env)


def test_ENV_51_get_info_raises(env):
    pkg = make_bare(env[0])
    write_tool(pkg, "a.py", tool_src_info('(_ for _ in ()).throw(KeyError("x"))'))
    with pytest.raises(EnvLoadError, match="a.py"):
        load(env)


def test_ENV_52_duplicate_tool_name(env):
    pkg = make_bare(env[0])
    write_tool(pkg, "a.py", tool_src("same", "A"))
    write_tool(pkg, "b.py", tool_src("same", "B"))
    with pytest.raises(EnvLoadError):
        load(env)


def test_ENV_53_extra_keys_kept(env):
    pkg = make_bare(env[0])
    info = ok_info("a_tool")
    info["function"]["strict"] = True
    write_tool(pkg, "a.py", tool_src_info(repr(info)))
    r = load(env)
    assert r.tool_schemas[0] == info


# ---------------- B8: tables ----------------

def test_ENV_54_table_order_sorted(env):
    make_min(env[0], "shop")
    r = load(env, "shop")
    assert list(r.tables) == ["orders", "users"]


def test_ENV_55_record_order_is_file_order(env):
    make_min(env[0], "shop")
    r = load(env, "shop")
    assert list(r.tables["orders"]) == ["#A2", "#A1"]
    assert list(r.tables["users"]) == ["u_b", "u_a"]


def test_ENV_56_values_as_parsed(env):
    make_min(env[0], "shop")
    r = load(env, "shop")
    rec = r.tables["orders"]["#A1"]
    assert rec == {"id": "#A1", "total": 7, "items": [{"sku": "x", "qty": 1}]}
    assert type(rec["total"]) is int
    assert isinstance(rec["items"], list)


def test_ENV_58_only_top_level_json(env):
    pkg = make_bare(env[0])
    (pkg / "data" / "sub").mkdir()
    (pkg / "data" / "sub" / "inner.json").write_text('{"a": {}}', encoding="utf-8")
    (pkg / "data" / "y.json.bak").write_text('{"a": {}}', encoding="utf-8")
    r = load(env)
    assert set(r.tables) == {"t"}


def test_ENV_59_unicode_key_kept(env):
    pkg = make_bare(env[0])
    (pkg / "data" / "u.json").write_text(
        json.dumps({"clé_ü": {"nom": "é"}}, ensure_ascii=False), encoding="utf-8")
    r = load(env)
    assert r.tables["u"] == {"clé_ü": {"nom": "é"}}


# ---------------- B9: tool schemas ----------------

def test_ENV_61_names_sorted_by_stem(env):
    make_min(env[0], "shop")
    r = load(env, "shop")
    assert [s["function"]["name"] for s in r.tool_schemas] == [
        "boom", "cancel_order_v2", "count_orders", "get_order_details", "echo"]


def test_ENV_62_schema_exact(env):
    make_min(env[0], "shop")
    r = load(env, "shop")
    assert r.tool_schemas[3] == ok_info("get_order_details")


def test_ENV_63_zero_tool_classes(env):
    pkg = make_bare(env[0])
    write_tool(pkg, "helper.py", "def f():\n    return 1\n")
    with pytest.raises(EnvLoadError, match="helper.py"):
        load(env)


def test_ENV_64_two_tool_classes(env):
    pkg = make_bare(env[0])
    src = tool_src("one", "One") + "\n" + tool_src("two", "Two").split("\n\n", 1)[1]
    write_tool(pkg, "two.py", src)
    with pytest.raises(EnvLoadError, match="two.py"):
        load(env)


def test_ENV_65_helper_class_ignored(env):
    pkg = make_bare(env[0])
    write_tool(pkg, "a.py", tool_src("a_tool", "A") + "\n\nclass Helper:\n    x = 1\n")
    r = load(env)
    assert [s["function"]["name"] for s in r.tool_schemas] == ["a_tool"]


def test_ENV_66_get_info_without_invoke(env):
    pkg = make_bare(env[0])
    src = (
        "from tau_bench.envs.tool import Tool\n\n"
        "class A(Tool):\n"
        "    @staticmethod\n"
        "    def get_info():\n"
        f"        return {ok_info('a_tool')!r}\n"
    )
    write_tool(pkg, "a.py", src)
    with pytest.raises(EnvLoadError):
        load(env)


def test_ENV_67_no_respond_tool(env):
    make_min(env[0], "shop")
    r = load(env, "shop")
    assert "respond" not in [s["function"]["name"] for s in r.tool_schemas]


def test_ENV_69_subdir_tools_ignored(env):
    pkg = make_bare(env[0])
    (pkg / "tools" / "sub").mkdir()
    (pkg / "tools" / "sub" / "t.py").write_text(tool_src("deep", "Deep"), encoding="utf-8")
    r = load(env)
    assert [s["function"]["name"] for s in r.tool_schemas] == ["a_tool"]


# ---------------- B10: stubs and sys.modules ----------------

TAU_KEYS = ("tau_bench", "tau_bench.envs", "tau_bench.envs.tool")


def _clear_tau(monkeypatch):
    for k in TAU_KEYS:
        monkeypatch.delitem(sys.modules, k, raising=False)


def test_ENV_70_no_tau_bench_left(env, monkeypatch):
    make_min(env[0], "shop")
    _clear_tau(monkeypatch)
    load(env, "shop")
    for k in TAU_KEYS:
        assert k not in sys.modules


def test_ENV_71_sentinels_restored(env, monkeypatch):
    make_min(env[0], "shop")
    s1 = types.ModuleType("tau_bench")
    s2 = types.ModuleType("tau_bench.envs.tool")
    monkeypatch.setitem(sys.modules, "tau_bench", s1)
    monkeypatch.setitem(sys.modules, "tau_bench.envs.tool", s2)
    monkeypatch.delitem(sys.modules, "tau_bench.envs", raising=False)
    load(env, "shop")
    assert sys.modules["tau_bench"] is s1
    assert sys.modules["tau_bench.envs.tool"] is s2


def test_ENV_72_litellm_not_imported(env, monkeypatch):
    make_min(env[0], "shop")
    monkeypatch.delitem(sys.modules, "litellm", raising=False)
    _clear_tau(monkeypatch)
    load(env, "shop")
    assert "litellm" not in sys.modules


def test_ENV_73_other_tau_import_fails(env, monkeypatch):
    pkg = make_bare(env[0])
    _clear_tau(monkeypatch)
    write_tool(pkg, "a.py", "from tau_bench.envs.other import X\n" + tool_src("a_tool", "A"))
    with pytest.raises(EnvLoadError, match="a.py"):
        load(env)


def test_ENV_74_import_tau_types_fails(env, monkeypatch):
    pkg = make_bare(env[0])
    _clear_tau(monkeypatch)
    write_tool(pkg, "a.py", "import tau_bench.types\n" + tool_src("a_tool", "A"))
    with pytest.raises(EnvLoadError):
        load(env)


def test_ENV_76_sentinel_restored_after_failure(env, monkeypatch):
    pkg = make_bare(env[0])
    write_tool(pkg, "bad.py", 'raise RuntimeError("load fail")\n')
    s1 = types.ModuleType("tau_bench")
    monkeypatch.setitem(sys.modules, "tau_bench", s1)
    with pytest.raises(EnvLoadError):
        load(env)
    assert sys.modules["tau_bench"] is s1


def test_ENV_77_no_socket_no_env_change(env, monkeypatch):
    make_min(env[0], "shop")

    def boom(*a, **k):
        raise AssertionError("socket used")

    monkeypatch.setattr(socket, "socket", boom)
    before = dict(os.environ)
    load(env, "shop")
    assert dict(os.environ) == before


def test_ENV_78_stub_tool_base_works(env, monkeypatch):
    make_bare(env[0])
    _clear_tau(monkeypatch)
    r = load(env)
    assert isinstance(r, DomainInputs)
    assert [s["function"]["name"] for s in r.tool_schemas] == ["a_tool"]

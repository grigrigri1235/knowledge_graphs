"""Tests for envload, cases ENV-1..31 (slice a)."""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from v5.envload import DomainInputs, EnvLoadError, load_domain

POLICY_TEXT = ("# Airline Agent Policy\r\n\r\nThe current time is 2024-05-15 15:00:00 EST.\n"
               "  Café — naïve ✈  \n\n")

OK_INFO = ('{"type": "function", "function": {"name": "%s", "description": "d", '
           '"parameters": {"type": "object", "properties": {}, "required": []}}}')


def tool_src(name, cls):
    return ("from tau_bench.envs.tool import Tool\n\n"
            f"class {cls}(Tool):\n"
            "    @staticmethod\n"
            "    def invoke(data):\n"
            "        return 'ok'\n\n"
            "    @staticmethod\n"
            "    def get_info():\n"
            f"        return {OK_INFO % name}\n")


GET_ORDER = '''from typing import Any, Dict
from tau_bench.envs.tool import Tool

class GetOrderDetails(Tool):
    @staticmethod
    def invoke(data: Dict[str, Any], order_id: str) -> str:
        import json
        orders = data["orders"]
        if order_id not in orders:
            return "Error: order not found"
        return json.dumps(orders[order_id])

    @staticmethod
    def get_info() -> Dict[str, Any]:
        return {"type": "function", "function": {"name": "get_order_details", "description": "Get an order.", "parameters": {"type": "object", "properties": {"order_id": {"type": "string", "description": "The id, such as '#A1'."}}, "required": ["order_id"]}}}
'''

CANCEL = '''from typing import Any, Dict
from tau_bench.envs.tool import Tool

class CancelOrder(Tool):
    @staticmethod
    def invoke(data: Dict[str, Any], order_id: str) -> str:
        if order_id not in data["orders"]:
            return "Error: order not found"
        data["orders"][order_id]["status"] = "cancelled"
        return "cancelled"

    @staticmethod
    def get_info() -> Dict[str, Any]:
        return {"type": "function", "function": {"name": "cancel_order_v2", "description": "Cancel an order.", "parameters": {"type": "object", "properties": {"order_id": {"type": "string", "description": "The id."}}, "required": ["order_id"]}}}
'''

COUNT = '''from typing import Any, Dict
from tau_bench.envs.tool import Tool

class CountOrders(Tool):
    @staticmethod
    def invoke(data: Dict[str, Any]):
        return len(data["orders"])

    @staticmethod
    def get_info() -> Dict[str, Any]:
        return {"type": "function", "function": {"name": "count_orders", "description": "Count orders.", "parameters": {"type": "object", "properties": {}, "required": []}}}
'''

BOOM = '''from typing import Any, Dict
from tau_bench.envs.tool import Tool

class Boom(Tool):
    @staticmethod
    def invoke(data: Dict[str, Any]):
        raise ValueError("kaput")

    @staticmethod
    def get_info() -> Dict[str, Any]:
        return {"type": "function", "function": {"name": "boom", "description": "Boom.", "parameters": {}}}
'''

ECHO = '''from typing import Any, Dict
from tau_bench.envs.tool import Tool

class Echo(Tool):
    @staticmethod
    def invoke(data: Dict[str, Any], text: str):
        return text

    @staticmethod
    def get_info() -> Dict[str, Any]:
        return {"type": "function", "function": {"name": "echo", "description": "Echo.", "parameters": {"type": "object", "properties": {"text": {"type": "string", "description": "t"}}, "required": ["text"]}}}
'''

ORDERS_JSON = '{"#A2": {"id": "#A2", "total": 5}, "#A1": {"id": "#A1", "total": 7, "items": [{"sku": "x", "qty": 1}]}}'
USERS_JSON = '{"u_b": {"name": "Bo", "orders": ["#A2"]}, "u_a": {"name": "Al", "orders": []}}'


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build_min(root: Path, name="shop"):
    pkg = root / name
    write(pkg / "data" / "users.json", USERS_JSON)
    write(pkg / "data" / "orders.json", ORDERS_JSON)
    write(pkg / "tools" / "__init__.py", "")
    write(pkg / "tools" / "get_order.py", GET_ORDER)
    write(pkg / "tools" / "cancel_order.py", CANCEL)
    write(pkg / "tools" / "count_orders.py", COUNT)
    write(pkg / "tools" / "boom.py", BOOM)
    write(pkg / "tools" / "unknown_prefix.py", ECHO)
    return pkg


def build_bare(root: Path, name="bare"):
    pkg = root / name
    write(pkg / "data" / "t.json", '{"k": {"v": 1}}')
    write(pkg / "tools" / "a.py", tool_src("a_tool", "A"))
    return pkg


def write_policy(tmp_path, text=POLICY_TEXT):
    p = tmp_path / "policy.txt"
    p.write_bytes(text.encode("utf-8"))
    return p


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "envs"
    r.mkdir()
    return r


@pytest.fixture
def pol(tmp_path):
    return write_policy(tmp_path)


def find_repo():
    for a in Path(__file__).resolve().parents:
        if (a / "predicate_correctness/data/policies/airline_wiki.txt").is_file():
            return a
    raise RuntimeError("repo root not found")


def test_ENV_1_basic_load(root, pol):
    build_min(root)
    r = load_domain("shop", env_root=root, policy_path=pol)
    assert isinstance(r, DomainInputs)
    assert r.domain == "shop"
    assert r.has_package is True
    assert r.policy_text
    assert r.tables
    assert r.tool_schemas


def test_ENV_2_two_domains(root, pol):
    build_bare(root, "bare")
    build_bare(root, "shop2")
    r1 = load_domain("bare", env_root=root, policy_path=pol)
    r2 = load_domain("shop2", env_root=root, policy_path=pol)
    assert r1.domain == "bare"
    assert r2.domain == "shop2"
    assert r1.tables == {"t": {"k": {"v": 1}}}
    assert r2.tables == {"t": {"k": {"v": 1}}}


def test_ENV_3_stray_files_ignored(root, pol):
    pkg = build_min(root)
    write(pkg / "notes.txt", "{{not json")
    write(root / "other" / "data" / "x.json", "{{{ invalid")
    r = load_domain("shop", env_root=root, policy_path=pol)
    assert set(r.tables) == {"orders", "users"}


def test_ENV_4_public_fields(root, pol):
    build_min(root)
    r = load_domain("shop", env_root=root, policy_path=pol)
    names = {f.name for f in dataclasses.fields(DomainInputs) if not f.name.startswith("_")}
    assert names == {"domain", "policy_text", "has_package", "tables", "tool_schemas"}
    assert isinstance(r, DomainInputs)


def test_ENV_5_no_cwd_or_env_dependence(root, pol, tmp_path, monkeypatch):
    build_min(root)
    empty = tmp_path / "emptycwd"
    empty.mkdir()
    monkeypatch.chdir(empty)
    monkeypatch.delenv("TAU_BENCH_DIR", raising=False)
    r = load_domain("shop", env_root=root, policy_path=pol)
    assert r.has_package is True
    assert set(r.tables) == {"orders", "users"}


def test_ENV_6_policy_unchanged(root, pol):
    build_bare(root)
    r = load_domain("bare", env_root=root, policy_path=pol)
    assert r.policy_text == POLICY_TEXT


def test_ENV_7_empty_policy(root, tmp_path):
    build_bare(root)
    p = write_policy(tmp_path, "")
    r = load_domain("bare", env_root=root, policy_path=p)
    assert r.policy_text == ""


def test_ENV_8_policy_missing(root, tmp_path):
    build_bare(root)
    with pytest.raises(EnvLoadError):
        load_domain("bare", env_root=root, policy_path=tmp_path / "nope.txt")


def test_ENV_9_policy_is_dir(root, tmp_path):
    build_bare(root)
    d = tmp_path / "pdir"
    d.mkdir()
    with pytest.raises(EnvLoadError):
        load_domain("bare", env_root=root, policy_path=d)


def test_ENV_10_policy_not_utf8(root, tmp_path):
    build_bare(root)
    p = tmp_path / "policy.txt"
    p.write_bytes(b"\xff\xfe\x00bad")
    with pytest.raises(EnvLoadError):
        load_domain("bare", env_root=root, policy_path=p)


def test_ENV_11_no_trailing_newline(root, tmp_path):
    build_bare(root)
    p = write_policy(tmp_path, "abc")
    assert load_domain("bare", env_root=root, policy_path=p).policy_text == "abc"


def test_ENV_12_default_policy_path(root, monkeypatch):
    repo = find_repo()
    monkeypatch.chdir(repo)
    build_bare(root, "airline")
    r = load_domain("airline", env_root=root, policy_path=None)
    expected = (repo / "predicate_correctness/data/policies/airline_wiki.txt").open(
        encoding="utf-8", newline="").read()
    assert r.policy_text == expected
    assert r.policy_text.startswith("# Airline Agent Policy")


def test_ENV_13_default_policy_missing(root, monkeypatch):
    monkeypatch.chdir(find_repo())
    build_bare(root, "nodefault")
    with pytest.raises(EnvLoadError):
        load_domain("nodefault", env_root=root, policy_path=None)


def test_ENV_14_env_root_none_no_var(pol, monkeypatch):
    monkeypatch.delenv("TAU_BENCH_DIR", raising=False)
    with pytest.raises(EnvLoadError, match="TAU_BENCH_DIR not set"):
        load_domain("shop", env_root=None, policy_path=pol)


def test_ENV_15_env_var_root(root, pol, monkeypatch):
    build_min(root)
    monkeypatch.setenv("TAU_BENCH_DIR", str(root))
    r = load_domain("shop", env_root=None, policy_path=pol)
    assert r.has_package is True
    assert list(r.tables) == ["orders", "users"]
    assert r.policy_text == POLICY_TEXT
    assert [s["function"]["name"] for s in r.tool_schemas] == [
        "boom", "cancel_order_v2", "count_orders", "get_order_details", "echo"]


def test_ENV_16_argument_beats_env_var(tmp_path, pol, monkeypatch):
    a = tmp_path / "root_a"
    b = tmp_path / "root_b"
    build_min(a)
    build_min(b)
    write(b / "shop" / "data" / "orders.json", '{"#Z9": {"id": "#Z9"}}')
    monkeypatch.setenv("TAU_BENCH_DIR", str(b))
    r = load_domain("shop", env_root=a, policy_path=pol)
    assert list(r.tables["orders"]) == ["#A2", "#A1"]


def test_ENV_17_env_root_missing(tmp_path, pol):
    with pytest.raises(EnvLoadError):
        load_domain("shop", env_root=tmp_path / "missing", policy_path=pol)


def test_ENV_18_env_root_is_file(tmp_path, pol):
    f = tmp_path / "afile"
    f.write_text("x")
    with pytest.raises(EnvLoadError):
        load_domain("shop", env_root=f, policy_path=pol)


def test_ENV_19_env_var_not_dir(tmp_path, pol, monkeypatch):
    f = tmp_path / "afile"
    f.write_text("x")
    monkeypatch.setenv("TAU_BENCH_DIR", str(f))
    with pytest.raises(EnvLoadError):
        load_domain("shop", env_root=None, policy_path=pol)


def test_ENV_21_no_package(root, pol):
    r = load_domain("ghost", env_root=root, policy_path=pol)
    assert r.has_package is False
    assert r.tables == {}
    assert r.tool_schemas == []
    assert r.policy_text == POLICY_TEXT
    assert r.domain == "ghost"


def test_ENV_22_no_package_fresh_db(root, pol):
    r = load_domain("ghost", env_root=root, policy_path=pol)
    assert r.fresh_db() == {}


def test_ENV_23_no_package_policy_missing(root, tmp_path):
    with pytest.raises(EnvLoadError):
        load_domain("ghost", env_root=root, policy_path=tmp_path / "nope.txt")


def test_ENV_24_no_package_run_tool(root, pol):
    r = load_domain("ghost", env_root=root, policy_path=pol)
    assert r.run_tool({}, "anything", {}) == "Unknown action anything"


def test_ENV_25_prefix_sibling_not_package(root, pol):
    build_min(root, "shop")
    r = load_domain("shopx", env_root=root, policy_path=pol)
    assert r.has_package is False


def test_ENV_26_longer_sibling_not_package(root, pol):
    build_min(root, "shopx")
    r = load_domain("shop", env_root=root, policy_path=pol)
    assert r.has_package is False
    assert r.tables == {}


def test_ENV_27_package_is_file(root, pol):
    (root / "shop").write_text("not a dir")
    with pytest.raises(EnvLoadError, match="shop"):
        load_domain("shop", env_root=root, policy_path=pol)


def test_ENV_28_package_empty_dir(root, pol):
    (root / "shop").mkdir()
    with pytest.raises(EnvLoadError):
        load_domain("shop", env_root=root, policy_path=pol)


def test_ENV_29_tools_dir_missing(root, pol):
    write(root / "shop" / "data" / "t.json", '{"k": {"v": 1}}')
    with pytest.raises(EnvLoadError):
        load_domain("shop", env_root=root, policy_path=pol)


def test_ENV_30_tool_import_error(root, pol):
    pkg = build_bare(root, "shop")
    write(pkg / "tools" / "bad.py", "import nonexistent_pkg_zz\n" + tool_src("bad_tool", "Bad"))
    with pytest.raises(EnvLoadError):
        load_domain("shop", env_root=root, policy_path=pol)


def test_ENV_31_symlink_package(tmp_path, root, pol):
    real = tmp_path / "real_envs"
    real.mkdir()
    build_min(real, "shop_real")
    (root / "shop").symlink_to(real / "shop_real", target_is_directory=True)
    r = load_domain("shop", env_root=root, policy_path=pol)
    assert r.has_package is True
    assert set(r.tables) == {"orders", "users"}

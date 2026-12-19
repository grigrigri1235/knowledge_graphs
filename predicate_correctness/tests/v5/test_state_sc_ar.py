"""Session C blind test (XG): arg keyed by Arg.path in state events and stage2 log_event."""
import pytest
from g2_fakes import call_arg, compile_lib, lib_o, log_event, patch_g1, rule
from test_state_c import FakeO, call, view

from v5.ontology import Arg, Tool


def test_event_args_keyed_by_path():
    t = Tool(name="get_res", writes=False, kind="read", args=[Arg("a.b", "string")], original="getRes")
    ev = view([call(1, "getRes", args={"a": {"b": 5}})], o=FakeO(tools=[t])).events()[0]
    assert ev["args"] == {"a.b": 5}


def test_stage2_log_event_arg_is_path(monkeypatch):
    patch_g1(monkeypatch)
    o = lib_o()
    tool = next(t for t in o.tools if t.name == "renew_loan")
    tool.args.append(Arg("loan.id", "string"))
    o.items.append(call_arg("renew_loan", "loan.id"))
    ev = log_event("renew_loan", "loan.id")
    ev.name = "renewed_by_id"
    o.items.append(ev)
    c = compile_lib([rule("C2.r1", "renew_loan", "renewed_by_id", ["S5"])], o=o)
    a = c.facts["facts"]["renewed_by_id"]["parts"]["a"]
    assert a["log_event"]["arg"] == "loan.id"

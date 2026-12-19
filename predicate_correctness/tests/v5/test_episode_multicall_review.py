"""Session C part 3, review A3 (review_A3_multicall.md), findings F1 and F2. Lead decisions 2026-12-19.

F1 bad args: a call whose arguments are not valid JSON does not run. Its reply says the arguments are
invalid. Calls after it get "not run: call k was blocked" (as D1). Calls before it stay ran. No crash.
F2 cap per message (replaces D3 per call): a message with at least one blocked call adds 1 to the
consecutive-block count. A message with no blocked call resets it to 0. When the count has reached
`cap`, the next blocked call runs anyway (the existing override).

Seam: `run_episode` only. Fakes come from test_episode_multicall.py (fake tau env, scripted agent,
real v5 Guard behind `online_guard`). Rule in force: `pay` is blocked when R1 is already paid.
"""
from __future__ import annotations

import pytest
from test_episode_multicall import (  # noqa: F401  (`episode` is a fixture)
    FakeAgent, FakeEnv, asst, build_online, call, episode, replies,
)


def run(episode, monkeypatch, tmp_path, script, *, paid=False, cap=3, max_steps=30):
    env = FakeEnv(paid=paid)
    og = build_online(monkeypatch, tmp_path, env)
    try:
        out = episode.run_episode(env, FakeAgent(script), [], "wiki", og, 0, max_num_steps=max_steps, cap=cap)
    except Exception as e:  # the finding is the crash itself
        pytest.fail(f"run_episode crashed after env steps {env.steps}: {e!r}")
    return env, out


def raw_call(i, name, arguments):
    """A tool call whose `arguments` string is given as is (may be broken JSON)."""
    return {"id": f"id{i}", "type": "function", "function": {"name": name, "arguments": arguments}}


BAD = "{bad"
CUT_OFF = '{"reservation_id": "R1"'  # valid start, never closed


def says_invalid_args(text):
    low = text.lower()
    return "invalid" in low and "argument" in low


# ================= F1: arguments that are not valid JSON
def mid_list(bad=BAD):
    """[lookup ok, pay with bad args, lookup ok]."""
    return asst(call(1, "lookup", x=1), raw_call(2, "pay", bad), call(3, "lookup", x=3))


@pytest.mark.parametrize("bad", [BAD, CUT_OFF], ids=["garbage", "cut_off"])
def test_F1_mid_list_no_crash_earlier_call_stays_ran(episode, monkeypatch, tmp_path, bad):
    env, out = run(episode, monkeypatch, tmp_path, [mid_list(bad)])
    assert env.tool_steps == ["lookup"]  # call 1 ran, calls 2 and 3 did not
    assert replies(out["messages"], "id1")[0]["content"] == "info"
    assert env.data["reservations"]["R1"]["paid"] is False
    assert out["done"] is True  # the episode went on to the agent's "bye"


@pytest.mark.parametrize("bad", [BAD, CUT_OFF], ids=["garbage", "cut_off"])
def test_F1_bad_call_reply_says_arguments_invalid(episode, monkeypatch, tmp_path, bad):
    env, out = run(episode, monkeypatch, tmp_path, [mid_list(bad)])
    r = replies(out["messages"], "id2")
    assert len(r) == 1
    assert says_invalid_args(r[0]["content"]), r[0]["content"]


def test_F1_calls_after_bad_one_get_not_run(episode, monkeypatch, tmp_path):
    calls = [call(1, "lookup", x=1), raw_call(2, "pay", BAD), call(3, "lookup", x=3),
             call(4, "pay", reservation_id="R1")]
    env, out = run(episode, monkeypatch, tmp_path, [asst(*calls)])
    assert env.tool_steps == ["lookup"]
    for cid in ("id3", "id4"):
        r = replies(out["messages"], cid)
        assert len(r) == 1
        assert r[0]["content"] == "not run: call 2 was blocked"  # same text as a guard block (D1)


def test_F1_first_call_bad_nothing_runs(episode, monkeypatch, tmp_path):
    env, out = run(episode, monkeypatch, tmp_path, [asst(raw_call(1, "pay", BAD), call(2, "lookup", x=2))])
    assert env.tool_steps == []
    assert says_invalid_args(replies(out["messages"], "id1")[0]["content"])
    assert replies(out["messages"], "id2")[0]["content"] == "not run: call 1 was blocked"
    assert not any(m.get("tool_calls") for m in out["executed"])
    assert not any(m.get("role") == "tool" for m in out["executed"])


def test_F1_one_reply_per_call_in_order(episode, monkeypatch, tmp_path):
    env, out = run(episode, monkeypatch, tmp_path, [mid_list()])
    msgs = out["messages"]
    i = next(k for k, m in enumerate(msgs) if m.get("tool_calls"))
    after = msgs[i + 1:i + 4]
    assert [m.get("role") for m in after] == ["tool"] * 3
    assert [m.get("tool_call_id") for m in after] == ["id1", "id2", "id3"]
    for cid in ("id1", "id2", "id3"):
        assert len(replies(msgs, cid)) == 1


def test_F1_executed_holds_only_calls_that_ran(episode, monkeypatch, tmp_path):
    env, out = run(episode, monkeypatch, tmp_path, [mid_list()])
    ex = out["executed"]
    i = next(k for k, m in enumerate(ex) if m.get("tool_calls"))
    assert [c["id"] for c in ex[i]["tool_calls"]] == ["id1"]
    assert [m.get("tool_call_id") for m in ex if m.get("role") == "tool"] == ["id1"]
    assert BAD not in str(ex)


def test_F1_episode_goes_on_with_next_message(episode, monkeypatch, tmp_path):
    script = [asst(call(1, "lookup", x=1), raw_call(2, "pay", BAD)),
              asst(call(3, "pay", reservation_id="R1"))]  # the agent fixes its call
    env, out = run(episode, monkeypatch, tmp_path, script)
    assert env.tool_steps == ["lookup", "pay"]
    assert replies(out["messages"], "id3")[0]["content"] == "paid"
    assert out["n_exec_steps"] == 3  # lookup, pay, bye


# ================= F2: the cap counts messages with a blocked call
def rw(m):
    """Message m: [allowed read, blocked write]. Ids `id<m>r`, `id<m>w`. Needs paid=True."""
    return asst(call(f"{m}r", "lookup", x=m), call(f"{m}w", "pay", reservation_id="R1"))


def write_reply(out, m):
    r = replies(out["messages"], f"id{m}w")
    assert len(r) == 1
    return r[0]["content"]


@pytest.mark.parametrize("cap", [1, 2, 3])
def test_F2_write_runs_after_cap_blocked_messages(episode, monkeypatch, tmp_path, cap):
    n = cap + 1
    env, out = run(episode, monkeypatch, tmp_path, [rw(m) for m in range(1, n + 1)], paid=True, cap=cap)
    for m in range(1, cap + 1):
        assert "BLOCKED" in write_reply(out, m)
    assert write_reply(out, n) == "paid"  # message cap+1: the write runs anyway
    assert env.tool_steps == ["lookup"] * n + ["pay"]
    assert out["n_cap_overrides"] == 1
    assert out["n_blocks"] == cap


def test_F2_allowed_read_before_block_does_not_reset(episode, monkeypatch, tmp_path):
    # Review scenario: [a allowed, bad blocked] six times, cap=3. Old code: 0 overrides.
    env, out = run(episode, monkeypatch, tmp_path, [rw(m) for m in range(1, 7)], paid=True, cap=3)
    assert out["n_cap_overrides"] >= 1
    assert "pay" in env.tool_steps


def test_F2_message_without_block_resets_count(episode, monkeypatch, tmp_path):
    # cap=2. Count after each message: 1, 0 (clean message), 1, 2, then the override.
    script = [rw(1), asst(call("2r", "lookup", x=2)), rw(3), rw(4), rw(5)]
    env, out = run(episode, monkeypatch, tmp_path, script, paid=True, cap=2)
    for m in (1, 3, 4):
        assert "BLOCKED" in write_reply(out, m)  # message 4 is not yet the override
    assert write_reply(out, 5) == "paid"
    assert env.tool_steps.count("pay") == 1
    assert out["n_cap_overrides"] == 1


def test_F2_count_restarts_after_override(episode, monkeypatch, tmp_path):
    # cap=1: block, override, block, override (as the one-call loop does today).
    env, out = run(episode, monkeypatch, tmp_path, [rw(m) for m in range(1, 5)], paid=True, cap=1)
    got = ["BLOCKED" if "BLOCKED" in write_reply(out, m) else write_reply(out, m) for m in range(1, 5)]
    assert got == ["BLOCKED", "paid", "BLOCKED", "paid"]
    assert out["n_cap_overrides"] == 2
    assert out["n_blocks"] == 2


def test_F2_calls_after_overridden_call_run(episode, monkeypatch, tmp_path):
    # cap=1. Message 2 = [read, write (override), read]: the last read runs too.
    last = asst(call("2r", "lookup", x=2), call("2w", "pay", reservation_id="R1"), call("2z", "lookup", x=9))
    env, out = run(episode, monkeypatch, tmp_path, [rw(1), last], paid=True, cap=1)
    assert env.tool_steps == ["lookup", "lookup", "pay", "lookup"]
    assert write_reply(out, 2) == "paid"
    assert replies(out["messages"], "id2z")[0]["content"] == "info"
    ex = out["executed"]
    assert [m.get("tool_call_id") for m in ex if m.get("role") == "tool"] == ["id1r", "id2r", "id2w", "id2z"]

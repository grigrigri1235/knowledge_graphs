"""The run command: cmd_run (refusals, write guard, network block, shard lock) and _cmd_run_locked (the run's
orchestration). The arms come from tracker/guard/arms.py; the runner copy is imported only inside the command."""
from __future__ import annotations

import collections
import contextlib
import io
import json
import os
import threading
import time
import traceback
from typing import Any, Dict, Optional, Sequence, Tuple

from tracker.runner import soft_stop, write_guard
from tracker.state import live_db
from tracker import env as tenv

from tracker.runner.common import (
    ARMS, SELECTABLE_ARMS, B1_GATED_STEPS, B3_BUILD, DOMAINS, GROUPS, HALFWAY_BACKUP_EVERY_S, INTERIM_MODULE, LLM_ARMS,
    MAIN_CHAT_FLAG, MAX_STEPS, MAX_WORKERS, OUTPUT_DIR, PFX, RunRefused, STATE_ERROR_STOP, STEPS, TASK_SPLIT,
    UNIT_ATTEMPTS, V4_ARM, V4_MODULE, V4_ROOT, V5_ARM, VERSION, WANT_UNITS, WATCHED_STEPS, WATCHER_FILENAME, utc_stamp)
from tracker.runner.tasks import (
    b1_tasks, load_splits, parse_arms, parse_shard, parse_task_ids, plan_units, refuse_dropped, select_tasks,
    shard_units, step_task_split)
from tracker.runner.plan import (
    check_run_id, ensure_run_json, load_step_tasks, plan_identity, resolve_paths, step_tasks_file)
from tracker.runner.safety import (
    approval_problem, check_role_models, main_chat_given, other_runs_live, real_approval_flag, real_start_problems,
    tiny_budget, watcher_command, watcher_live)
from tracker.runner.meters import JudgeMeter, TinyMeter, finish_check
from tracker.runner.answers import make_answers_hook, set_check, set_conversation, unit_where
from tracker.runner.run_files import RunFiles, halfway_backup, ledger_line, others_live, write_atomic_json, write_line
from tracker.runner.pool import GroupPool, PoolAborted
from tracker.runner.sandbox import (
    _NoClient, install_net_recorder, install_sandbox, net_seen, preload_urllib3_without_probe, stdout_target)
from tracker.runner.locks import acquire_shard_lock, release_shard_lock, shard_lock_held, shard_lock_path, step_flock
from tracker.runner.gates import b1_check, b1_gate, baseline_check, baseline_info


def open_paid_gate(sandbox: bool, dry: bool, step: str, run_id: str, approval: Any) -> bool:
    """W0-A: open the paid-call gate of the guards (tracker/guard/paid_gate.py) on the real path only. The caller has
    passed every real-mode check (the approval words, the main chat's flag, the B1v4 gate). A sandbox run and a dry
    run never open it. True when it was opened."""
    if sandbox or dry:
        return False
    prob = approval_problem(approval)
    if prob:                                                  # belt and braces: checked by the caller
        raise RunRefused(prob)
    from tracker.guard import paid_gate
    paid_gate.approve(f"tracker.runner.run cmd_run {step}/{run_id}", approval)
    return True


def v4_switches() -> Dict[str, Any]:
    """The keywords the live guard session passes to the v4 tracker's build() besides answers (arms.LIVE_SWITCHES)."""
    from tracker.guard import arms
    return dict(arms.LIVE_SWITCHES)


def build_v4_guard(domain: str, tools_info: list, answers: Any, meter: TinyMeter, arm: str = V4_ARM):
    """The tgr_tracker_v4 arm: a live guard session (tracker/guard/arms.py -> tracker/guard/session.py) behind the
    copy's TGRGuard interface. new_episode() returns the copy's Conversation with v4_blocks = [] (the per-conversation
    block memory of the transfer escape); check() sets the hook's `where` (with the check index) before the session's
    check (tgr.step) and adds the tiny questions' cost and calls of the check to the record's usage, so the copied loop
    counts them in the guard's cost; commit() is TGRGuard's (tgr.commit)."""
    from tracker.guard import arms
    from repro_online.guards import TGRGuard

    class OnlineTGRv4Guard(TGRGuard):
        name = arm

        def __init__(self):                                     # noqa: D401 - TGRGuard's fields, our TGR object
            self.name = arm
            self.domain = domain
            self.session, _ = arms.build(arm, domain, mode="live", tools_info=tools_info, answers=answers)
            self.tgr = self.session.guard
            self.config = self.session.config
            self.meter = meter
            self.answers = answers
            self.info = dict(self.session.info, arm=arm, switches_online=dict(self.session.switches),
                             module=V4_MODULE,
                             online_wrapper="tracker/runner/run_online_v4.py OnlineTGRv4Guard")

        def new_episode(self):
            return self.session.new_conversation(super().new_episode())

        def check(self, state, executed, msg, index):
            set_check(index, self.answers)
            self.meter.start_check()
            rec = self.session.check(executed, msg, state, n_exec=index)
            return finish_check(rec, self.meter)        # raises on a failed real tiny-question call

    return OnlineTGRv4Guard()


def build_arm(arm: str, domain: str, tools_info: list, answers: Any = None, meter: Optional[TinyMeter] = None):
    """(guard object, info) of one arm and domain, from the arm registry (tracker/guard/arms.py). Needs
    tenv.setup_imports("tgr") first. The dropped arms (DROPPED_ARMS: tgr_tracker_v3, direct_facts_v4) and any other
    name are refused."""
    if arm not in SELECTABLE_ARMS:
        raise ValueError(f"unknown arm {arm!r} (arms: {ARMS})")
    if arm in (V4_ARM, V5_ARM):
        if answers is None or meter is None:
            raise ValueError(f"the {arm} arm needs the answers hook and its meter")
        if arm == V5_ARM:                                       # v5: Questions(backend, doc=data/v5/<domain>/questions.json)
            from tracker.runner.answers import make_v5_answers
            answers = make_v5_answers(answers, domain)
        g = build_v4_guard(domain, tools_info, answers, meter, arm)
        return g, dict(g.info)
    from tracker.guard import arms
    return arms.build(arm, domain, mode="live", tools_info=tools_info, answers=answers)


def cmd_run(a, argv: Sequence[str]) -> dict:
    step, run_id = a.step, a.run_id
    refuse_dropped(step)
    if step not in STEPS:
        raise RunRefused(f"unknown step {step!r} (built: {sorted(STEPS)})")
    check_run_id(step, run_id)
    cfg = STEPS[step]
    shard = parse_shard(a.shard)
    if shard[1] not in cfg["shards"]:
        raise RunRefused(f"{step} runs with {cfg['shards']} shard(s), not {shard[1]}")
    if not 1 <= a.workers <= MAX_WORKERS:
        raise RunRefused(f"--workers {a.workers}: 1-{MAX_WORKERS} per shard")
    p = resolve_paths(a.out_root, step, run_id, shard)
    sandbox, dry = p["sandbox"], a.dry_run
    if not sandbox:                                           # a real run: the pre-registered size only (audit B #7)
        if a.tries is not None:
            raise RunRefused(f"{step}: --tries is fixed ({cfg['tries']}) outside the sandbox")
        if getattr(a, "arms", None) is not None:
            raise RunRefused(f"{step}: --arms is refused outside the sandbox (the arm plan is fixed: "
                             f"{list(soft_stop.step_live_arms(step))})")
        if a.task_ids is not None:
            raise RunRefused(f"{step}: --task-ids is refused outside the sandbox ("
                             + ("B1v4 runs its fixed pair retail:4, airline:4" if step == "B1v4"
                                else f"all {cfg['n_tasks']} tasks run") + ")")
    if not (sandbox or dry) and not main_chat_given(a):       # audit P7 #1: the real path is the main chat's only
        raise RunRefused(f"a real run (not a sandbox, not --dry-run) runs only from the main chat: {MAIN_CHAT_FLAG} "
                         f"is needed (as tracker/scoring/offline/offline_eval.py's real backend)")
    if not (sandbox or dry):                                  # audit P9 #1d, #5 (reads files only; before anything)
        probs = real_start_problems(step, run_id, a.approval, p["out_root"])
        if probs:
            raise RunRefused("a real start is refused: " + " | ".join(probs))

    # ---- safety first, before any runner import
    write_guard.install([OUTPUT_DIR])
    if sandbox or dry:
        install_net_recorder()                                # sees each refused attempt (host names)
        from tracker.questions import questions as Q
        Q.block_network()
        preload_urllib3_without_probe()                       # no import-time IPv6 socket (tau_bench -> litellm)
    if sandbox:
        install_sandbox()
    prob = approval_problem(a.approval)
    if prob and not (sandbox or dry):
        raise RunRefused(prob)
    if not (sandbox or dry):
        want_log = os.path.realpath(p["log"])
        if stdout_target() != want_log:
            raise RunRefused(f"stdout must be the log file {p['log']} (got {stdout_target()})")
    probs = soft_stop.backup_problems(p["step_dir"], full=True)
    if probs:                                                 # audit B #1: a moved backup hides spend
        raise RunRefused(f"{len(probs)} backup(s) *.jsonl.before_resume have no live file of at least the same size "
                         f"with the same first bytes (copy, never move): {probs[:3]}")
    lock_path = shard_lock_path(p["step_dir"], shard)
    if dry:
        lock_fd = None
        if shard_lock_held(lock_path):
            raise RunRefused(f"another process runs this shard (the lock {lock_path} is held): refused")
    else:
        lock_fd = acquire_shard_lock(lock_path, run_id)
    try:
        live = other_runs_live(p["step_dir"], run_id)          # audit P9 #2: after our own lock is written (a race
        if live and not dry:                                  # of two run ids refuses at least one of them)
            raise RunRefused(f"another run id of {step} has a live runner ({live[:3]}): one run of a step at a time; "
                             f"refused")
        return _cmd_run_locked(a, argv, step, run_id, cfg, shard, p, sandbox, dry, prob, lock_path)
    finally:
        release_shard_lock(lock_fd)


def _cmd_run_locked(a, argv, step, run_id, cfg, shard, p, sandbox, dry, prob, lock_path) -> dict:
    """cmd_run after the safety checks, with the shard's lock held (not in a dry run)."""
    from tracker.guard import data_manifest
    data_manifest.check_manifest()                            # eval v2 data unchanged
    real = not (sandbox or dry)
    gate = None
    if step in B1_GATED_STEPS:                                # section 13: only after a passing B1v4 (audit P7 #2)
        gate = b1_gate(p["out_root"], real)
        if not gate["ok"] and not dry:                        # a dry run (0 calls) only reports it
            raise RunRefused(f"{step} starts only after a passing B1v4 run (b1_check and preregistration_v4.md "
                             f"section 13, tracker/scoring/online/b1_summary.py): "
                             f"{gate.get('reason')}; tried {[(os.path.basename(t['run_dir']), t['why']) for t in gate['tried'][:3]]}")
    doc = load_step_tasks(step)
    task_split = step_task_split(step)
    tasks = select_tasks(doc, step, parse_task_ids(a.task_ids))
    tries = cfg["tries"] if a.tries is None else a.tries
    if not 1 <= tries <= 6:
        raise RunRefused(f"--tries {tries}: 1-6")
    if not sandbox and (len(tasks), tries) != ((2 if step == "B1v4" else cfg["n_tasks"]), cfg["tries"]):
        raise RunRefused(f"{step}: {len(tasks)} tasks x {tries} tries is not the pre-registered size")
    if not sandbox and step == "B1v4" and [(x["domain"], x["task_index"]) for x in tasks] != b1_tasks(doc):
        raise RunRefused(f"B1v4 runs only its fixed pair {b1_tasks(doc)}")
    if task_split == TASK_SPLIT:                              # belt and braces: never the partner's test 66
        sp = load_splits()
        bad = [f"{x['domain']}:{x['task_index']}" for x in tasks if sp[x["domain"]].get(str(x["task_index"]))
               not in GROUPS]
        if bad:
            raise RunRefused(f"tasks {bad} are in the partner's test group: refused")
    profile = cfg["profile"]
    cap = soft_stop.cap_usd()
    limit = soft_stop.STEP_LIMITS_USD[step]
    only = parse_arms(getattr(a, "arms", None))               # sandbox only (refused above outside the sandbox)
    all_units = plan_units(tasks, tries, cfg["first_try"], step, only)
    live_arms = tuple(x for x in SELECTABLE_ARMS if x in {u[3] for u in all_units})     # P10: the arms this run builds
    if not sandbox and (len(all_units) != WANT_UNITS[step] or set(live_arms) != set(soft_stop.step_live_arms(step))):
        raise RunRefused(f"{step}: {len(all_units)} units, the pre-registered size is {WANT_UNITS[step]}")
    mine = shard_units(all_units, tasks, shard)

    # ---- the runner copy (as the v2 runner loads it)
    from tracker import env as tenv
    tenv.setup_imports("tgr")
    import repro_runtime.calls  # noqa: F401  (loaded before activate so its seams are re-pointed; as the copy)
    import repro_runtime.plan  # noqa: F401
    from repro_runtime import calls as calls_module
    from exp_core import models
    from tracker.runner.judge_router import CallCounter, JudgeRouter
    if (sandbox or dry) and models._base_client is None:
        models._base_client = _NoClient()                     # never a real client in a sandbox or dry run
    models.CACHE_ROOT = p["cache_root"]
    act = models.activate(profile, "guard")
    used = {r: act["roles"][r]["model"] for r in ("agent", "user", "guard")}
    check_role_models(profile, used)
    import tau_bench.envs.user as user_mod
    from tau_bench.envs import get_env
    from repro_online import episode
    counter = CallCounter()
    user_mod.completion = episode.timed_user_completion(counter.wrap("user", models.make_completion("user")))
    agent_completion = counter.wrap("agent", models.make_completion("agent"))
    user_model = act["roles"]["user"]["model"]
    from tracker.guard import frozen_tgr as FT                     # tools_sha256 (after activate)
    tools, wikis, tools_sha = {}, {}, {}
    for d in DOMAINS:
        with contextlib.redirect_stdout(io.StringIO()):
            probe = get_env(d, user_strategy="human", user_model=user_model, user_provider="azure",
                            task_split=TASK_SPLIT, task_index=0)
        tools[d], wikis[d] = probe.tools_info, probe.wiki
        tools_sha[d] = FT.tools_sha256(probe.tools_info)
        with open(os.path.join(tenv.data("rules"), d, "manifest.json"), encoding="utf-8") as f:
            want = json.load(f)["input"]["tools_sha256"]
        if tools_sha[d] != want:
            raise RunRefused(f"{d}: tool schemas {tools_sha[d]} differ from the rule set's tools_sha256 {want}")
    from tracker.guard import direct as DF
    for d in DOMAINS:
        if DF.load_policy(d) != wikis[d]:
            raise RunRefused(f"{d}: the policy file differs from τ-bench's wiki (Direct would see another policy)")
    from tracker.state import tau_copy
    preloaded = {d: tau_copy.preload(d) for d in DOMAINS}

    log_fn = (lambda s: print(f"{PFX} tiny: {s}", flush=True)) if not dry else (lambda s: None)
    tiny_usd, tiny_calls = tiny_budget(limit, cfg["max_calls"], shard[1])   # this shard's share (audit P7 #4)
    if dry:                                                   # plan only: fake answers in memory, nothing written
        answers, meter = make_answers_hook(True, None, a.approval, tiny_usd, tiny_calls, log_fn, memory=True)
    else:
        if real and (prob is not None or not main_chat_given(a)
                     or (gate is not None and not gate["ok"])):   # belt and braces: all checked above
            raise RunRefused("a real run needs the approval words, the main chat's flag and (after "
                             "B1v4) a passing B1v4 before the real backend")
        answers, meter = make_answers_hook(sandbox, p["questions_store"], a.approval, tiny_usd, tiny_calls,
                                           log_fn, asks_path=p["asks_log"],
                                           approval_flag=real_approval_flag(sandbox, dry, main_chat_given(a)))
        open_paid_gate(sandbox, dry, step, run_id, a.approval)    # W0-A: before any guard is built
    guards_by: Dict[str, Dict[str, Any]] = {a_: {} for a_ in live_arms}
    infos: Dict[str, Dict[str, Any]] = {a_: {} for a_ in live_arms}
    for d in DOMAINS:
        for arm in live_arms:
            guards_by[arm][d], infos[arm][d] = build_arm(arm, d, tools[d], answers, meter)
    router = JudgeRouter(dict(p["structured_cache"]))
    router.install(calls_module)
    judge = JudgeMeter()
    judge.install(calls_module)                                # pass-through: the judge cost of error lines
    switches = v4_switches()
    ident = plan_identity(step, run_id, tasks, tries, cfg["first_try"], shard[1], a.approval, cap, limit,
                          doc["sha256"], task_split=task_split, tasks_file=step_tasks_file(step), profile=profile,
                          switches=switches)
    if cfg["tasks"] == "b3":
        ident["b3_build"] = B3_BUILD
    baseline_plan = baseline_info(step)                       # P10: the v3 run standing in for the arms not run
    if baseline_plan is not None:
        if real:                                              # counts and keys only; refused if they differ
            bc = baseline_check(step, all_tasks=[(x["domain"], x["task_index"]) for x in doc["tasks"]])
            if not bc["ok"]:
                raise RunRefused(f"{step}: the baseline {baseline_plan['run_dir']} does not hold what the arm plan "
                                 f"needs: {bc['problems'][:5]}")
            baseline_plan = dict(baseline_plan, check={"ok": True, "per_arm": bc["per_arm"],
                                                       "task_file_sha256_found": bc["task_file_sha256_found"]})
        else:
            baseline_plan = dict(baseline_plan, check="real runs only (a sandbox / dry run never reads v3's runs; "
                                                      "$0 check: python -B -m tracker.runner.run_online_v4 baseline-check "
                                                      f"--step {step})")
    task_of = {(x["domain"], x["task_index"]): x for x in tasks}
    files = RunFiles(p["run_dir"], p["step_dir"]).scan()
    if files.problems:
        raise RunRefused(f"the run folder has problems: {files.problems[:3]}")
    todo = [u for u in mine if u not in files.done]
    prior_err = {u: files.errors[u] for u in todo if files.errors.get(u)}
    for u, n in prior_err.items():                               # resume: a unit that failed twice drops its group
        if n >= UNIT_ATTEMPTS and u[:3] not in files.dropped:
            files.dropped[u[:3]] = {"env": u[0], "task_index": u[1], "trial": u[2], "pending": True}
    left_groups = {u[:3] for u in todo}                          # resume: a group with a line is open (audit B #9)
    open_groups = sorted({u[:3] for u in mine if u in files.done or files.errors.get(u)} & left_groups
                         - set(files.dropped))
    ss = soft_stop.SoftStop(step, cap_usd=cap, hard_limit_usd=limit, step_dir=p["step_dir"],
                                 root=p["out_root"] if sandbox else V4_ROOT, n_shards=shard[1],
                                 group_arms=soft_stop.plan_group_arms(all_units))   # halfway arms: the run's plan
    plan = {"argv": list(argv), "ident": ident, "models": used, "profile": profile, "paths": p, "sandbox": sandbox,
            "dry_run": dry, "shard": f"{shard[0]}/{shard[1]}", "units_in_run": len(all_units),
            "units_in_shard": len(mine), "units_done": len(mine) - len(todo), "units_to_run": len(todo),
            "units_per_shard": {f"{i}/{shard[1]}": len(shard_units(all_units, tasks, (i, shard[1])))
                                for i in range(shard[1])},
            "shards_cover_every_unit_once": sorted(u for i in range(shard[1])
                                                   for u in shard_units(all_units, tasks, (i, shard[1])))
            == sorted(all_units),
            "domains_in_shard": sorted({u[0] for u in mine}), "first_units": [list(u) for u in todo[:10]],
            "dropped_groups_now": len(files.dropped), "v4_state_errors_now": files.v4_state_errors,
            "open_groups_at_start": [list(g) for g in open_groups], "workers": a.workers,
            "shard_lock": {"path": lock_path, "held_by_another_process": (shard_lock_held(lock_path) if dry
                                                                           else False)},
            "tools_sha256": tools_sha, "tau_copy_preloaded": preloaded, "guard_info": infos,
            "approval_problem": prob, "soft_stop_v4": ss.run_json(), "b1_gate": gate,
            "main_chat_flag": main_chat_given(a), "watcher_command": watcher_command(step, run_id, p["out_root"]),
            "watcher_needed_for_a_real_start": step in WATCHED_STEPS,
            "watcher_live": watcher_live(step, run_id) if step in WATCHED_STEPS else None,
            "other_runs_live": other_runs_live(p["step_dir"], run_id),
            "real_start_problems": (real_start_problems(step, run_id, a.approval, p["out_root"]) if dry and not sandbox
                                    else None),
            "halfway_backup": {"module": INTERIM_MODULE, "every_s": HALFWAY_BACKUP_EVERY_S,
                               "applies": step in soft_stop.HALFWAY_CONVERSATIONS},
            "live_arms": list(live_arms), "arms_override": list(only) if only else None,
            "units_per_arm": dict(collections.Counter(u[3] for u in all_units)),
            "baseline": baseline_plan,
            "tiny_budget_shard": {"usd": tiny_usd, "calls": tiny_calls, "step_limit_usd": limit,
                                  "step_max_calls": cfg["max_calls"], "n_shards": shard[1]},
            "write_guard": {"installed": write_guard.installed(), "allowed": [OUTPUT_DIR]}}
    if dry:
        from tracker.questions import questions as Q
        plan["llm_calls"] = {"agent": counter.n["agent"], "user": counter.n["user"],
                             "judge": sum(router.calls.values()), "tiny": meter.total["calls"]}
        plan["network_attempts_blocked"] = len(Q.network_events())
        print(f"{PFX} DRY RUN (no LLM call, nothing written):")
        print(json.dumps(plan, indent=1, default=str))
        print(f"{PFX} LLM calls in this dry run: agent {counter.n['agent']}, user {counter.n['user']}, judge "
              f"{sum(router.calls.values())}, tiny {meter.total['calls']}; network attempts blocked "
              f"{len(Q.network_events())}; refused writes {len(write_guard.REFUSED)}")
        print(f"{PFX} network attempts refused by the block: {net_seen() or Q.network_events()}")
        print(f"{PFX} {step}/{run_id} shard {shard[0]}/{shard[1]} DRY RUN DONE")
        return plan

    # ---- the run folder (first process creates run.json; later ones must match)
    if os.path.exists(p["cache_root"]) and not os.path.exists(p["run_json"]):
        raise RunRefused(f"the cache folder {p['cache_root']} exists before the run: caches must be fresh")
    extra = {"command": list(argv), "command_line": " ".join(argv),
             "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "approval_quote": a.approval,
             "tasks_file_sha256": doc["sha256"], "models": used, "profile": profile, "b1_gate": gate,
             "soft_stop_v4": ss.run_json(), "baseline": baseline_plan, "live_arms": list(live_arms),
             "cache_root": p["cache_root"], "written_by": f"tracker/runner/run_online_v4.py "
             f"({VERSION})", "sandbox": sandbox}
    run_json, created = ensure_run_json(p["run_json"], ident, extra)
    with open(p["pids"], "a", encoding="utf-8") as f:
        f.write(f"{os.getpid()} {os.getpgid(0)} {shard[0]}/{shard[1]} {utc_stamp()}\n")
    write_atomic_json(p["shard_record"], dict(plan, pid=os.getpid(), created_run_json=created))
    wpath = os.path.join(p["run_dir"], WATCHER_FILENAME)       # the same text from every shard (atomic replace)
    wtmp = f"{wpath}.tmp_{os.getpid()}_{threading.get_ident()}"
    with open(wtmp, "w", encoding="utf-8") as f:
        f.write(plan["watcher_command"] + "\n")
    os.replace(wtmp, wpath)
    ok, reason = ss.can_start_step()
    print(f"{PFX} {step}/{run_id} shard {shard[0]}/{shard[1]} start: {len(todo)} units "
          f"({len(mine) - len(todo)} already done), {len(tasks)} tasks x {tries} tries x {len(ARMS)} arms; profile "
          f"{profile}; step start: {reason}", flush=True)
    print(f"{PFX} halfway watcher (the main chat starts it once per run, in the background, BEFORE the shards; a "
          f"real {'/'.join(WATCHED_STEPS)} start is refused without it; also in {wpath}; live now: "
          f"{watcher_live(step, run_id)}): {plan['watcher_command']}", flush=True)
    router.build(models, calls_module)
    started = time.time()

    def run_unit(u: tuple, attempt: int) -> dict:
        d, t, k, arm = u
        models.reset_episode_usage()
        meter.start_episode()
        judge.start_episode()
        where = unit_where(run_id, step, d, t, k, arm, attempt)
        set_conversation(where, answers)                       # `where` per unit (the guard adds the check index)
        ledger_line(p["ledger"], "start", where, u)            # before the first call (a killed shard's unit counts)
        try:
            env = get_env(d, user_strategy="llm", user_model=user_model, user_provider="azure",
                          task_split=task_split, task_index=t)
            with router.use(arm), (live_db.bind(env) if arm == V5_ARM else contextlib.nullcontext()):
                rec = episode.run_episode(env, agent_completion, tools[d], wikis[d], guards_by[arm][d], t,
                                          max_num_steps=MAX_STEPS)
            rec["error"] = None
        except Exception as e:  # noqa: BLE001 - recorded as a failed episode (as the copy)
            rec = {"task_index": t, "reward": 0.0, "error": f"{type(e).__name__}: {e}",
                   "traceback": traceback.format_exc()}
        finally:
            set_conversation(None, answers)
        usage = json.loads(json.dumps(models.episode_usage()))
        if rec["error"] is not None and arm == V4_ARM:
            ep = meter.episode()                  # the tiny questions of a failed conversation still cost money
            usage["v4_tiny_questions"] = {"calls": ep["calls"], "cost": round(ep["usd"], 8)}
        if rec["error"] is not None and arm in LLM_ARMS:
            jm = judge.episode()                  # the judge calls of a failed conversation still cost money
            usage["guard_judge"] = {"calls": jm["calls"], "cost": round(jm["usd"], 8)}
        rec["usage_roles"] = usage
        if "cost" in rec:
            rec["cost"]["agent"], rec["cost"]["user"] = usage["agent"]["cost"], usage["user"]["cost"]
        rec.update({"env": d, "guard": arm, "trial": k, "profile": profile, "models": used, "task_split": task_split})
        rec.update({"arm": arm, "task_group": task_of[(d, t)]["group"], "step": step, "run_id": run_id,
                    "unit_attempt": attempt, "shard": f"{shard[0]}/{shard[1]}",
                    "conversation_id": where["conversation_id"]})
        write_line(p["episodes"][arm], rec)
        ledger_line(p["ledger"], "end", where, u)              # its money is in the episode line now
        return rec

    def on_live(running: int, left_open: int) -> None:
        try:
            write_atomic_json(p["live"], {"running": running, "left_open": left_open, "pid": os.getpid(),
                                          "updated": utc_stamp()})
        except OSError:
            pass

    def can_start_unit(running: int = 0) -> Tuple[bool, str]:
        o_run, _ = others_live(p["run_dir"], p["live"])      # in flight in every shard (audit P7 #4)
        return ss.can_start_unit(running_units=running + o_run)

    hw_state: Dict[str, Any] = {}

    def can_start(n_units: int, running: int, left_open: int) -> Tuple[bool, str]:
        files.scan()
        if files.v4_state_errors >= STATE_ERROR_STOP:
            return False, f"v4 state errors: {files.v4_state_errors} checks (stop at {STATE_ERROR_STOP})"
        if ss.stopped is not None:
            return False, f"stopped ({ss.stopped['rule']}): {ss.stopped['detail']}"
        if step in soft_stop.HALFWAY_CONVERSATIONS:       # audit P9 #1a: the runner's own halfway backup
            ok_h, why_h = halfway_backup(p["run_dir"], step, len(files.done), hw_state)
            if not ok_h:
                return False, why_h
        o_run, o_left = others_live(p["run_dir"], p["live"])
        return ss.can_start_group(running + o_run, left_open + o_left, new_units=n_units, run_dir=p["run_dir"])

    def on_drop(g: tuple, rec: dict) -> None:
        reason = rec.get("drop_reason") or (f"a unit failed {UNIT_ATTEMPTS} times ({rec.get('guard')}: "
                                             f"{str(rec.get('error'))[:300]})")
        write_line(p["dropped"], {"env": g[0], "task_index": g[1], "trial": g[2], "reason": reason[:400],
                                  "time": utc_stamp()})
        print(f"{PFX} DROPPED group {g}: {str(rec.get('error'))[:200]}", flush=True)

    for g, r in list(files.dropped.items()):                     # resume: a pending drop is written now
        if r.get("pending"):
            on_drop(g, {"guard": "?", "error": "two error lines found at resume"})

    def on_result(r: dict, n: int) -> None:
        c = r.get("cost") or {}
        print(f"{PFX} {r['env']}/{r['guard']} task {r['task_index']} try {r['trial']} (attempt {r['unit_attempt']}): "
              f"reward {r['reward']} blocks {r.get('n_blocks')} cap {r.get('n_cap_overrides')} "
              f"err {r['error'] is not None} cost {sum(v for v in c.values() if isinstance(v, (int, float))):.4f} "
              f"{r.get('seconds')}s ({n} lines, {time.time() - started:.0f}s)", flush=True)

    def on_stop(reason: str) -> None:
        print(f"{PFX} STOPPED: {reason}; no new (task, try) group starts, open groups finish all arms", flush=True)

    if not ok:
        on_stop(f"step start refused: {reason}; only groups already open ({len(open_groups)}) finish")
    pool = GroupPool(todo, run_unit, can_start, a.workers, prior_errors=prior_err, dropped=list(files.dropped),
                     on_result=on_result, on_stop=on_stop, on_drop=on_drop, on_live=on_live,
                     can_start_unit=can_start_unit, open_groups=open_groups,
                     stop=None if ok else f"step start refused: {reason}",
                     group_lock=lambda: step_flock(p["step_lock"]))
    try:
        st = pool.run()
    except PoolAborted as e:
        print(f"{PFX} STOPPED: {e}", flush=True)
        raise
    finally:
        on_live(0, 0)
    rep = ss.report()
    print(f"{PFX} judge calls per arm {router.calls}; tiny-question backend calls {meter.total['calls']} "
          f"(${meter.total['usd']:.4f})", flush=True)
    print(f"{PFX} {step}/{run_id} shard {shard[0]}/{shard[1]} DONE: {st['lines']} lines in "
          f"{time.time() - started:.0f}s; not started {st.get('not_started', 0)}; stop: {st.get('stop')}; "
          f"step spend ${rep['step_usd']:.4f}; v4 total ${rep['total_usd']:.4f}; refused writes "
          f"{len(write_guard.REFUSED)}; judge cost metered ${judge.total['usd']:.4f} ({judge.total['calls']} calls)",
          flush=True)
    out = dict(plan, result=st, report=rep)
    if step == "B1v4":
        out["b1_check"] = b1_check(p["run_dir"])
        print(f"{PFX} B1v4 check (this shard's view of the run folder): {json.dumps(out['b1_check'], default=str)}",
              flush=True)
    return out

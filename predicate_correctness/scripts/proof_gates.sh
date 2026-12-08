#!/bin/bash
# Proof gates for the tracker reorg (plan: docs/planning/reorg_2026_12/plan.md). 0 LLM calls, no network.
#
# Usage (from anywhere):
#   scripts/proof_gates.sh light [GATES]   after every step, ~4 min: G3 tests (once, 4 parallel) + G1 backends standin, saved
#   scripts/proof_gates.sh full  [GATES]   end of a phase, ~15 min: G3 + G1 x5 (standin saved count-yes fake-yes fake-unclear)
#                                          + G1b message check + G2 (B1v4 B2v4 B3v4 Hv4 metrics/recompute/points/report) + G4 dry runs
#   scripts/proof_gates.sh normhash ROWS.jsonl   print the normalized rows hash of one rows file
# GATES (optional, comma list of PRE,G3,G1,G1b,G2,G4) runs only those gates of the mode; the result is marked PARTIAL.
#   e.g.  scripts/proof_gates.sh full G1b,G4
# Gates (each run once): PRE answers store sha256 unchanged | G3 unittest suite, 0 failures, skips <= baseline |
#   G1 offline rows normalized hash == baseline | G1b message-check JSON equal | G2 metrics/recompute/points JSON
#   byte-identical, .md and report equal after dropping volatile lines | G4 dry-run logs equal after timestamp normalizing.
# Output: output/refactor_baseline/runs/<UTC stamp>_<mode>/ (logs per gate, summary.txt, results.tsv).
# Prints a PASS/FAIL table; exit 0 only if every gate that ran passed.
# Baseline: output/refactor_baseline/baseline/ (P0.1 run1 outputs; hashes recomputed with the normalizer below).
# Never a real run: every command here is offline (standin/saved/count/fake backends, --dry-run, recompute from disk).

set -u
PC=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
PY=${TRACKER_PY:-$HOME/venvs/tau-bench/bin/python}

# ============================ EDIT HERE WHEN MODULES MOVE (single place) ============================
MOD_OFFLINE_EVAL=tracker.scoring.offline.offline_eval             # G1: python -m MOD --backend B [--policy P] --workers 4 --out-dir D
MOD_MESSAGE_CHECK=tracker.scoring.offline.message_check           # G1b: its main(argv) is called with OUT_MD / OUT_JSON redirected
MC_OUT_MD_ATTR=OUT_MD                                #   module attribute holding the .md output path
MC_OUT_JSON_ATTR=OUT_JSON                            #   module attribute holding the details .json path
MC_ARGS="--all"                                      #   args for main(); if the CLI gains --out-dir, switch to it
MC_JSON_NAME=v4_message_check_details.json           #   file names written into the out dir
MC_MD_NAME=message_check_v4.md
MOD_ONLINE_METRICS=tracker.scoring.online.metrics                # G2: run / compare-points subcommands
MOD_RECOMPUTE=tracker.scoring.analysis.audit_online_recompute        # G2: independent recompute
MOD_REPORT=tracker.scoring.online.report                         # G2: report
MOD_RUN_ONLINE=tracker.runner.run_online_v4                # G4: `run --dry-run`
# Test discovery (G3): globs relative to $PC (unquoted, word-split) and extra modules (dotted names).
TEST_GLOBS="tests/test_*.py"
TEST_EXTRA_MODULES=""
ANSWERS_STORE=output/eval_v4/questions_answers_v4.jsonl
ANSWERS_SHA=a945fecafb1eb3eaf296cf6891b89c0ed458b798e49139d002c54a12fb737958
# G1 backends: name|backend|policy   (name is the file stem offline_<name>_rows.jsonl and the key in baseline/g1_hashes.txt)
G1_LIGHT=("standin|standin|" "saved|saved|")
G1_FULL=("standin|standin|" "saved|saved|" "count_yes|count|yes" "fake_yes|fake|yes" "fake_unclear|fake|unclear")
# G2 run dirs and optional baseline runs (relative to $PC)
G2_STEPS=(B1v4 B2v4 B3v4 Hv4)
declare -A G2_RUN=([B1v4]=output/eval_v4/B1v4/B1v4_20261024T101513Z_733d6495 [B2v4]=output/eval_v4/B2v4/B2v4_20261024T084752Z_bc5a159d
                   [B3v4]=output/eval_v4/B3v4/B3v4_20261024T084809Z_7a13130e [Hv4]=output/eval_v4/Hv4/Hv4_20261024T084820Z_e597371c)
declare -A G2_BASE=([B2v4]=output/eval_v3/B2/B2_20261023T155537Z_c842d895 [B3v4]=output/eval_v3/B3/B3_20261023T190740Z_9bf882c0)
G2_REPORT_STEPS=(B2v4 B3v4 Hv4)                       # steps fed to the report, in this order
# G4: STEP:SHARDS specs and the planned unit totals. Update the totals when units are dropped on purpose and list
# those steps in G4_CHANGED_STEPS so their logs are not diffed. P1.2 dropped the tgr_tracker_v3 and direct_facts_v4
# arms: B1v4 4 -> 2, B2v4 594 -> 297, B3v4 188 -> 109, Hv4 594 -> 396 (baseline logs: the old totals).
G4_SPECS=(B1v4:1 B2v4:4 B3v4:1 Hv4:1)
declare -A G4_WANT=([B1v4]=2 [B2v4]=297 [B3v4]=109 [Hv4]=396)
G4_CHANGED_STEPS=""                # e.g. "B3v4 Hv4" (space separated): unit total checked, log diff skipped
# G4 baseline refreshed at c1f749e (end of P4a, all gates green); pre-P1.2 logs kept in baseline/g4_pre_P1.2.
G4_EXTRA_SED=${G4_EXTRA_SED:-}                        # optional extra sed expression for known path remaps, e.g. 's#old/path#new/path#g'
# P5 renamed data/facts/facts_v4_<d>.json -> facts_<d>.json and dropped "_v4" from 23 helper names in them: the dry-run
# logs name the file and its sha256. Applied (like G4_EXTRA_SED) to the NEW log only: maps the new label and sha back
# to the baseline's, and the halfway module label (run.json "module") likewise (label/hash-only; findings/I_rename_map.md).
G4_P5_SED='s#data/facts/facts_(airline|retail)\.json#data/facts/facts_v4_\1.json#g; s#34a498444c09859cb992c34476979993f269384b5e6f957a972435591d84e955#acc994ddf778c73a3101da91b0f4e6538ef113b79b32cd5d9ea03b30db325449#g; s#56cea54645942039d1e68c5beb7afd5f0a1e6d96271d1a7846e4ffc359b8e2be#58c06504a4cf076e72701338a676f9e6aa36628039eff392da7a4bbc97af2ffa#g; s#"tracker\.scoring\.online\.interim"#"tracker.scoring.online.v4_online_interim"#g'
# P8.5 dropped "_v4" from ask / offer_kind / offer_amount_ok / user_named_airport in facts_airline.json: its sha256 in the
# dry-run logs changed (facts_retail.json is unchanged). Applied to the NEW log only: maps the airline sha back to the
# baseline's (label/hash-only). The P5 expression above maps the P5 sha; this one the P8 sha, so a new log needs both.
G4_P8_SED='s#4304ccd4c405c4e8fca9cbbe300b8eaf424fa0f526dedc24cb478e404c0d9262#acc994ddf778c73a3101da91b0f4e6538ef113b79b32cd5d9ea03b30db325449#g'
G4_STAMP_RE='[0-9]{8}T[0-9]{6}Z'                      # run-id timestamps replaced by STAMP
# JSON keys (whole value, nested dict/list included) removed from BOTH the baseline log and the new log before comparing:
# the code-hash / freeze records deleted in P1.1 (the baseline logs are not re-made).
G4_DROP_KEYS=(direct_sha256 frozen_sha256 unrecorded template_sha256 frozen_sha256_v2 frozen_sha256_v3 unrecorded_v3
              v4_freeze require_freeze module_sha256 v2_soft_stop_sha256)
# Baseline numbers for G3 (informational except skips, which must not exceed the baseline)
G3_BASE_TESTS=694; G3_BASE_MODULES=23; G3_BASE_SKIPS=0
# ---- what the normalizers drop (single place) ----
# Rows (G1): json paths set to null / removed before hashing. Syntax: key.key[] (all list items) [N] (index).
#   asks[][4] = asks[].cached (shard race); v{3,3sj}.v4.frozen / .manifest_sha256 = freeze machinery (deleted in P1.1)
ROW_DROP_PATHS=('v3.asks[][4]' 'v3sj.asks[][4]' 'v3.v4.frozen' 'v3.v4.manifest_sha256' 'v3sj.v4.frozen' 'v3sj.v4.manifest_sha256')
# G1b details JSON: json paths dropped (seconds, meta.when = volatile, meta.sha256 = hashes of source files that move)
G1B_JSON_DROP=('seconds' 'meta.when' 'meta.sha256')
# G1b md / G2 md / report md: lines matching any of these regexes are removed before comparing
G1B_MD_DROP=('^Written by ' '[0-9a-f]{64}' 'wrote ')
# P3.3 moved the code (findings/H_move_map.md). Report text names source files by path; these old -> new pairs are
# applied to the BASELINE text before G1b md / G2 json+md compares (exact strings; numbers are never remapped).
PATH_REMAP=('v4/tests/audit_v4_online_recompute.py=tracker/scoring/analysis/audit_online_recompute.py'
            'v4/scoring/v4_online_metrics.py=tracker/scoring/online/metrics.py'
            'v4/guard/tgr_tracker_v4.py=tracker/guard/tracker.py' 'v4/guard/feedback_v4.py=tracker/guard/block_message.py'
            'base/fork/offline_v3.py=tracker/guard/offline_base.py'
            'data/questions/questions_v4.json=data/questions/questions.json')     # P5 names (findings/I_rename_map.md)
G2_MD_DROP=('^Made ' '^Script:' 'output/refactor_baseline/' '[0-9a-f]{64}' 'sha256' '^Code sha256' '^Rebuild:')
# =====================================================================================================

# ---------------------------------------------- python helper ----------------------------------------------
read -r -d '' PYTOOL <<'PYEOF'
import hashlib, json, os, re, sys

def _parse(p):
    steps = []
    for m in re.finditer(r"([^.\[\]]+)|\[(\d*)\]", p):
        if m.group(1) is not None:
            steps.append(("k", m.group(1)))
        elif m.group(2) == "":
            steps.append(("a", None))
        else:
            steps.append(("i", int(m.group(2))))
    return steps

def drop(o, steps):
    if not steps:
        return
    kind, v = steps[0]
    last = len(steps) == 1
    if kind == "k" and isinstance(o, dict):
        if last:
            o.pop(v, None)
        elif v in o:
            drop(o[v], steps[1:])
    elif kind == "a" and isinstance(o, list):
        for j, x in enumerate(o):
            if last:
                o[j] = None
            else:
                drop(x, steps[1:])
    elif kind == "i" and isinstance(o, list) and len(o) > v:
        if last:
            o[v] = None
        else:
            drop(o[v], steps[1:])

def env_list(name):
    return [x for x in os.environ.get(name, "").split("\n") if x]

def row_hash(path):
    paths = [_parse(p) for p in env_list("PG_ROW_DROP")]
    d = hashlib.sha256()
    for l in open(path, encoding="utf-8"):
        r = json.loads(l)
        for st in paths:
            drop(r, st)
        d.update((json.dumps(r, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
    return d.hexdigest()

def first_diff(a, b, path=""):
    if type(a) != type(b):
        return path or "<root>"
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                return path + "." + k
            r = first_diff(a[k], b[k], path + "." + k)
            if r:
                return r
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            return path + "[len %d!=%d]" % (len(a), len(b))
        for j, (x, y) in enumerate(zip(a, b)):
            r = first_diff(x, y, "%s[%d]" % (path, j))
            if r:
                return r
        return None
    return None if a == b else path

def remap(text):
    for pair in env_list("PG_PATH_REMAP"):
        old, new = pair.split("=", 1)
        text = re.sub(r"(?<![\w/.])" + re.escape(old), new, text)
    return text

def bytecmp(a, b):
    """Byte compare after the baseline path remap (PATH_REMAP)."""
    A, B = remap(open(a, encoding="utf-8").read()), open(b, encoding="utf-8").read()
    return 0 if A == B else 1

def jsoncmp(a, b):
    A, B = json.loads(remap(open(a, encoding="utf-8").read())), json.load(open(b, encoding="utf-8"))
    for k in env_list("PG_JSON_DROP"):
        for o in (A, B):
            drop(o, _parse(k))
    d = first_diff(A, B)
    if d:
        print("json differs at " + d)
        return 1
    return 0

def mdcmp(a, b):
    rx = [re.compile(x) for x in env_list("PG_MD_DROP")]
    f = lambda t: [l for l in t.splitlines() if not any(r.search(l) for r in rx)]
    A, B = f(remap(open(a, encoding="utf-8").read())), f(open(b, encoding="utf-8").read())
    if A == B:
        return 0
    for j in range(max(len(A), len(B))):
        x = A[j] if j < len(A) else "<eof>"
        y = B[j] if j < len(B) else "<eof>"
        if x != y:
            print("md differs at filtered line %d: base %r | new %r" % (j + 1, x[:90], y[:90]))
            break
    return 1

if __name__ == "__main__":
    c = sys.argv[1]
    if c == "normhash":
        print(row_hash(sys.argv[2]))
    elif c == "bytecmp":
        sys.exit(bytecmp(sys.argv[2], sys.argv[3]))
    elif c == "jsoncmp":
        sys.exit(jsoncmp(sys.argv[2], sys.argv[3]))
    elif c == "mdcmp":
        sys.exit(mdcmp(sys.argv[2], sys.argv[3]))
PYEOF
export PG_ROW_DROP; PG_ROW_DROP=$(printf '%s\n' "${ROW_DROP_PATHS[@]}")
export PG_JSON_DROP PG_MD_DROP
export PG_PATH_REMAP; PG_PATH_REMAP=$(printf '%s\n' "${PATH_REMAP[@]}")
pyt() { "$PY" -B -c "$PYTOOL" "$@"; }

# ---------------------------------------------- args ----------------------------------------------
MODE=${1:-}
case "$MODE" in
  normhash) [ -f "${2:-}" ] || { echo "usage: $0 normhash ROWS.jsonl" >&2; exit 2; }; pyt normhash "$2"; exit $? ;;
  light|full) ;;
  *) sed -n '2,19p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 2 ;;
esac
ONLY=${2:-}
want() { [ -z "$ONLY" ] || [ "$1" = PRE ] || [[ ",$ONLY," == *",$1,"* ]]; }
cd "$PC" || exit 2
BL=output/refactor_baseline/baseline
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
RUN=output/refactor_baseline/runs/${STAMP}_${MODE}
mkdir -p "$RUN" || exit 2
export PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1

# ---------------------------------------------- result bookkeeping ----------------------------------------------
NAMES=(); STATS=(); DETS=(); SECS=()
G_STATUS=PASS; G_DETAIL=""
fail() { G_STATUS=FAIL; G_DETAIL+="${G_DETAIL:+; }$1"; }
note() { G_DETAIL+="${G_DETAIL:+; }$1"; }
gate() {  # gate LABEL fn args...   (LABEL like G1:standin; prefix before ':' is matched against GATES)
  local label=$1; shift
  want "${label%%:*}" || return 0
  local t0; t0=$(date +%s); G_STATUS=PASS; G_DETAIL=""
  echo "[gates] $label ..." >&2
  "$@"
  NAMES+=("$label"); STATS+=("$G_STATUS"); DETS+=("$G_DETAIL"); SECS+=("$(( $(date +%s) - t0 ))")
  echo "[gates] $label $G_STATUS ($(( $(date +%s) - t0 ))s)" >&2
}

# ---------------------------------------------- PRE ----------------------------------------------
g_pre() {
  [ -x "$PY" ] || fail "python not found: $PY"
  local s; s=$(sha256sum "$ANSWERS_STORE" 2>/dev/null | cut -d' ' -f1)
  [ "$s" = "$ANSWERS_SHA" ] && note "answers store sha ok (${s:0:9})" || fail "answers store sha ${s:-missing} != ${ANSWERS_SHA:0:9}.."
  [ -d "$BL" ] || fail "baseline dir missing: $BL"
}

# ---------------------------------------------- G3 ----------------------------------------------
g_g3() {
  local out=$RUN/g3; mkdir -p "$out"; export OUT=$out PY
  local mods
  mods=$( { ls $TEST_GLOBS 2>/dev/null | sed 's#/#.#g; s#\.py$##'; for m in $TEST_EXTRA_MODULES; do echo "$m"; done; } | sort -u )
  [ -n "$mods" ] || { fail "no test modules found"; return; }
  echo "$mods" | xargs -P 4 -n 1 bash -c '
    t0=$(date +%s)
    PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 timeout 3000 "$PY" -B -m unittest -v "$0" > "$OUT/$0.txt" 2>&1
    echo "$0 exit $? $(( $(date +%s) - t0 ))s" >> "$OUT/summary.txt"'
  sort -o "$out/summary.txt" "$out/summary.txt" 2>/dev/null
  local nmod bad ran skips noran
  nmod=$(echo "$mods" | wc -l)
  bad=$(grep -vc ' exit 0 ' "$out/summary.txt" 2>/dev/null); bad=${bad:-0}
  [ "$(wc -l < "$out/summary.txt" 2>/dev/null || echo 0)" -eq "$nmod" ] || fail "summary has fewer lines than modules"
  [ "$bad" -eq 0 ] || fail "$bad module(s) failed: $(grep -v ' exit 0 ' "$out/summary.txt" | cut -d' ' -f1 | tr '\n' ' ')"
  ran=$(cat "$out"/*.txt 2>/dev/null | grep -h '^Ran [0-9]* test' | awk '{s+=$2} END{print s+0}')
  noran=0; for m in $mods; do grep -q '^Ran [0-9]* test' "$out/$m.txt" 2>/dev/null || noran=$((noran+1)); done
  [ "$noran" -eq 0 ] || fail "$noran module(s) printed no 'Ran N tests'"
  skips=$(cat "$out"/*.txt 2>/dev/null | grep -Ec '\.\.\. skipped|^(OK|FAILED) \(.*skipped=[0-9]')
  [ "$skips" -le "$G3_BASE_SKIPS" ] || fail "skips $skips > baseline $G3_BASE_SKIPS"
  [ "$ran" -gt 0 ] || fail "0 tests ran"
  note "$ran tests (baseline $G3_BASE_TESTS), $nmod modules (baseline $G3_BASE_MODULES), $skips skips"
  [ "$ran" -eq "$G3_BASE_TESTS" ] || note "test count differs from baseline: ok only if tests were deleted on purpose"
}

# ---------------------------------------------- G1 ----------------------------------------------
g_g1() {  # name backend policy
  local name=$1 be=$2 pol=$3 out=$RUN/g1_$1 extra=""
  [ -n "$pol" ] && extra="--policy $pol"
  mkdir -p "$out"
  "$PY" -B -m "$MOD_OFFLINE_EVAL" --backend "$be" $extra --workers 4 --out-dir "$out" > "$out/stdout.log" 2>&1
  local rc=$?; echo "rc $rc" >> "$out/stdout.log"
  [ $rc -eq 0 ] || { fail "exit $rc (see $out/stdout.log)"; return; }
  local rows="$out/offline_${name}_rows.jsonl"
  [ -s "$rows" ] || { fail "no rows file $rows"; return; }
  local h b; h=$(pyt normhash "$rows") || { fail "normalizer failed"; return; }
  b=$(awk -v n="$name" '$1==n{print $2}' "$BL/g1_hashes.txt")
  [ -n "$b" ] || { fail "no baseline hash for $name"; return; }
  if [ "$h" = "$b" ]; then note "rows ${h:0:12} = baseline"; else fail "rows ${h:0:12} != baseline ${b:0:12}"; fi
}

# ---------------------------------------------- G1b ----------------------------------------------
g_g1b() {
  local out=$RUN/g1b; mkdir -p "$out"
  PG_MC_MODULE=$MOD_MESSAGE_CHECK PG_MC_MD_ATTR=$MC_OUT_MD_ATTR PG_MC_JSON_ATTR=$MC_OUT_JSON_ATTR \
  PG_MC_MD=$PC/$out/$MC_MD_NAME PG_MC_JSON=$PC/$out/$MC_JSON_NAME \
  "$PY" -B - $MC_ARGS > "$out/stdout.log" 2>&1 <<'PYEOF'
import importlib, os, sys
M = importlib.import_module(os.environ["PG_MC_MODULE"])
setattr(M, os.environ["PG_MC_MD_ATTR"], os.environ["PG_MC_MD"])
setattr(M, os.environ["PG_MC_JSON_ATTR"], os.environ["PG_MC_JSON"])
sys.exit(M.main(sys.argv[1:]))
PYEOF
  local rc=$?; echo "rc $rc" >> "$out/stdout.log"
  [ $rc -eq 0 ] || { fail "exit $rc (see $out/stdout.log)"; return; }
  [ -s "$out/$MC_JSON_NAME" ] && [ -s "$out/$MC_MD_NAME" ] || { fail "outputs missing"; return; }
  local r
  PG_JSON_DROP=$(printf '%s\n' "${G1B_JSON_DROP[@]}") r=$(pyt jsoncmp "$BL/g1b/$MC_JSON_NAME" "$out/$MC_JSON_NAME") || fail "details $r"
  PG_MD_DROP=$(printf '%s\n' "${G1B_MD_DROP[@]}") r=$(pyt mdcmp "$BL/g1b/$MC_MD_NAME" "$out/$MC_MD_NAME") || fail "md $r"
  [ "$G_STATUS" = PASS ] && note "details json + md equal baseline"
}

# ---------------------------------------------- G2 ----------------------------------------------
g_g2() {
  local o=$RUN/g2; mkdir -p "$o"
  local s r b rc
  for s in "${G2_STEPS[@]}"; do
    r=${G2_RUN[$s]}; b=""; [ -n "${G2_BASE[$s]:-}" ] && b="--baseline ${G2_BASE[$s]}"
    "$PY" -B -m "$MOD_ONLINE_METRICS" run --run-dir "$r" $b --out "$o/${s}_metrics.json" --out-md "$o/${s}_metrics.md" > "$o/${s}_metrics.log" 2>&1 || fail "$s metrics exit $?"
    "$PY" -B -m "$MOD_RECOMPUTE" --run-dir "$r" --out "$o/${s}_recompute.json" > "$o/${s}_recompute.log" 2>&1 || fail "$s recompute exit $?"
    "$PY" -B -m "$MOD_ONLINE_METRICS" compare-points --metrics "$o/${s}_metrics.json" --recompute "$o/${s}_recompute.json" --out "$o/${s}_points.json" > "$o/${s}_points.log" 2>&1 || fail "$s points exit $?"
  done
  local args=() rargs=()
  for s in "${G2_REPORT_STEPS[@]}"; do args+=(--metrics "$o/${s}_metrics.json"); rargs+=(--recompute "$s=$o/${s}_recompute.json"); done
  "$PY" -B -m "$MOD_REPORT" "${args[@]}" "${rargs[@]}" --out-dir "$o/report" --overwrite > "$o/report.log" 2>&1 || fail "report exit $?"
  [ "$G_STATUS" = FAIL ] && return
  local f nj=0 d
  for s in "${G2_STEPS[@]}"; do
    for f in metrics recompute points; do
      nj=$((nj+1))
      pyt bytecmp "$BL/g2/${s}_$f.json" "$o/${s}_$f.json" || fail "${s}_$f.json differs"
    done
    PG_MD_DROP=$(printf '%s\n' "${G2_MD_DROP[@]}") d=$(pyt mdcmp "$BL/g2/${s}_metrics.md" "$o/${s}_metrics.md") || fail "${s}_metrics.md $d"
  done
  PG_MD_DROP=$(printf '%s\n' "${G2_MD_DROP[@]}") d=$(pyt mdcmp "$BL/g2/report/tracker_v4_report.md" "$o/report/tracker_v4_report.md") || fail "report.md $d"
  [ "$G_STATUS" = PASS ] && note "$nj json byte-identical, 4 metrics.md + report.md equal"
}

# ---------------------------------------------- G4 ----------------------------------------------
g4_norm() { local e=(-e "s/$G4_STAMP_RE/STAMP/g" -e 's#/\.claude/worktrees/agent-[a-z0-9]+##g' -e "$G4_P5_SED" -e "$G4_P8_SED"); [ -n "$G4_EXTRA_SED" ] && e+=(-e "$G4_EXTRA_SED"); sed -E "${e[@]}" "$1"; }
# drop the G4_DROP_KEYS entries of an (indent=1) json dump inside a log, and trailing commas (a dropped last key moves them)
g4_dropkeys() {
  G4_KEYS="${G4_DROP_KEYS[*]}" "$PY" -c '
import os, re, sys
keys = set(os.environ["G4_KEYS"].split())
out, skip = [], None
for ln in open(sys.argv[1], encoding="utf-8").read().split("\n"):
    if skip is not None:
        if re.match(r"^" + skip + r"[\]}],?$", ln):
            skip = None
        continue
    m = re.match(r"^(\s*)\"([^\"]+)\": (.*)$", ln)
    if m and m.group(2) in keys:
        if m.group(3).rstrip(",") in ("{", "["):
            skip = m.group(1)
        continue
    out.append(re.sub(r",$", "", ln))
sys.stdout.write("\n".join(out))
' "$1"
}
g_g4() {
  local o=$RUN/g4; mkdir -p "$o"
  local stamp outroot jobs=() spec step n i
  stamp=$(date -u +%Y%m%dT%H%M%SZ); outroot=output/eval_v4/dryrun/dry_all_$stamp; mkdir -p "$outroot"
  for spec in "${G4_SPECS[@]}"; do
    step=${spec%%:*}; n=${spec#*:}
    for ((i = 0; i < n; i++)); do jobs+=("$step $i $n"); done
  done
  export G4_PRE=$o/dry G4_OUTROOT=$outroot G4_STAMP=$stamp G4_PY=$PY G4_MOD=$MOD_RUN_ONLINE
  printf '%s\n' "${jobs[@]}" | xargs -P 4 -L 1 bash -c '
    step=$0; i=$1; n=$2; log="${G4_PRE}_${step}_s${i}of${n}.txt"
    PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 timeout 1800 "$G4_PY" -B -W ignore \
      -m "$G4_MOD" run --step "$step" --run-id "${step}_${G4_STAMP}_00000000" --shard "$i/$n" --workers 8 \
      --out-root "$G4_OUTROOT" --dry-run --approval "dry run, no money" > "$log" 2>&1
    echo "rc $?" >> "$log"'
  rmdir "$outroot" 2>/dev/null || note "sandbox dir $outroot not empty"
  local log ok units total nd=0
  for spec in "${G4_SPECS[@]}"; do
    step=${spec%%:*}; n=${spec#*:}; total=0
    for ((i = 0; i < n; i++)); do
      log="${G4_PRE}_${step}_s${i}of${n}.txt"; ok=1
      grep -q "^rc 0$" "$log" || ok=0
      grep -q "DRY RUN DONE" "$log" || ok=0
      grep -q "LLM calls in this dry run: agent 0, user 0, judge 0, tiny 0; network attempts blocked 0; refused writes 0" "$log" || ok=0
      grep -q '"shards_cover_every_unit_once": true' "$log" || ok=0
      units=$(grep -m1 '"units_in_shard":' "$log" | grep -o '[0-9]\+' | head -1); total=$((total + ${units:-0}))
      [ $ok = 1 ] || fail "$step shard $i/$n not ok"
      g4_norm "$log" > "$log.norm"
      if [[ " $G4_CHANGED_STEPS " == *" $step "* ]]; then continue; fi
      g4_dropkeys "$log.norm" > "$log.cmp"
      if cmp -s <(g4_dropkeys "$BL/g4/$(basename "$log")") "$log.cmp"; then nd=$((nd+1)); else fail "$step shard $i/$n log differs from baseline"; fi
    done
    [ "$total" -eq "${G4_WANT[$step]}" ] || fail "$step units $total != planned ${G4_WANT[$step]}"
  done
  [ "$G_STATUS" = PASS ] && note "units ok (${G4_SPECS[*]}), $nd shard logs equal baseline${G4_CHANGED_STEPS:+, diff skipped for: $G4_CHANGED_STEPS}"
}

# ---------------------------------------------- run ----------------------------------------------
gate PRE g_pre
if [ "${STATS[0]:-}" = FAIL ]; then
  echo "[gates] precondition failed, stopping" >&2
else
  gate G3 g_g3
  if [ "$MODE" = light ]; then G1_SET=("${G1_LIGHT[@]}"); else G1_SET=("${G1_FULL[@]}"); fi
  for e in "${G1_SET[@]}"; do IFS='|' read -r nm be po <<< "$e"; gate "G1:$nm" g_g1 "$nm" "$be" "$po"; done
  if [ "$MODE" = full ]; then
    gate G1b g_g1b
    gate G2 g_g2
    gate G4 g_g4
  fi
fi

# ---------------------------------------------- table ----------------------------------------------
OVERALL=PASS; [ ${#NAMES[@]} -gt 0 ] || OVERALL=FAIL
for s in "${STATS[@]}"; do [ "$s" = PASS ] || OVERALL=FAIL; done
{
  printf 'proof gates: mode=%s%s  stamp=%s  dir=%s\n' "$MODE" "${ONLY:+ PARTIAL($ONLY)}" "$STAMP" "$RUN"
  printf '%-16s %-5s %5s  %s\n' GATE RESULT SECS DETAIL
  for j in "${!NAMES[@]}"; do printf '%-16s %-5s %5s  %s\n' "${NAMES[$j]}" "${STATS[$j]}" "${SECS[$j]}" "${DETS[$j]}"; done
  printf 'OVERALL: %s%s\n' "$OVERALL" "${ONLY:+ (partial run: not a full proof)}"
} | tee "$RUN/summary.txt"
for j in "${!NAMES[@]}"; do printf '%s\t%s\t%s\t%s\n' "${NAMES[$j]}" "${STATS[$j]}" "${SECS[$j]}" "${DETS[$j]}"; done > "$RUN/results.tsv"
[ "$OVERALL" = PASS ]

"""G1b wrapper: run v4.scoring.v4_message_check.main with its two output files redirected into a chosen dir.
Usage (cwd predicate_correctness/): python -B g1b_wrapper.py OUTDIR [message_check args e.g. --all]"""
import os, sys
sys.path.insert(0, os.getcwd())
out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
from v4.scoring import v4_message_check as M
M.OUT_MD = os.path.join(out, "message_check_v4.md")
M.OUT_JSON = os.path.join(out, "v4_message_check_details.json")
sys.exit(M.main(sys.argv[2:]))

"""Scoring code (Part 7, subtask 4 onward). Kept apart from the state_tracker/ and guard/
folders (base/, v3/, v4/).

This is the only folder that may load the gold predicate code in ../../from_shieldagent/gold/. Gold values are used only
to score the tracker and the judge, never to compute a tracker value. v3/tests/test_no_gold_import.py and v4/tests/test_v4_no_gold_import.py check that
the state_tracker/ and guard/ folders never import or read gold code or this folder.
"""

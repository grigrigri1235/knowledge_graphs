"""Moved (P3.2): the eval v2 data manifest check now lives in tracker/guard/data_manifest.py (data groups only;
manifest data/manifests/eval_v2_data.sha256). This name stays for the v3 callers until v3 is deleted."""
from __future__ import annotations

import sys

from tracker.guard.data_manifest import *            # noqa: F401,F403
from tracker.guard.data_manifest import (            # noqa: F401  (underscore names and the CLI)
    _walk_files, main, sha256_file, check_manifest, read_manifest, FrozenError, ManifestChanged, ManifestMissing)

if __name__ == "__main__":
    sys.exit(main())

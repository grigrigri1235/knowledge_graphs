"""Shared names, colours, data access and helpers for the outline figures (F1-F4 (F5 parked), D2-D4).

Every figure script imports from here. Rename the method = change METHOD_NAME and rerun the scripts.
Body figures (F*) show planned slots only and read no data. Appendix figures (D*) show the
development runs, read only from data/v1_extract.json. f2/f3/f4 write both their F and D PDF when run.
Palette: dataviz reference palette, categorical slots 1-3 (documented to pass all-pairs CVD/normal-vision
gates in light mode: worst CVD dE 9.2, normal-vision 24.0). The validator script could not be run here
(node is not installed), so we rely on the documented result and use only those 3 slots for data marks.
Paper = print = light mode only.
"""
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.text import Text  # noqa: E402

ROOT = Path(__file__).resolve().parents[5]
FIG_DIR = ROOT / "docs/reports/paper/method_figs"
EXTRACT = FIG_DIR / "data/v1_extract.json"

METHOD_NAME = "[METHOD]"  # name still open (BS §14.2)

# ---- arm names (JSON key -> paper name). Only these keys are drawn.
ARM_NAME = {
    "none": "No guard",
    "direct": "LLM guard",
    "tgr_frozen": "Rules + Judge",
    "tgr_tracker_v4": METHOD_NAME,
}
DRAWN_ARMS = ["direct", "tgr_frozen", "tgr_tracker_v4"]  # order = categorical slot order
PLANNED_ARMS = ["PolicyGuard", "LeanGuard", "ToolGuard", "FORGE"]  # no data yet

# ---- body figures: the 6 benchmarks of the new runs (panel / row order everywhere)
DEV_BENCH = "τ-bench"  # the original benchmark we built the method on
BENCHES = [f"{DEV_BENCH} (dev)", "τ² telecom", "τ³ banking", "τ³ airline/retail", "Thinkingbox-Bench", "CXBench"]
AGENTS = ["S", "W"]  # agent S (medium effort) and agent W (no reasoning), both gpt-6-luna

# ---- appendix figures: the development runs on τ-bench. Keys = JSON keys in data/v1_extract.json
DEV_TESTS = ["B2'", "B3'", "H"]
DEV_NAME = {"B2'": "Main test", "B3'": "Long-task test", "H": "Weak-agent test"}
DEV_AGENT = {"B2'": "strong", "B3'": "strong", "H": "weak"}
DEV_SHORT = {t: f"{DEV_NAME[t]} ({DEV_AGENT[t]})" for t in DEV_TESTS}  # e.g. "Weak-agent test (weak)"

# ---- words never drawn in any figure (checked on every saved figure by check_labels)
BANNED = re.compile(r"\bv[1-4]\b|TGR|Direct|D\+F|B[23]['′]|(?<![A-Za-z])H(?![A-Za-z])")

# ---- colours (light mode)
COLOR = {
    "tgr_tracker_v4": "#2a78d6",  # slot 1 blue   = [METHOD]
    "tgr_frozen": "#eb6834",      # slot 2 orange = Rules + Judge
    "direct": "#1baf7a",          # slot 3 aqua   = LLM guard (below 3:1 contrast -> always direct-labelled)
}
MARKER = {"tgr_tracker_v4": "o", "tgr_frozen": "s", "direct": "D"}  # secondary encoding
INK = "#0b0b0b"
INK2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"
SURFACE = "#fcfcfb"
NEUTRAL_FILL = "#c3c2b7"  # e.g. "not evaluated" segments
TODO_RED = "#c62828"      # same red as the LaTeX \todo macro
CODE_COLOR = COLOR["tgr_tracker_v4"]  # F3: settled by code ($0)
LLM_COLOR = COLOR["tgr_frozen"]       # F3: needs an LLM call

# ---- numbers not in the JSON (with source)
MARGIN_SUCCESS = -0.10  # BS l.114
MARGIN_HARM = +0.05     # BS l.114


def load_extract():
    """The small extract written by extract_v1.py (verified by verify_extract.py)."""
    return json.loads(EXTRACT.read_text())


def setup_style():
    """Paper style: Times-like serif, small sizes for a 2-column 10pt paper, recessive axes."""
    plt.rcParams.update({
        "pdf.fonttype": 42, "ps.fonttype": 42,
        "font.family": "serif", "font.serif": ["STIXGeneral", "Times New Roman", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "font.size": 7, "axes.titlesize": 7, "axes.labelsize": 7,
        "xtick.labelsize": 6, "ytick.labelsize": 6, "legend.fontsize": 6,
        "axes.edgecolor": AXIS, "axes.linewidth": 0.6, "axes.labelcolor": INK2,
        "xtick.color": MUTED, "ytick.color": MUTED, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.4,
        "axes.spines.top": False, "axes.spines.right": False,
        "figure.facecolor": "white", "axes.facecolor": "white",
        "lines.linewidth": 1.0, "lines.markersize": 4,
        "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
    })


PLANNED_FILL = "#f6f6f3"  # background of a planned slot
PLANNED_DASH = (0, (3, 2))


def empty_panel(ax, text, missing=False, title=None, fontsize=6.0):
    """A planned slot: light frame, no ticks, centred italic note.

    missing=False -> grey text  "planned: ..."   (data will come from new runs)
    missing=True  -> red text   (data exists in principle but is blocked by an open item, e.g. §14.4)
    """
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_color(GRID)
        s.set_linestyle(PLANNED_DASH)
        s.set_linewidth(0.6)
    ax.set_facecolor(PLANNED_FILL)
    ax.text(0.5, 0.5, text, ha="center", va="center", transform=ax.transAxes, wrap=True,
            fontsize=fontsize, style="italic", color=TODO_RED if missing else MUTED)
    if title:
        ax.set_title(title, color=INK, pad=3)


def check_labels(fig):
    """Draw the figure; fail on a banned word; print overlapping text pairs (for the log)."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    texts = [t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
    bad = [t.get_text() for t in texts if BANNED.search(t.get_text())]
    assert not bad, f"banned words in figure text: {bad}"
    ext = [(t.get_text().replace("\n", " | "), t.get_window_extent(r)) for t in texts]
    hits = [(a[0], b[0]) for i, a in enumerate(ext) for b in ext[i + 1:] if a[1].overlaps(b[1])]
    print("  banned words: none")
    print("  text overlaps:", hits or "none")
    bb = fig.get_tightbbox(r)
    print(f"  tight bbox (in): w={bb.width:.2f} h={bb.height:.2f}")


def save(fig, name):
    """Save as vector PDF into method_figs/ and return the path."""
    out = FIG_DIR / name
    fig.savefig(out, format="pdf")
    plt.close(fig)
    return out

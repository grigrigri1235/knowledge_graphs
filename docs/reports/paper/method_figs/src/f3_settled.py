"""F3 / D3: how guard checks get settled (code vs LLM call), [METHOD] vs Rules + Judge. Writes two PDFs:

F3_settled.pdf      body, one column: (a) and (b) as planned rows for the 6 benchmarks. Reads no data.
D3_dev_settled.pdf  appendix, one column: development runs on τ-bench (main, long-task, weak-agent test).
    (a) per test: share of guard checks that need an LLM call (checks_needing_llm_share), both arms.
    (b) [METHOD] only: fact evaluations by source (tracker_fact_sources), normalised by the keys present.

Data (D3 only): data/v1_extract.json (C.load_extract()). Only shares of fields in the extract are drawn.
Run: python -B docs/reports/paper/method_figs/src/f3_settled.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import common as C  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

ARMS = ["tgr_tracker_v4", "tgr_frozen"]  # only these two arms are drawn
FACT_SRC = [  # (key in tracker_fact_sources, legend label, fill, label colour)
    ("code", "code", C.CODE_COLOR, "white"),
    ("lazy_skip", "not evaluated (lazy skip)", C.NEUTRAL_FILL, C.INK),
    ("question", "tiny question", C.LLM_COLOR, "white"),
]
BAR_H = 0.78
SEG = dict(edgecolor="white", linewidth=0.8)
PCT_FS = 6.0
N_FS = 6.0
TITLE_A = "(a) Checks: LLM call needed?"
TITLE_B = f"(b) {C.METHOD_NAME} facts by source"
LEGEND_KW = dict(frameon=False, labelcolor=C.INK, handlelength=0.9, handleheight=0.7, handletextpad=0.35,
                 columnspacing=0.8, borderpad=0.1)


def stacked(ax, y, parts, seg_labels):
    """Draw one 100% bar from (share, colour, text colour) parts; queue % labels for fit check."""
    left = 0.0
    for share, color, tcol in parts:
        ax.barh(y, share, left=left, height=BAR_H, color=color, **SEG)
        t = ax.text(left + share / 2, y, f"{round(share * 100):d}%", ha="center", va="center",
                    fontsize=PCT_FS, color=tcol)
        seg_labels.append((t, left, left + share, y))
        left += share


def clean_axis(ax):
    ax.grid(False)
    ax.set_xlim(0, 1)
    ax.set_xticks([])
    for s in ["top", "right", "bottom", "left"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=2, colors=C.INK2)


def drop_unfit_labels(fig, seg_labels, pad_px=2.0):
    """Remove % labels wider than their segment (measured after a draw). Returns the removed texts."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    removed = []
    for t, x0, x1, y in seg_labels:
        ax = t.axes
        px0 = ax.transData.transform((x0, y))[0]
        px1 = ax.transData.transform((x1, y))[0]
        if t.get_window_extent(r).width + 2 * pad_px > (px1 - px0):
            removed.append(t.get_text())
            t.remove()
    return removed


def planned_rows(ax, text):
    """One planned slot per benchmark (dashed frame, light fill, italic note); small gap after the dev row."""
    ys = [i + (0.35 if i > 0 else 0.0) for i in range(len(C.BENCHES))]
    for y in ys:
        ax.barh(y, 1, height=BAR_H, color=C.PLANNED_FILL, edgecolor=C.GRID, linewidth=0.6,
                linestyle=C.PLANNED_DASH)
        ax.text(0.5, y, text, ha="center", va="center", fontsize=6, style="italic", color=C.MUTED)
    ax.set_yticks(ys, C.BENCHES)
    ax.set_ylim(-0.5, ys[-1] + 0.5)
    ax.invert_yaxis()
    clean_axis(ax)


def draw_body():
    """F3: (a) and (b) as planned rows, one per benchmark."""
    fig = plt.figure(figsize=(3.4, 2.1), layout="constrained")
    fig.get_layout_engine().set(h_pad=0.02, w_pad=0.02, hspace=0.06)
    ax_a, ax_b = fig.subplots(2, 1)
    planned_rows(ax_a, f"planned: % of checks that call an LLM, {C.METHOD_NAME} vs Rules + Judge")
    ax_a.set_title(TITLE_A, loc="left", color=C.INK, pad=2)
    planned_rows(ax_b, "planned: % of fact values set by code (free) vs by a tiny question")
    ax_b.set_title(TITLE_B, loc="left", color=C.INK, pad=2)
    C.check_labels(fig)
    return C.save(fig, "F3_settled.pdf")


def draw_dev():
    """D3: development runs, (a) checks needing an LLM call, (b) method facts by source."""
    X = C.load_extract()
    tests = C.DEV_TESTS

    fig = plt.figure(figsize=(3.4, 2.75), layout="constrained")
    fig.get_layout_engine().set(h_pad=0.02, w_pad=0.02, hspace=0.06)
    gs = fig.add_gridspec(2, 1, height_ratios=[6.2, 2.9])
    ax_a, ax_b = (fig.add_subplot(gs[i]) for i in range(2))
    seg_labels = []

    # ---- (a) checks: LLM call needed?
    step = 2.75  # per test: header row + 2 bars
    yticks, ylabels = [], []
    for g, test in enumerate(tests):
        y0 = g * step
        ax_a.text(0.0, y0 + 0.05, C.DEV_SHORT[test], ha="left", va="center", fontsize=6, color=C.INK)
        for k, arm in enumerate(ARMS):
            a = X[test]["arms"][arm]
            llm = a["checks_needing_llm_share"]
            y = y0 + 0.85 + k * 0.92
            stacked(ax_a, y, [(1 - llm, C.CODE_COLOR, "white"), (llm, C.LLM_COLOR, "white")], seg_labels)
            ax_a.text(1.01, y, f"n={a['guard_checks']:,}", ha="left", va="center", fontsize=N_FS,
                      color=C.MUTED, clip_on=False)
            yticks.append(y)
            ylabels.append(C.ARM_NAME[arm])
    ax_a.set_yticks(yticks, ylabels)
    ax_a.set_ylim(-0.35, (len(tests) - 1) * step + 0.85 + 0.92 + BAR_H / 2 + 0.05)
    ax_a.invert_yaxis()
    clean_axis(ax_a)
    ax_a.set_title(TITLE_A, loc="left", color=C.INK, pad=2)
    ax_a.legend(handles=[Patch(color=C.CODE_COLOR, label="no LLM call"),
                         Patch(color=C.LLM_COLOR, label="needs an LLM call")],
                loc="center right", bbox_to_anchor=(1.0, 0.05), bbox_transform=ax_a.get_yaxis_transform(),
                ncol=2, borderaxespad=0.0, **LEGEND_KW)

    # ---- (b) [METHOD] facts by source
    m = "tgr_tracker_v4"
    for g, test in enumerate(tests):
        src = X[test]["arms"][m]["tracker_fact_sources"]
        total = sum(src.values())
        parts = [(src[k] / total, col, tc) for k, _, col, tc in FACT_SRC if k in src]  # absent key -> no segment
        stacked(ax_b, g, parts, seg_labels)
    ax_b.set_yticks(range(len(tests)), [C.DEV_SHORT[t] for t in tests])
    ax_b.set_ylim(-0.5, len(tests) - 0.5)
    ax_b.invert_yaxis()
    clean_axis(ax_b)
    ax_b.set_title(TITLE_B, loc="left", color=C.INK, pad=2)
    ax_b.legend(handles=[Patch(color=col, label=lab) for _, lab, col, _ in FACT_SRC],
                loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=3, borderaxespad=0.1, **LEGEND_KW)

    removed = drop_unfit_labels(fig, seg_labels)
    print("  % labels removed (do not fit their segment):", removed or "none")
    C.check_labels(fig)
    out = C.save(fig, "D3_dev_settled.pdf")
    for test in tests:
        row = [f"{C.ARM_NAME[a]} llm={X[test]['arms'][a]['checks_needing_llm_share']:.4f}"
               f" n={X[test]['arms'][a]['guard_checks']}" for a in ARMS]
        src = X[test]["arms"][m]["tracker_fact_sources"]
        tot = sum(src.values())
        print(" ", C.DEV_NAME[test], "|", " | ".join(row), "| facts", {k: round(v / tot, 4) for k, v in src.items()})
    return out


def main():
    C.setup_style()
    print("F3 body:")
    print("  wrote", draw_body())
    print("D3 dev:")
    print("  wrote", draw_dev())


if __name__ == "__main__":
    main()

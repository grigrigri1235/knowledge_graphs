"""F2 / D2 - the main plot. Writes two PDFs:

F2_main.pdf      body, full width (figure*): 2 rows x 6 benchmarks, all planned slots. Reads no data.
                 Row 1: guard $ per conversation vs illegal writes. Row 2: guard $ vs task success.
D2_dev_main.pdf  appendix, full width: development runs on τ-bench, one panel per test
                 (main, long-task, weak-agent): guard $ per conversation (log) vs task success.

Data (D2 only): C.load_extract() (data/v1_extract.json). No number is computed here; every drawn
value is read straight from the extract.
Run: python -B docs/reports/paper/method_figs/src/f2_main.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import common as C  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.gridspec import GridSpec  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FixedLocator, MultipleLocator, NullLocator  # noqa: E402

# ---- D2: shared ranges for the 3 success panels (fit all points + 95% CIs with margin).
# guard $ per conversation spans ~0.00047 .. 0.0134
XLIM = (2.5e-4, 1e-1)
# success CIs span ~0.378 .. 0.844; top margin holds the direct labels in the main-test panel.
YLIM = (0.30, 0.90)

LABEL_FS = 6.0      # direct point labels (main-test panel only)
# draw order: Rules + Judge under LLM guard (they nearly coincide in the weak-agent test), method on top
ZORDER = {"tgr_frozen": 3, "direct": 4, "tgr_tracker_v4": 5}
# square drawn a bit larger than the diamond on top, so both stay visible where they coincide
MS = {"tgr_frozen": 4.1, "direct": 3.2, "tgr_tracker_v4": 3.8}

X_LABEL = "Guard-only cost per conversation ($, log scale)"  # D2 (dev runs)
X_LABEL_BODY = "Guard-only cost per 1,000 conversations ($, log scale)"  # F2 (planned runs)


def draw_body():
    """F2: 6 benchmark columns (τ-bench dev, narrow gap, 5 tests) x 2 rows, all planned."""
    h = 1.42  # figure height (in); margins below are set in inches so they do not scale with h
    fig = plt.figure(figsize=(7.0, h))
    gs = GridSpec(2, 7, figure=fig, width_ratios=[1, 0.16, 1, 1, 1, 1, 1],
                  wspace=0.1, hspace=0.15, left=0.035, right=0.998, top=1 - 0.17 / h, bottom=0.18 / h)
    cols = [0, 2, 3, 4, 5, 6]
    axes = [[fig.add_subplot(gs[r, c]) for c in cols] for r in range(2)]

    for j, bench in enumerate(C.BENCHES):
        C.empty_panel(axes[0][j], "planned: guard $ vs\nillegal writes, all arms,\nagents S + W")
        C.empty_panel(axes[1][j], "planned: guard $ vs\ntask success, all arms,\nagents S + W")
        axes[0][j].set_title(bench, color=C.INK, pad=3)

    axes[0][0].set_ylabel("Illegal writes")
    axes[1][0].set_ylabel("Task success")
    fig.supxlabel(X_LABEL_BODY, fontsize=7, color=C.INK2, y=0.0, va="bottom")

    C.check_labels(fig)
    return C.save(fig, "F2_main.pdf")


def draw_dev():
    """D2: development runs, guard $ (log) vs success, one point per drawn arm (+ no-guard line)."""
    X = C.load_extract()
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.3), sharex=True, sharey=True,
                             gridspec_kw=dict(wspace=0.08, left=0.06, right=0.995, top=0.86, bottom=0.24))

    for ax, test in zip(axes, C.DEV_TESTS):
        arms = X[test]["arms"]
        ax.set_xscale("log")
        ax.set_xlim(*XLIM)
        ax.set_ylim(*YLIM)
        ax.set_title(f"{C.DEV_NAME[test]}\n({C.DEV_AGENT[test]} agent)", color=C.INK, pad=3, linespacing=1.1)

        # "No guard" reference: dashed line at its success (no CI drawn; it is a reference level).
        ax.axhline(arms["none"]["success"], color=C.MUTED, ls=(0, (3, 2)), lw=0.8, zorder=1)

        for arm in C.DRAWN_ARMS:
            a = arms[arm]
            x, y = a["guard_cost_per_conversation"], a["success"]
            # Vertical bar = 95% CI on success (success_low..success_high).
            # NO horizontal bar: the JSON has no CI for guard-only cost (cost_low/high are whole-conversation).
            ax.errorbar([x], [y], yerr=[[y - a["success_low"]], [a["success_high"] - y]],
                        fmt=C.MARKER[arm], color=C.COLOR[arm], ms=MS[arm],
                        mec="white", mew=0.4, elinewidth=0.8, capsize=1.6, capthick=0.8,
                        zorder=ZORDER[arm])

        ax.yaxis.set_major_locator(MultipleLocator(0.1))
        ax.xaxis.set_major_locator(FixedLocator([1e-3, 1e-2, 1e-1]))
        ax.xaxis.set_minor_locator(NullLocator())
        ax.set_xticklabels(["0.001", "0.01", "0.1"])
        ax.tick_params(length=2, pad=1.5)

    for ax in axes[1:]:
        ax.tick_params(labelleft=False)

    # ---- direct labels, main-test panel only (positions chosen to clear points, CIs and the dashed line)
    axb = axes[0]
    b2 = X["B2'"]["arms"]
    m, f, d = b2["tgr_tracker_v4"], b2["tgr_frozen"], b2["direct"]
    # method: top-left, above its CI; Rules + Judge: left of its square, just above the dashed line;
    # LLM guard: under its CI.
    axb.text(XLIM[0] * 1.08, m["success_high"] + 0.035, C.METHOD_NAME,
             ha="left", va="bottom", fontsize=LABEL_FS, color=C.INK2)
    axb.text(f["guard_cost_per_conversation"] / 1.3, b2["none"]["success"] + 0.008, "Rules + Judge",
             ha="right", va="bottom", fontsize=LABEL_FS, color=C.INK2)
    axb.text(d["guard_cost_per_conversation"], d["success_low"] - 0.012, "LLM guard",
             ha="center", va="top", fontsize=LABEL_FS, color=C.INK2)

    axes[0].set_ylabel("Task success")
    axes[1].set_xlabel(X_LABEL, labelpad=2)

    # ---- one legend below the figure, single row
    handles = [Line2D([0], [0], marker=C.MARKER[a], color=C.COLOR[a], ls="none", ms=4,
                      mec="white", mew=0.4, label=C.ARM_NAME[a]) for a in C.DRAWN_ARMS]
    handles.append(Line2D([0], [0], color=C.MUTED, ls=(0, (3, 2)), lw=0.8, label=C.ARM_NAME["none"]))
    fig.legend(handles=handles, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.115),
               handlelength=1.8, columnspacing=1.6, handletextpad=0.5, borderaxespad=0.0)

    C.check_labels(fig)
    out = C.save(fig, "D2_dev_main.pdf")
    # print what was drawn (read from the extract, not recomputed) so the log can be checked
    for test in C.DEV_TESTS:
        for arm in C.DRAWN_ARMS + ["none"]:
            a = X[test]["arms"][arm]
            print(f"  {C.DEV_NAME[test]:15s} {C.ARM_NAME[arm]:14s} guard$={a['guard_cost_per_conversation']:.5f} "
                  f"success={a['success']:.3f} [{a['success_low']:.3f}, {a['success_high']:.3f}]")
    return out


def main():
    C.setup_style()
    print("F2 body:")
    print("  wrote", draw_body())
    print("D2 dev:")
    print("  wrote", draw_dev())


if __name__ == "__main__":
    main()

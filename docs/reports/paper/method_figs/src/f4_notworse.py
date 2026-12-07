"""F4 / D4: "not worse" forest plot ([METHOD] - Rules + Judge). Writes two PDFs:

F4_notworse.pdf      body, one column: task success (left) and illegal writes (right), one row per
                     benchmark x agent (S, W) plus the pooled test, all planned. Reads no data.
D4_dev_notworse.pdf  appendix, one column: task success only, development runs on τ-bench
                     (main, long-task, weak-agent test), diff with 95% task-bootstrap CI from the
                     extract's claim block. No number is computed here: diff/low/high are read as-is.
Run: python -B docs/reports/paper/method_figs/src/f4_notworse.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import common as C  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.transforms as mtransforms  # noqa: E402

METHOD = C.METHOD_NAME
OTHER = C.ARM_NAME["tgr_frozen"]  # "Rules + Judge"
BLUE = C.COLOR["tgr_tracker_v4"]
MK = C.MARKER["tgr_tracker_v4"]
GAP = 0.6
FS = 6.0  # all in-panel notes, values, row and group labels
NOTE_BOX = dict(boxstyle="square,pad=0.15", fc="white", ec="none")
XL, XL_TICKS = (-0.19, 0.36), [-0.1, 0.0, 0.1, 0.2, 0.3]  # task success
XR, XR_TICKS = (-0.15, 0.15), [-0.1, 0.0, 0.1]            # illegal writes
TITLE_L = "Task success"
TITLE_R = "Illegal writes"
X_LABEL = f"{METHOD} − {OTHER} (95% CI)"


def layout(groups):
    """groups: [(group label or None, [(row label, key)])]. Each group starts with an empty header slot.

    Returns rows [(label, y, key)], header slots [(y, group label)], separator lines [y].
    """
    rows, heads, seps = [], [], []
    y = 0.0
    for gi, (glab, items) in enumerate(groups):
        if gi:
            seps.append(y + 0.5 + GAP / 2)
            y += 1.0 + GAP
        heads.append((y, glab))
        for lab, key in items:
            y += 1.0
            rows.append((lab, y, key))
    return rows, heads, seps


def fmt(v):
    return f"{v:+.3f}".replace("-", "−")


def panel(ax, rows, heads, seps, margin, mlabel, mha, xr, xticks, title):
    """Axes, separators, zero line (solid) and margin line (dashed, starts below the first header slot).

    mha: alignment of the margin label on its line ("left" = label starts at the line).
    """
    y_top, y_max = heads[0][0], rows[-1][1] + 0.6
    ax.grid(False)  # only the zero and margin lines as references
    ax.set_ylim(y_max, y_top - 0.6)  # inverted: first row on top
    for s in seps:
        ax.axhline(s, color=C.AXIS, lw=0.5, zorder=1)
    ax.axvline(0, color=C.AXIS, lw=0.7, zorder=1)
    ax.plot([margin, margin], [y_top + 0.5, y_max], ls=(0, (3, 2)), color=C.MUTED, lw=0.7,
            zorder=1, clip_on=False)
    ax.text(margin, y_top, mlabel, ha=mha, va="center", fontsize=FS, color=C.MUTED,
            bbox=NOTE_BOX, zorder=3)
    ax.set_xlim(*xr)
    ax.set_xticks(xticks)
    ax.tick_params(axis="y", length=0)
    ax.set_title(title, color=C.INK, pad=3)


def row_labels(ax, rows, heads):
    """Row names as y tick labels; group names (italic) in the tick-label gutter at the header slots."""
    ax.set_yticks([r[1] for r in rows])
    ax.set_yticklabels([r[0] for r in rows], color=C.INK, fontsize=FS)
    gtr = mtransforms.blended_transform_factory(ax.transAxes, ax.transData)
    for y, lab in heads:
        if lab:
            ax.text(-0.04, y, lab, transform=gtr, ha="right", va="center", fontsize=FS,
                    style="italic", color=C.MUTED, clip_on=False)


def planned(ax, rows):
    for _, y, _ in rows:
        ax.text(0, y, "planned", ha="center", va="center", fontsize=FS, style="italic",
                color=C.MUTED, bbox=NOTE_BOX, zorder=3)


def edge_check(fig, axes):
    """Print in-panel data-coordinate texts that cross their panel's left/right edge."""
    r = fig.canvas.get_renderer()
    outside = []
    for ax in axes:
        abb = ax.get_window_extent(r)
        for t in ax.texts:
            e = t.get_window_extent(r)
            if t.get_transform() == ax.transData and (e.x0 < abb.x0 - 0.5 or e.x1 > abb.x1 + 0.5):
                outside.append(t.get_text())
    print("  in-panel text crossing panel edge:", outside or "none")


def draw_body():
    """F4: 6 benchmarks x 2 agents, both outcomes, all planned."""
    groups = [("dev", [(f"{C.DEV_BENCH} ({a})", None) for a in C.AGENTS]),
              ("tests", [(f"{b} ({a})", None) for b in C.BENCHES[1:] for a in C.AGENTS]),
              ("pooled", [(f"5 tests pooled ({a})", None) for a in C.AGENTS])]
    rows, heads, seps = layout(groups)
    assert len(rows) == 2 * len(C.BENCHES) + 2

    # left = room for the row labels inside the figure, so the saved page stays one column wide
    fig, (axL, axR) = plt.subplots(1, 2, figsize=(3.4, 3.4), sharey=True,
                                   gridspec_kw=dict(wspace=0.08, width_ratios=[1.15, 1.0],
                                                    left=0.31, right=0.985, top=0.93, bottom=0.12))
    panel(axL, rows, heads, seps, C.MARGIN_SUCCESS, "margin −0.10", "left", XL, XL_TICKS, TITLE_L)
    panel(axR, rows, heads, seps, C.MARGIN_HARM, "margin +0.05", "center", XR, XR_TICKS, TITLE_R)
    # one x label centred under both panels, just below the tick labels (0.19 in under the axes)
    x_mid = (axL.get_position().x0 + axR.get_position().x1) / 2
    fig.text(x_mid, axL.get_position().y0 - 0.19 / fig.get_figheight(), X_LABEL,
             ha="center", va="top", fontsize=7, color=C.INK2)
    row_labels(axL, rows, heads)
    axR.tick_params(axis="y", labelleft=False, left=False)
    planned(axL, rows)
    planned(axR, rows)

    C.check_labels(fig)
    edge_check(fig, (axL, axR))
    return C.save(fig, "F4_notworse.pdf")


def draw_dev():
    """D4: development runs, task success only (illegal writes need raw run data, BS §14.4)."""
    X = C.load_extract()
    claims = {}
    for t in C.DEV_TESTS:
        c = X[t]["claim"]
        assert c["a"] == "tgr_tracker_v4" and c["b"] == "tgr_frozen", (t, c["a"], c["b"])
        claims[t] = (c["diff"], c["low"], c["high"])
    rows, heads, seps = layout([(None, [(C.DEV_SHORT[t], t) for t in C.DEV_TESTS])])

    fig, ax = plt.subplots(figsize=(3.3, 1.45))
    # the weak-agent test had no pre-registered margin (claim margin = None); drawn against the same line
    panel(ax, rows, heads, seps, C.MARGIN_SUCCESS, "margin −0.10", "left", XL, XL_TICKS, TITLE_L)
    ax.set_xlabel(X_LABEL, labelpad=2)
    row_labels(ax, rows, heads)
    for _, y, t in rows:
        d, lo, hi = claims[t]
        ax.plot([lo, hi], [y, y], color=BLUE, lw=1.1, solid_capstyle="butt", zorder=3)
        ax.plot([d], [y], marker=MK, color=BLUE, mec="white", mew=0.5, ms=4, zorder=4)
        ax.text(hi + 0.012, y, fmt(d), ha="left", va="center", fontsize=FS, color=C.INK2)

    C.check_labels(fig)
    edge_check(fig, (ax,))
    out = C.save(fig, "D4_dev_notworse.pdf")
    for t in C.DEV_TESTS:
        d, lo, hi = claims[t]
        print(f"  {C.DEV_NAME[t]}: diff={d:+.4f} low={lo:+.4f} high={hi:+.4f} margin={X[t]['claim']['margin']}")
    return out


def main():
    C.setup_style()
    print("F4 body:")
    print("  wrote", draw_body())
    print("D4 dev:")
    print("  wrote", draw_dev())


if __name__ == "__main__":
    main()

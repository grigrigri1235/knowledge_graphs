"""F1: pipeline schematic. Rules + Judge (top lane) vs our method (bottom lane).

Boxes and arrows only, no numbers. Full-width figure (about 7.0 x 1.6 in).
One axes covers the whole figure; 1 data unit = 1 inch, so rounded corners stay round.
Blue tint = settled by code ($0). Orange tint = needs an LLM call.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import common as C  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import to_rgb  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

W, H = 6.98, 1.60  # saved with pad 0 -> page = 6.98 in = 504.4 TeX pt, under the 505.89 pt text width
FS = 6.5        # box text
FS_SMALL = 6.0  # notes / sub-lines (paper minimum: 6 pt)
LW = 0.6


def tint(color, a=0.15):
    """Pale tint pre-blended with white (no PDF transparency)."""
    r, g, b = to_rgb(color)
    return (a * r + (1 - a), a * g + (1 - a), a * b + (1 - a))


CODE_FILL, LLM_FILL = tint(C.CODE_COLOR), tint(C.LLM_COLOR)

BOXES = []  # (name, patch, [texts]) for the overlap check
FREE_TEXTS = []  # texts outside boxes


def box(ax, name, x0, y0, w, h, body, title=None, fill="white", edge=None, body_style="normal"):
    """Rounded box with an optional bold first line and a body (manual line breaks)."""
    edge = edge or C.AXIS
    p = FancyBboxPatch((x0, y0), w, h, boxstyle="round,pad=0,rounding_size=0.04",
                       fc=fill, ec=edge, lw=LW, zorder=2)
    ax.add_patch(p)
    cx, cy = x0 + w / 2, y0 + h / 2
    texts = []
    if title is None:
        texts.append(ax.text(cx, cy, body, ha="center", va="center", fontsize=FS, color=C.INK,
                             linespacing=1.15, style=body_style, zorder=3))
    else:
        lh = FS * 1.2 / 72  # one line, in inches
        n_body = body.count("\n") + 1
        top = cy + (1 + n_body) * lh / 2
        texts.append(ax.text(cx, top, title, ha="center", va="top", fontsize=FS, color=C.INK,
                             weight="bold", zorder=3))
        texts.append(ax.text(cx, top - lh, body, ha="center", va="top", fontsize=FS, color=C.INK,
                             linespacing=1.15, style=body_style, zorder=3))
    BOXES.append((name, p, texts))
    return dict(l=x0, r=x0 + w, b=y0, t=y0 + h, cx=cx, cy=cy)


def arrow(ax, p0, p1):
    a = FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=6, lw=LW, color=C.INK2,
                        shrinkA=0, shrinkB=0, zorder=1)
    ax.add_patch(a)


def line(ax, pts):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=C.INK2, lw=LW, solid_capstyle="butt", solid_joinstyle="miter", zorder=1)


def check_layout(fig, ax, log):
    """Text must sit inside its box (>= 2 pt margin); free texts must not touch boxes or texts."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    m = 2 * fig.dpi / 72  # 2 pt in display px
    bad = []
    all_text_bb = []
    for name, p, texts in BOXES:
        bb = p.get_window_extent(r)
        for t in texts:
            tb = t.get_window_extent(r)
            all_text_bb.append((name, tb))
            if tb.x0 < bb.x0 + m or tb.x1 > bb.x1 - m or tb.y0 < bb.y0 + m or tb.y1 > bb.y1 - m:
                bad.append(f"text outside box (margin < 2pt): {name}: {t.get_text()[:30]!r}")
    for name, t in FREE_TEXTS:
        tb = t.get_window_extent(r)
        for bname, p, _ in BOXES:
            if tb.overlaps(p.get_window_extent(r)):
                bad.append(f"free text {name} overlaps box {bname}")
        for oname, ob in all_text_bb:
            if tb.overlaps(ob):
                bad.append(f"free text {name} overlaps text in {oname}")
        all_text_bb.append((name, tb))
    tight = fig.get_tightbbox(r)
    log.append(f"tight bbox (in): {tight.width:.3f} x {tight.height:.3f}")
    log.extend(bad if bad else ["layout check: no overlaps, all box texts inside"])


def main():
    C.setup_style()
    plt.rcParams["savefig.pad_inches"] = 0  # the axes fill the figure; all content is >= 0.02 in inside
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")

    # ---- shared columns (x in inches)
    X_POL, W_POL = 0.98, 0.58
    X_RUL, W_RUL = 1.76, 0.86
    X_MID, X_MID_R = 2.82, 5.80          # judge box spans router + stacked pair
    X_FIN, W_FIN = 6.00, 0.96          # right edge 6.96 = W - 0.02
    W_ROUT = 0.70
    X_STK, X_STK_R = 3.76, 5.62          # stacked pair (code / LLM)
    X_FORK = (X_MID + W_ROUT + X_STK) / 2
    X_MERGE = (X_STK_R + X_FIN) / 2

    # ---- lanes (y in inches); the bottom stack sets the height, so build up from y = 0
    STK_H, LLM_H, STK_GAP = 0.50, 0.40, 0.07  # code box has a title line -> taller than the LLM box
    Y_B = 0.03 + LLM_H / 2                     # LLM box centre
    Y_A = Y_B + LLM_H / 2 + STK_GAP + STK_H / 2  # code box centre
    BOT_CY = (Y_A + Y_B) / 2                   # fork / merge mid-line
    DIVIDER_Y = Y_A + STK_H / 2 + 0.07
    TOP_H = 0.32
    TOP_CY = H - 0.03 - TOP_H / 2

    # ---- lane labels
    t = ax.text(0.02, TOP_CY + 0.05, "Rules + Judge", ha="left", va="bottom", fontsize=7,
                weight="bold", color=C.INK)
    FREE_TEXTS.append(("top label", t))
    t = ax.text(0.02, TOP_CY + 0.03, "(built on\nShieldAgent's code)", ha="left", va="top",
                fontsize=FS_SMALL, color=C.INK2, linespacing=1.15)
    FREE_TEXTS.append(("top sublabel", t))
    t = ax.text(0.02, BOT_CY, C.METHOD_NAME, ha="left", va="center", fontsize=7, weight="bold",
                color=C.INK)
    FREE_TEXTS.append(("bottom label", t))

    ax.plot([0.02, W - 0.02], [DIVIDER_Y, DIVIDER_Y], color=C.GRID, lw=0.5, ls=(0, (3, 2)), zorder=0)

    # ---- top lane: Rules + Judge
    h = TOP_H
    y0 = TOP_CY - h / 2
    t_pol = box(ax, "top policy", X_POL, y0, W_POL, h, "Policy\ntext")
    t_rul = box(ax, "top rules", X_RUL, y0, W_RUL, h, "Rules over\npredicates")
    t_jdg = box(ax, "judge", X_MID, y0, X_MID_R - X_MID, h,
                "At every write: one big LLM judge reads the\nconversation and sets ALL predicates",
                fill=LLM_FILL, edge=C.LLM_COLOR)
    t_fin = box(ax, "top allow", X_FIN, y0, W_FIN, h, "Allow /\nblock")
    t = ax.text(t_jdg["cx"], t_jdg["b"] - 0.03, "long prompt × every check", ha="center", va="top",
                fontsize=FS_SMALL, style="italic", color=C.INK2)
    FREE_TEXTS.append(("judge note", t))
    for a, b in [(t_pol, t_rul), (t_rul, t_jdg), (t_jdg, t_fin)]:
        arrow(ax, (a["r"], TOP_CY), (b["l"], TOP_CY))

    # ---- bottom lane: our method
    h = 0.42
    y0 = BOT_CY - h / 2
    b_pol = box(ax, "bottom policy", X_POL, y0, W_POL, h, "Policy\ntext")
    b_rul = box(ax, "bottom rules", X_RUL, y0, W_RUL, h, "Rules + facts\n(auto-built,\nonce)")
    rh = 0.54
    b_rout = box(ax, "router", X_MID, BOT_CY - rh / 2, W_ROUT, rh, "Each fact\nfrom its\ncheapest\nsource")
    b_code = box(ax, "code", X_STK, Y_A - STK_H / 2, X_STK_R - X_STK, STK_H,
                 "call args · database (replayed) ·\ndatabase + tool log · tool log ·\nmessage structure",
                 title="Code (\\$0)", fill=CODE_FILL, edge=C.CODE_COLOR)
    b_llm = box(ax, "llm", X_STK, Y_B - LLM_H / 2, X_STK_R - X_STK, LLM_H,
                "Tiny yes/no question on 1–2\ncode-picked messages\n(with quote, cached)",
                fill=LLM_FILL, edge=C.LLM_COLOR)
    fh = 0.62
    b_fin = box(ax, "bottom allow", X_FIN, BOT_CY - fh / 2, W_FIN, fh,
                "+ message on how\nto fix (way out\nafter 2 blocks)", title="Allow / block")

    for a, b in [(b_pol, b_rul), (b_rul, b_rout)]:
        arrow(ax, (a["r"], BOT_CY), (b["l"], BOT_CY))
    # fork: router -> code / LLM
    line(ax, [(b_rout["r"], BOT_CY), (X_FORK, BOT_CY)])
    line(ax, [(X_FORK, Y_B), (X_FORK, Y_A)])
    arrow(ax, (X_FORK, Y_A), (b_code["l"], Y_A))
    arrow(ax, (X_FORK, Y_B), (b_llm["l"], Y_B))
    # merge: code / LLM -> allow / block
    line(ax, [(b_code["r"], Y_A), (X_MERGE, Y_A), (X_MERGE, Y_B), (b_llm["r"], Y_B)])
    arrow(ax, (X_MERGE, BOT_CY), (b_fin["l"], BOT_CY))

    log = []
    check_layout(fig, ax, log)
    print("\n".join(log))
    C.check_labels(fig)
    out = C.save(fig, "F1_pipeline.pdf")
    print(f"saved {out}")


if __name__ == "__main__":
    main()

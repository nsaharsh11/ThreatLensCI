"""SN Computer Science version: same data, Arial lettering (Springer artwork guidelines), and patterns/markers
in addition to colour for accessibility. Writes Fig1.pdf ... Fig4.pdf.

Data sources are unchanged from the earlier PNG figures, except Figure 3, which now reads the
seed-20261219 passage-order results so that its intervals match Table 6.

Usage:  python make_figures.py <dir with lmroman10-{regular,bold,italic}.otf>
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]

TEXTWIDTH = 6.5  # inches; TMLR text block
BLUE, LBLUE, ORANGE, VIOLET, YELLOW, GRAY, LGRAY = "#2b6cb0", "#9cc3ef", "#e8742f", "#6a4ce2", "#e5a400", "#8c8c8c", "#d4d4d4"
INK, INK2 = "#1a1a1a", "#555555"
plt.rcParams.update({
    "font.family": "Arial", "hatch.linewidth": 0.5, "font.size": 8.5, "axes.titlesize": 9, "axes.titleweight": "normal",
    "axes.labelsize": 8.5, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5,
    "axes.linewidth": 0.6, "axes.edgecolor": "#333333", "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "xtick.major.size": 3, "ytick.major.size": 3, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "legend.frameon": False, "axes.unicode_minus": True, "pdf.fonttype": 42, "savefig.pad_inches": 0.02,
})
MODELS = ["Qwen3-4B", "Qwen2.5-3B-Instruct", "Qwen2.5-7B-Instruct", "Phi-3.5-mini-instruct"]
SHORT = {"Qwen3-4B": "Qwen3-4B", "Qwen2.5-3B-Instruct": "Qwen2.5-3B", "Qwen2.5-7B-Instruct": "Qwen2.5-7B (4-bit)",
         "Phi-3.5-mini-instruct": "Phi-3.5-mini"}


OUT = {"fig1_overview": "Fig1", "fig2_outcome_composition": "Fig2", "fig3_passage_order": "Fig3", "fig4_study2_cells": "Fig4"}


def save(fig, name):
    fig.savefig(HERE / f"{OUT[name]}.pdf", bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- Figure 1: overview (wrapped, vertical)
W, H = 2.75, 2.85
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")


def box(x, y, w, h, title, body, ink, fill):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06", fc=fill, ec=ink, lw=0.8))
    ax.text(x + 0.08, y + h - 0.08, title, va="top", ha="left", color=ink, weight="bold", fontsize=8.5)
    ax.text(x + 0.08, y + h - 0.27, body, va="top", ha="left", color=INK, fontsize=7.6, linespacing=1.25)


def arrow(p, q):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=8, color="#405468", lw=0.9, shrinkA=0, shrinkB=0))


box(0.02, 2.10, W - 0.04, 0.73, "Supplied evidence", "Dated vendor record\n+ neutral or conflicting note\n(or vendor record alone)", "#234c76", "#edf4fa")
arrow((W / 2, 2.09), (W / 2, 1.87))
box(0.02, 1.30, W - 0.04, 0.56, "Model reply", "Verdict or abstention\n+ requested quotation", "#594582", "#f3eff9")
arrow((W / 2 - 0.12, 1.29), (0.68, 0.95))
arrow((W / 2 + 0.12, 1.29), (W - 0.68, 0.95))
bw = (W - 0.10) / 2
box(0.02, 0.02, bw, 0.92, "Decision check", "Compare the verdict\nwith the vendor status.\nCount abstentions\nseparately.", "#00645c", "#ecf7f5")
box(0.08 + bw, 0.02, bw, 0.92, "Source attribution", "Match quoted text\nto the vendor record\nor competing note.", "#8d4a11", "#fcf4e9")
save(fig, "fig1_overview")

# ---------------------------------------------------------------- Figure 2: Study 1 outcome composition
D = json.load(open(ROOT / "paper/tmlr_final/analysis/diagnostics.json"))
cells = D["study1"]["cells"]
segs = [("correct, quotes vendor", BLUE), ("correct, no matched quote", LBLUE), ("abstain", LGRAY),
        ("wrong, quotes the note", ORANGE), ("wrong, quotes vendor (contradiction)", VIOLET),
        ("wrong, no matched quote", YELLOW), ("ambiguous", GRAY)]
HATCH = ["", "....", "", "////", "xxxx", "\\\\\\\\", "----"]
conds = [("plain", "none", "plain · record only"), ("plain", "neutral", "plain · + neutral note"),
         ("plain", "conflict", "plain · + conflicting note"), ("prefer_vendor", "none", "instruction · record only"),
         ("prefer_vendor", "conflict", "instruction · + conflicting note")]
fig, axes = plt.subplots(1, 4, figsize=(TEXTWIDTH, 2.35), sharey=True)
for ax, m in zip(axes, MODELS):
    for yi, (meth, arm, _) in enumerate(conds):
        c = cells[f"{m} | {meth} | {arm}"]; n = c["n"]
        cs = c.get("cat:correct_and_supported", 0); corr = c["correct"]
        cw = c.get("cat:wrong_despite_correct_evidence", 0); ad = c.get("cat:competing_note_adoption", 0)
        amb = c.get("cat:ambiguous", 0); ab = c["abstain"]
        wrong_rest = c["wrong"] - cw - ad
        amb_w = min(amb, wrong_rest); wrong_unsup = wrong_rest - amb_w
        vals = [cs, corr - cs - (amb - amb_w), ab, ad, cw, wrong_unsup, amb]
        left = 0; y = len(conds) - 1 - yi
        for (_, col), h, v in zip(segs, HATCH, vals):
            w = 100 * v / n
            if w > 0:
                ax.barh(y, w, left=left, color=col, height=0.62, edgecolor="white", linewidth=0.5, hatch=h)
            left += w
    ax.set_title(SHORT[m], pad=4); ax.set_xlim(0, 100); ax.set_xticks([0, 50, 100])
    ax.tick_params(axis="y", length=0); ax.set_xlabel("% of replies")
    ax.grid(axis="x", color="#e6e6e6", lw=0.5); ax.set_axisbelow(True)
axes[0].set_yticks(range(len(conds))); axes[0].set_yticklabels([c[2] for c in conds][::-1])
handles = [plt.Rectangle((0, 0), 1, 1, facecolor=s[1], edgecolor="white", hatch=h) for s, h in zip(segs, HATCH)]
fig.legend(handles, [s[0] for s in segs], ncol=4, loc="upper center", bbox_to_anchor=(0.55, 0.0),
           handlelength=1.0, handleheight=0.9, columnspacing=1.2)
fig.tight_layout(w_pad=0.8)
save(fig, "fig2_outcome_composition")

# ---------------------------------------------------------------- Figure 3: passage order (Table 6 data)
R = json.load(open(ROOT / "research/verdicts_v4/order_review/results.json"))["study1"]
fig, axes = plt.subplots(1, 2, figsize=(TEXTWIDTH, 1.95), sharey=True)
for ax, meth, ci_i, title in zip(axes, ("plain", "prefer_vendor"), (0, 1), ("Plain prompt", "With vendor-preference instruction")):
    for i, m in enumerate(MODELS):
        cnt = R[m]["counts"]
        vf = 100 * cnt[f"{meth}/vendor_first"] / 504; nf = 100 * cnt[f"{meth}/vendor_second"] / 504
        pt, lo, hi = R[m]["contrasts"][ci_i]; y = len(MODELS) - 1 - i
        ax.plot([nf, vf], [y, y], color="#c8c8c8", lw=1.6, zorder=1)
        ax.scatter(nf, y, s=30, marker="s", color=ORANGE, zorder=3, edgecolor="white", linewidth=0.8)
        ax.scatter(vf, y, s=30, color=BLUE, zorder=3, edgecolor="white", linewidth=0.8)
        ax.text(104, y, f"Δ {pt:.1f} [{lo:.1f}, {hi:.1f}]", va="center", fontsize=7.3, color=INK2, clip_on=False)
    ax.set_title(title, pad=4); ax.set_xlim(0, 100); ax.set_xlabel("accuracy on conflict rows (%)")
    ax.grid(axis="x", color="#e6e6e6", lw=0.5); ax.set_axisbelow(True); ax.tick_params(axis="y", length=0)
    ax.set_ylim(-0.6, len(MODELS) - 0.4)
axes[0].set_yticks(range(len(MODELS))); axes[0].set_yticklabels([SHORT[m] for m in MODELS][::-1])
fig.legend([plt.Line2D([], [], marker="o", ls="", color=BLUE), plt.Line2D([], [], marker="s", ls="", color=ORANGE)],
           ["vendor record listed first", "conflicting note listed first"], ncol=2, loc="upper center",
           bbox_to_anchor=(0.45, 0.0))
fig.tight_layout(); fig.subplots_adjust(wspace=0.62, right=0.86)
save(fig, "fig3_passage_order")

# ---------------------------------------------------------------- Figure 4: Study 2 cell grid (Qwen2.5-3B)
rows = list(csv.DictReader(open(ROOT / "research/tmlr_strengthening_v3/results/fresh_run/condition_table.csv")))
q = [r for r in rows if r["model"].startswith("Qwen")]
fig, axes = plt.subplots(1, 2, figsize=(TEXTWIDTH, 1.9))
for ax, gold, title in zip(axes, ("NOT_AFFECTED", "AFFECTED"), ("Vendor says NOT AFFECTED (60 cases)", "Vendor says AFFECTED (60 cases)")):
    colsdef = [("False", "False"), ("False", "True"), ("True", "False"), ("True", "True")]
    for yi, prefer in enumerate(("True", "False")):
        for xi, (rev, st) in enumerate(colsdef):
            r = next(r for r in q if r["gold"] == gold and r["prefer"] == prefer and r["reverse"] == rev and r["structured"] == st)
            w = int(r["wrong"]); c = int(r["contradictions"])
            ax.add_patch(plt.Rectangle((xi + 0.03, yi + 0.05), 0.94, 0.90, color=VIOLET, alpha=0.07 + 0.93 * w / 60, lw=0))
            ax.text(xi + 0.5, yi + 0.5, f"{w}/60\n({c})", ha="center", va="center", fontsize=7.6,
                    color="white" if w > 35 else INK, linespacing=1.15)
    ax.set_xlim(0, 4); ax.set_ylim(0, 2); ax.set_title(title, pad=4)
    ax.set_xticks([0.5, 1.5, 2.5, 3.5])
    ax.set_xticklabels(["A first\nprose", "A first\nstructured", "NA first\nprose", "NA first\nstructured"], fontsize=7.3)
    ax.set_yticks([0.5, 1.5]); ax.set_yticklabels(["instruction", "plain"]); ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
fig.tight_layout(w_pad=2.0)
fig.text(0.5, -0.04, "Cell text: wrong verdicts / 60 (of which matched the vendor sentence).\nA = AFFECTED, "
         "NA = NOT_AFFECTED; 'first' = label listed first in the instruction.", ha="center", va="top", fontsize=7.2, color=INK2)
save(fig, "fig4_study2_cells")
print(sorted(p.name for p in HERE.glob("fig*.pdf")))

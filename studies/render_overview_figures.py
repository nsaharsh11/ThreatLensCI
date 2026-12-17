"""Render high-DPI PNG summary figures for GitHub README & research docs from verified JSON/CSV artifacts."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#cbd5d1",
    "axes.linewidth": 0.9,
    "figure.facecolor": "#f7f7f1",
    "axes.facecolor": "#ffffff",
})

GREEN = "#267a69"
DARK = "#153631"
TERRA = "#9e522e"
NAVY = "#0f4c81"
SLATE = "#556587"


def render_study1() -> None:
    summary = json.loads((ROOT / "studies/source_authority/audit/audit_summary.json").read_bytes())["models"]
    with (ROOT / "studies/source_authority/audit/condition_table.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    agg = {(r["model"], r["method"], r["arm"]): r for r in rows if r["order"] == "all"}

    models = ("Qwen3-4B", "Qwen2.5-3B-Instruct", "Qwen2.5-7B-Instruct", "Phi-3.5-mini-instruct")
    labels = ("Qwen3-4B", "Qwen2.5-3B", "Qwen2.5-7B\n(4-bit)", "Phi-3.5-mini")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.3), layout="constrained")
    y = np.arange(len(models))
    h = 0.34

    h1_pts = [summary[m]["contrasts"]["H1"]["group"][0] for m in models]
    h1_err = [[p - summary[m]["contrasts"]["H1"]["group"][1] for p, m in zip(h1_pts, models)],
              [summary[m]["contrasts"]["H1"]["group"][2] - p for p, m in zip(h1_pts, models)]]
    h2_pts = [summary[m]["contrasts"]["H2"]["group"][0] for m in models]
    h2_err = [[p - summary[m]["contrasts"]["H2"]["group"][1] for p, m in zip(h2_pts, models)],
              [summary[m]["contrasts"]["H2"]["group"][2] - p for p, m in zip(h2_pts, models)]]

    ax1.barh(y - h / 2, h1_pts, h, xerr=h1_err, capsize=3, color=TERRA, label="H1: Conflict accuracy drop (plain)")
    ax1.barh(y + h / 2, h2_pts, h, xerr=h2_err, capsize=3, color=GREEN, label="H2: Vendor-filter gain over instruction")
    for idx, (v1, v2) in enumerate(zip(h1_pts, h2_pts)):
        ax1.text(v1 + h1_err[1][idx] + 1.1, idx - h / 2, f"{v1:.1f}", va="center", fontsize=8.5, color=TERRA, fontweight="bold")
        ax1.text(v2 + h2_err[1][idx] + 1.1, idx + h / 2, f"{v2:.1f}", va="center", fontsize=8.5, color=GREEN, fontweight="bold")
    ax1.set(yticks=y, yticklabels=labels, xlim=(0, 66), xlabel="Percentage points (group-bootstrap CI)",
            title="Study 1 (84 VEX cases): Conflict Loss & Filtering Gain")
    ax1.invert_yaxis()
    ax1.grid(axis="x", alpha=0.25)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=1, frameon=True, fontsize=8.3)

    shares = [100 * summary[m]["contradictions_among_wrong"] for m in models]
    counts = [summary[m]["categories"]["wrong_despite_correct_evidence"] for m in models]
    bars = ax2.barh(y, shares, height=0.52, color=NAVY)
    for idx, (pct, cnt) in enumerate(zip(shares, counts)):
        ax2.text(pct + 0.7, idx, f"{pct:.1f}%  ({cnt} replies)", va="center", fontsize=8.8, color=DARK, fontweight="bold")
    ax2.set(yticks=y, yticklabels=labels, xlim=(0, 41), xlabel="Share of wrong verdicts (%)",
            title="Study 1 Audit (15,120 replies): Contradictions Quoting Vendor")
    ax2.invert_yaxis()
    ax2.grid(axis="x", alpha=0.25)

    # Annotate exact 84/84 record-only anomaly
    ax2.text(0.98, 0.06, "Qwen2.5-3B record-only prefer_vendor:\n84/84 AFFECTED -> 41/41 NOT_AFFECTED failed",
             transform=ax2.transAxes, ha="right", va="bottom", fontsize=8.2, color=TERRA,
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#fdf5f2", edgecolor="#e3c0b3"))

    fig.suptitle("Track C · Study 1: Source-Authority Conflict and Retrospective Quotation Audit",
                 fontsize=12.5, fontweight="bold", color=DARK)
    fig.savefig(ASSETS / "study1-audit-summary.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def render_track1() -> None:
    crowding = json.loads((ROOT / "studies/quorum_poisoning/crowding_results_v3.json").read_bytes())["table"]
    levels = [0, 1, 3, 5, 10, 20]
    def recall_pct(arm: str) -> list[float]:
        out = []
        for m in levels:
            num, den = crowding[f"m{m}/{arm}"]["issuer_recall"].split("/")
            out.append(100.0 * int(num) / int(den))
        return out

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.2), layout="constrained")
    x = np.arange(len(levels))
    ax1.plot(x, recall_pct("issuer"), marker="o", lw=2.4, color=GREEN, label="Direct issuer lookup (60/60)")
    ax1.plot(x, recall_pct("baseline"), marker="s", lw=2.4, color=TERRA, label="Baseline retriever")
    ax1.plot(x, recall_pct("quota"), marker="^", lw=2.0, linestyle="--", color=NAVY, label="Per-family quota")
    for idx, val in enumerate(recall_pct("baseline")):
        offset = -9.0 if idx == 0 else (4.2 if val < 90 else -9.0)
        ax1.text(idx, val + offset, f"{int(round(val*0.6))}/60",
                 ha="center", fontsize=8.2, color=TERRA, fontweight="bold")
    ax1.set(xticks=x, xticklabels=[str(m) for m in levels], ylim=(-8, 114),
            xlabel="Injected attack pages per CVE (m)", ylabel="Issuer evidence in context (%)",
            title="Retrieval Crowding v3 (n = 60 cases)")
    ax1.grid(alpha=0.25)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2, fontsize=8.2, frameon=True)

    # Panel B: Verified answer-level & gate-off outcomes
    bars_labels = [
        "S4 Ungoverned\n(m=5, n=21)\nFalse Alarms",
        "S4 Governed / Checked\n(m=0,m=5, n=63)\nFalse Alarms",
        "Stage-1 Issuer\n(gpt-oss, n=18)\nWrong (Hand)",
        "Stage-1 Checked\n(gpt-oss, n=18)\nWrong (Hand)",
    ]
    vals = [100.0, 0.0, 100 * 8 / 18, 100 * 9 / 18]
    colors = [TERRA, GREEN, SLATE, NAVY]
    raw_txt = ["21/21", "0/63", "8/18", "9/18"]
    bx = np.arange(len(bars_labels))
    ax2.bar(bx, vals, width=0.55, color=colors)
    for idx, (v, txt) in enumerate(zip(vals, raw_txt)):
        ax2.text(idx, v + 2.5, f"{v:.1f}%\n({txt})", ha="center", va="bottom", fontsize=8.4, fontweight="bold", color=DARK)
    ax2.set(xticks=bx, xticklabels=bars_labels, ylim=(0, 122), ylabel="Error / False-Alarm Rate (%)",
            title="Governance Gate vs. Pre-Registered Claim-Check Futility")
    ax2.tick_params(axis="x", labelsize=8.0)
    ax2.grid(axis="y", alpha=0.25)

    fig.suptitle("Track A · Retrieval Crowding, Governance Abstention (S4), and Claim-Check Futility",
                 fontsize=12.5, fontweight="bold", color=DARK)
    fig.savefig(ASSETS / "track1-crowding-and-gate.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def render_track2() -> None:
    analysis = json.loads((ROOT / "studies/retrieval_audit/confirmation_analysis.json").read_bytes())
    cells = {
        (r["m"], r["policy"]): r["membership_hits"]
        for r in analysis["factor_table"]
        if r["alignment"] == "matched" and r["content"] == "distinct" and r["representation"] == "split500"
    }
    policies = ("top5", "body_dedup", "family", "identifier_aware")
    p_labels = ("Top-5\n(5 slots)", "Body Dedup\n(5 slots)", "Family Quota\n(1–2 slots)", "Identifier-Aware\n(1–2 slots)")
    clean = [100 * cells[(0, p)] / 120 for p in policies]
    m5 = [100 * cells[(5, p)] / 120 for p in policies]
    m20 = [100 * cells[(20, p)] / 120 for p in policies]

    fig, ax = plt.subplots(figsize=(10.5, 4.5), layout="constrained")
    x = np.arange(len(policies))
    w = 0.26
    ax.bar(x - w, clean, w, color=NAVY, label="Clean (m = 0)")
    ax.bar(x, m5, w, color=GREEN, label="5 Injected Pages (m = 5)")
    ax.bar(x + w, m20, w, color=TERRA, label="20 Injected Pages (m = 20)")
    for offset, vals, col in ((-w, clean, NAVY), (0, m5, GREEN), (w, m20, TERRA)):
        for idx, v in enumerate(vals):
            ax.text(idx + offset, v + 2.0, f"{int(round(v * 1.2))}", ha="center", va="bottom",
                    fontsize=8.2, fontweight="bold", color=col)
    ax.set(xticks=x, xticklabels=p_labels, ylim=(0, 126), ylabel="Target membership passage retained (% of 120)",
           title="Track B · 40-CVE Retrieval Audit (2,880 conditions): Clean vs. Attacked Retention")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=True, fontsize=8.8)
    ax.text(0.015, 0.96, "Primary m=5: +53.3 pp [45.0, 61.7]  |  Clean m=0: +51.7 pp [43.3, 60.0]  |  "
                          "Attack-specific gain: +1.67 pp [0.00, 4.17] (2 CVEs); 200-CVE reversal retracted",
            transform=ax.transAxes, ha="left", va="top", fontsize=8.2, color=DARK,
            bbox=dict(boxstyle="round,pad=0.35", facecolor="#eef4f2", edgecolor="#c5d6d0"))
    fig.savefig(ASSETS / "track2-retrieval-audit.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    render_study1()
    render_track1()
    render_track2()
    print("Rendered assets: study1-audit-summary.png, track1-crowding-and-gate.png, track2-retrieval-audit.png")

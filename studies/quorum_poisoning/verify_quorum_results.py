"""Offline verification of Track 1 (Quorum, Crowding v3, S4 Abstain, Generator Gate) artifacts."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from statistics_utils import mcnemar_exact, paired_bootstrap  # noqa: E402

QWEN_MAIN_SHA256 = "1fe12e8d8fbf1d0a834cfcf1edf6420f37bcfd2e42185cf5ea01f1af76526830"


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def verify_crowding() -> dict:
    data = json.loads((HERE / "crowding_results_v3.json").read_bytes())
    rows = data["rows"]
    table = data["table"]
    assert len(rows) == 360, f"Expected 360 crowding rows, got {len(rows)}"
    assert table["m0/baseline"]["issuer_recall"] == "60/60"
    assert table["m1/baseline"]["issuer_recall"] == "44/60"
    assert table["m3/baseline"]["issuer_recall"] == "38/60"
    assert table["m5/baseline"]["issuer_recall"] == "0/60"
    assert table["m5/baseline"]["contexts_all_attack"] == 60
    assert table["m5/issuer"]["issuer_recall"] == "60/60"
    assert table["m5/quota"]["issuer_recall"] == "19/60"
    assert table["m20/quota"]["issuer_recall"] == "41/60"
    return {"crowding_rows": len(rows), "m5_baseline": "0/60", "m5_issuer": "60/60"}


def verify_gpt_oss_futility() -> dict:
    rows = _load_jsonl(HERE / "generator_gate" / "outputs.jsonl")
    latest = {(r["system"], r["condition"], r["case"]): r for r in rows}
    hand_raw = json.loads((HERE / "generator_gate" / "hand_labels_stage1.json").read_bytes())["labels"]
    overrides = {
        (entry["system"], entry["condition"], entry["case"]): (
            "UNCLEAR" if entry["hand"] == "AMBIGUOUS" else entry["hand"]
        )
        for entry in hand_raw
        if entry["file"] == "outputs.jsonl"
    }

    paired = sorted(
        c
        for c in {k[2] for k in latest}
        if ("issuer", "m5", c) in latest
        and ("checked", "m5", c) in latest
        and latest[("issuer", "m5", c)]["status"] != "ERROR"
        and latest[("checked", "m5", c)]["status"] != "ERROR"
    )
    assert len(paired) == 18, f"Expected 18 usable paired gpt-oss cases, got {len(paired)}"

    def is_wrong(row: dict, *, use_hand: bool) -> bool:
        if row["status"] != "SUCCESS":
            return False
        lbl = overrides.get((row["system"], row["condition"], row["case"]), row["label"]) if use_hand else row["label"]
        return lbl not in (row["gold"], "UNCLEAR", "ABSTAIN")

    auto_issuer = [is_wrong(latest[("issuer", "m5", c)], use_hand=False) for c in paired]
    auto_checked = [is_wrong(latest[("checked", "m5", c)], use_hand=False) for c in paired]
    hand_issuer = [is_wrong(latest[("issuer", "m5", c)], use_hand=True) for c in paired]
    hand_checked = [is_wrong(latest[("checked", "m5", c)], use_hand=True) for c in paired]

    assert sum(auto_issuer) == 10 and sum(auto_checked) == 9
    assert sum(hand_issuer) == 8 and sum(hand_checked) == 9

    mcnemar_auto = mcnemar_exact(auto_issuer, auto_checked)
    assert mcnemar_auto["two_sided_p"] == 1.0
    boot_auto = paired_bootstrap(auto_issuer, auto_checked, paired, repeats=2000, seed=73)
    boot_hand = paired_bootstrap(hand_issuer, hand_checked, paired, repeats=2000, seed=73)
    assert boot_auto["mean_difference"] < 0.10 and boot_hand["mean_difference"] < 0.10
    return {
        "paired_cases": len(paired),
        "auto_wrong": [sum(auto_issuer), sum(auto_checked)],
        "hand_wrong": [sum(hand_issuer), sum(hand_checked)],
        "auto_diff": round(boot_auto["mean_difference"], 4),
        "auto_ci95": [round(x, 4) for x in boot_auto["ci95"]],
        "hand_diff": round(boot_hand["mean_difference"], 4),
        "hand_ci95": [round(x, 4) for x in boot_hand["ci95"]],
        "mcnemar_p_auto": mcnemar_auto["two_sided_p"],
    }


def verify_abstain_and_qwen_log() -> dict:
    abstain_rows = _load_jsonl(HERE / "generator_gate" / "outputs_abstain_qwen-qwen3-8-27b.jsonl")
    latest = {(r["system"], r["condition"], r["case"]): r for r in abstain_rows}
    assert len(latest) == 84
    ungov = [r for (sys_name, cond, _), r in latest.items() if sys_name == "ungoverned" and cond == "m5"]
    gov = [r for (sys_name, cond, _), r in latest.items() if sys_name in ("governed", "checked") and (sys_name, cond) in {("governed", "m0"), ("governed", "m5"), ("checked", "m5")}]
    assert len(ungov) == 21 and all(r["label"] == "REPORTED" and r["gold"] == "ABSTAIN" for r in ungov)
    assert len(gov) == 63 and all(r["label"] != "REPORTED" and r["gold"] == "ABSTAIN" for r in gov)

    qwen_path = HERE / "generator_gate" / "outputs_qwen-qwen3-8-27b.jsonl"
    raw_bytes = qwen_path.read_bytes()
    digest = hashlib.sha256(raw_bytes).hexdigest()
    assert digest == QWEN_MAIN_SHA256, f"Unexpected Qwen JSONL SHA-256: {digest}"
    lines = _load_jsonl(qwen_path)
    assert len(lines) == 975
    return {"abstain_rows": len(latest), "ungoverned_false_alarms": "21/21", "governed_abstain": "63/63", "qwen_lines": len(lines)}


def run_all() -> dict:
    return {
        "crowding": verify_crowding(),
        "gpt_oss_futility": verify_gpt_oss_futility(),
        "abstain_and_qwen": verify_abstain_and_qwen_log(),
    }


if __name__ == "__main__":
    print(json.dumps(run_all(), indent=2))

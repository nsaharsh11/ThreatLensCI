"""Master offline verification suite for the ThreatLens Cybersecurity Research Portfolio.

Runs without network access, API keys, or model weights:
  1. Study 2 frozen lock & 1,920-row SHA-256 replay (replay.py)
  2. Unit & integration tests (test_release.py, tests/test_*.py)
  3. Track 2 40-CVE retrieval selector audit (Python + Node.js if available)
  4. Release hygiene & blinding scan (no credentials, local paths, or blinded review keys)
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

FORBIDDEN_FILENAMES = {
    ".env",
    ".audit_hash_key",
    "review_key.csv",
    "fresh_reader_key.csv",
    "local_key.csv",
    "response_audit.csv",
}
SECRET_PATTERNS = (
    re.compile(rb"gsk_[A-Za-z0-9]{20,}"),
    re.compile(rb"sk-[A-Za-z0-9]{20,}"),
    re.compile(rb"hf_[A-Za-z0-9]{20,}"),
    re.compile(rb"LLM_API_KEY\s*=\s*(?!your_api_key_here)[A-Za-z0-9_-]{12,}"),
)
LOCAL_PATH_PATTERNS = (
    re.compile(rb"[A-Za-z]:\\\\Users\\\\"),
    re.compile(rb"[A-Za-z]:/Users/"),
    re.compile(rb"E:\\\\Rag\\\\", re.I),
    re.compile(rb"E:/Rag/", re.I),
)


def run_step(label: str, cmd: list[str]) -> None:
    print(f"\n==> {label}")
    subprocess.run(cmd, cwd=ROOT, check=True)


def hygiene_scan() -> None:
    print("\n==> Hygiene & blinding invariant scan")
    binary_exts = {".zip", ".pdf", ".png", ".jpg", ".svg"}
    checked = 0
    for path in ROOT.rglob("*"):
        if ".git" in path.parts or "__pycache__" in path.parts or ".pytest_cache" in path.parts:
            continue
        if not path.is_file():
            continue
        if path.name in FORBIDDEN_FILENAMES or "author_key_DO_NOT_SEND" in path.parts:
            raise AssertionError(f"Forbidden sensitive or unblinding file present: {path.relative_to(ROOT)}")
        if path.suffix.lower() in binary_exts or path == Path(__file__).resolve():
            continue
        data = path.read_bytes()
        for pat in SECRET_PATTERNS:
            if pat.search(data):
                raise AssertionError(f"Potential secret pattern in {path.relative_to(ROOT)}")
        for pat in LOCAL_PATH_PATTERNS:
            if pat.search(data):
                raise AssertionError(f"Local workstation path found in {path.relative_to(ROOT)}")
        checked += 1
    print(f"Hygiene scan passed across {checked} text/JSON/code files.")


def main() -> None:
    py = sys.executable
    run_step("Study 2 frozen SHA-256 replay", [py, "-B", "replay.py"])
    run_step("Core Python unittest suite (Study 2 + Governance + Quorum + Study 1)", [py, "-B", "-m", "unittest", "discover", "-v"])
    run_step("Track 2 retrieval audit (Python projection & authority-only check)", [py, "-B", "studies/retrieval_audit/acceptance_review/verify.py"])
    run_step("Track 2 robustness & leave-one-CVE-out audit", [py, "-B", "studies/retrieval_audit/acceptance_review/robustness/test_audit.py"])

    node = shutil.which("node")
    if node:
        run_step("Track 2 slot-matched controls (Node.js)", [node, "studies/retrieval_audit/acceptance_review/matched/test.js"])
        run_step("Track 2 passage locality decomposition (Node.js)", [node, "studies/retrieval_audit/acceptance_review/locality/test.cjs"])
        run_step("Track 2 standalone demo verifier (Node.js)", [node, "studies/retrieval_audit/demo/verify.js"])
    else:
        print("\n[SKIP] Node.js not found on PATH; skipping Node Track 2 checks.")

    hygiene_scan()
    print("\nALL VERIFICATION CHECKS PASSED.")


if __name__ == "__main__":
    main()

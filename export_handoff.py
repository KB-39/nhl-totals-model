# export_handoff.py
import os
import glob
import config


def _read_chunk(path, max_lines=None):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()
    total = len(lines)
    if max_lines and total > max_lines:
        kept = lines[:max_lines]
        note = f"# [TRUNCATED to first {max_lines} of {total} lines]\n"
        content = note + "".join(kept)
    else:
        content = "".join(lines)
    return f"--- START OF FILE {path} ---\n{content.rstrip()}\n"


def build_context_bundle():
    os.makedirs(config.DOCS_DIR, exist_ok=True)
    chunks = []

    core_docs = ["HANDOFF.md", os.path.join(config.DOCS_DIR, "STATE.md"), "README.md", "requirements.txt", "pytest.ini"]
    for p in core_docs:
        c = _read_chunk(p)
        if c:
            chunks.append(c)

    py_files = sorted(glob.glob("*.py") + glob.glob("tests/*.py"))
    for p in py_files:
        c = _read_chunk(p)
        if c:
            chunks.append(c)

    wf_files = sorted(glob.glob(".github/workflows/*.yml") + glob.glob(".github/workflows/*.yaml"))
    for p in wf_files:
        c = _read_chunk(p)
        if c:
            chunks.append(c)

    for p in sorted(glob.glob(os.path.join(config.REPORTS_DIR, "*.md"))):
        c = _read_chunk(p, max_lines=120)
        if c:
            chunks.append(c)

    for p in sorted(glob.glob(os.path.join(config.DATA_DIR, "*.csv"))):
        c = _read_chunk(p, max_lines=4)
        if c:
            chunks.append(c)

    out_path = os.path.join(config.DOCS_DIR, "AI_CONTEXT_BUNDLE.txt")
    bundle_text = "\n".join(chunks)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(bundle_text)

    # Also build two compact code-only splits (~35 KB each) so AI chats never truncate at project.py
    part1_files = core_docs + [
        "archive.py", "audit_pipeline.py", "audit_system.py", "config.py",
        "dailyfaceoff.py", "dataset.py", "features.py", "forward_log.py",
        "goalies.py", "historical_backtest.py", "main.py", "market_lines.py",
    ]
    part2_files = [
        "model.py", "nhl_api.py", "project.py", "signals.py", "skaters.py",
        "team_ratings.py", "teams.py", "tests/test_phase0.py",
    ] + wf_files

    p1_text = "\n".join(c for c in (_read_chunk(p) for p in part1_files) if c)
    p2_text = "\n".join(c for c in (_read_chunk(p) for p in part2_files) if c)

    with open(os.path.join(config.DOCS_DIR, "AI_CODE_PART1.txt"), "w", encoding="utf-8") as f:
        f.write(p1_text)
    with open(os.path.join(config.DOCS_DIR, "AI_CODE_PART2.txt"), "w", encoding="utf-8") as f:
        f.write(p2_text)

    kb = round(len(bundle_text.encode("utf-8")) / 1024.0, 1)
    return {"status": "GREEN", "path": out_path, "size_kb": kb}


if __name__ == "__main__":
    print(build_context_bundle())

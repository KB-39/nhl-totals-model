# export_handoff.py
import os
import glob
import config


def build_context_bundle():
    os.makedirs(config.DOCS_DIR, exist_ok=True)
    out_path = os.path.join(config.DOCS_DIR, "AI_CONTEXT_BUNDLE.txt")
    chunks = []

    def add_text_file(path, max_lines=None):
        if not os.path.exists(path):
            return
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
        total = len(lines)
        if max_lines and total > max_lines:
            kept = lines[:max_lines]
            note = f"# [TRUNCATED to first {max_lines} of {total} lines]\n"
            content = note + "".join(kept)
        else:
            content = "".join(lines)
        chunks.append(f"--- START OF FILE {path} ---\n{content.rstrip()}\n")

    # 1. Core docs & config
    for p in ["HANDOFF.md", os.path.join(config.DOCS_DIR, "STATE.md"), "README.md", "requirements.txt", "pytest.ini"]:
        add_text_file(p)

    # 2. All Python files
    py_files = sorted(glob.glob("*.py") + glob.glob("tests/*.py"))
    for p in py_files:
        add_text_file(p)

    # 3. GitHub Workflows
    wf_files = sorted(glob.glob(".github/workflows/*.yml") + glob.glob(".github/workflows/*.yaml"))
    for p in wf_files:
        add_text_file(p)

    # 4. Reports (capped at 120 lines)
    for p in sorted(glob.glob(os.path.join(config.REPORTS_DIR, "*.md"))):
        add_text_file(p, max_lines=120)

    # 5. Data CSVs (header + 3 rows only)
    for p in sorted(glob.glob(os.path.join(config.DATA_DIR, "*.csv"))):
        add_text_file(p, max_lines=4)

    bundle_text = "\n".join(chunks)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(bundle_text)

    kb = round(len(bundle_text.encode("utf-8")) / 1024.0, 1)
    return {"status": "GREEN", "path": out_path, "size_kb": kb}


if __name__ == "__main__":
    print(build_context_bundle())

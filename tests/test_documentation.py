from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


def test_local_markdown_links_resolve() -> None:
    files = [
        ROOT / "README.md",
        ROOT / "examples" / "README.md",
        ROOT / "docs" / "USER_GUIDE.md",
        ROOT / "docs" / "BUILDING.md",
        ROOT / "docs" / "PRIVACY.md",
    ]
    missing: list[str] = []
    for document in files:
        for raw_target in MARKDOWN_LINK.findall(document.read_text(encoding="utf-8")):
            target = raw_target.strip("<>").split("#", 1)[0]
            if not target or "://" in target or target.startswith("mailto:"):
                continue
            if not (document.parent / target).resolve().exists():
                missing.append(f"{document.relative_to(ROOT)} -> {target}")
    assert missing == []


def test_academic_record_is_english_and_contains_reproducibility_sections() -> None:
    text = (ROOT / "ACADEMIC_METHODS_AND_PROMPTS.md").read_text(encoding="utf-8")
    assert "Exact Qwen VoiceDesign prompts" in text
    assert "FFmpeg signal chain" in text
    assert "Limitations and threats to validity" in text
    assert "Reproducibility checklist" in text


def test_readme_presents_a_general_purpose_app_and_examples() -> None:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "RTAI Jingle is for everyone" in text
    assert "does not force a station name" in text
    assert "Four example workflows" in text
    assert text.count("examples/") >= 6


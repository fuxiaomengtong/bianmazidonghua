from __future__ import annotations

from pathlib import Path
from typing import Any

from .paths import AppPaths


REQUIRED_WIKI_PAGES = {
    "index.md": ("# Knowledge Wiki",),
    "log.md": ("# Project Log",),
    "open_coding_style_rules.md": ("## Current Preference", "## New Rules This Round"),
    "open_coding_standard_v2.md": ("## 三、核心原则", "## 十四、给 Codex 的一句执行说明"),
    "axial_coding_style_rules.md": ("## Current Preference", "## New Rules This Round"),
    "axial_coding_standard_v2.md": ("## 三、轴心编码的核心原则", "## 十四、给 Codex 的一句执行说明"),
    "selective_coding_style_rules.md": ("## Current Preference", "## New Rules This Round"),
    "selective_coding_standard_v2.md": ("## 三、选择性编码的核心原则", "## 十四、给 Codex 的一句执行说明"),
    "boundary_cases.md": ("# Boundary Cases",),
    "counterexamples.md": ("# Counterexamples",),
    "current_storyline_candidates.md": ("# Current Storyline Candidates",),
    "cross_interview_comparisons.md": ("# Cross-Interview Comparisons", "## Purpose"),
    "category_evolution_memos.md": ("# Category Evolution Memos", "## Purpose"),
    "negative_cases.md": ("# Negative Cases", "## Purpose"),
    "saturation_tracker.md": ("# Saturation Tracker", "## Purpose"),
    "researcher_decisions.md": ("# Researcher Decisions", "## Purpose"),
    "transcript_role_inference_rules.md": ("# Transcript Role Inference Rules", "## Current Strategy"),
    "few_shot_cases.md": ("# Few-Shot Cases",),
    "stale_dependency_notes.md": ("# Stale Dependency Notes", "## Selective Rounds"),
    "missing_artifacts.md": ("# Missing Artifacts",),
}


def _wiki_pages(paths: AppPaths) -> list[Path]:
    return sorted(path for path in paths.wiki_dir.glob("*.md") if path.is_file())


def query_wiki(paths: AppPaths, query: str) -> list[dict[str, Any]]:
    needles = [token for token in query.lower().split() if token]
    if not needles and query.strip():
        needles = [query.lower()]

    hits: list[dict[str, Any]] = []
    for path in _wiki_pages(paths):
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            lowered = line.lower()
            score = sum(1 for needle in needles if needle in lowered)
            if score:
                hits.append(
                    {
                        "page": path.name,
                        "line": line_no,
                        "text": line.strip(),
                        "score": score,
                    }
                )
    hits.sort(key=lambda item: (-int(item["score"]), str(item["page"]), int(item["line"])))
    return hits


def lint_wiki(paths: AppPaths) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    for page_name, headings in REQUIRED_WIKI_PAGES.items():
        path = paths.wiki_dir / page_name
        if not path.exists():
            issues.append({"severity": "error", "page": page_name, "message": "missing page"})
            continue
        text = path.read_text(encoding="utf-8")
        for heading in headings:
            if heading not in text:
                issues.append({"severity": "warning", "page": page_name, "message": f"missing heading: {heading}"})
    return issues

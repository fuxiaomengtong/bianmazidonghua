from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from .paths import AppPaths
from .storage import IndexStore, load_json
from .style import StageStyleContext

ACCEPTED_LEARNING_DECISIONS = {"accept", "accepted", "learnable", "learnable_with_note", "yes"}


def _row_id(stage: str, row: dict[str, Any], fallback: int = 0) -> str:
    for key in (
        "segment_id",
        "axial_code_id",
        "selective_code_id",
        "open_code_id",
        "source_diff_id",
    ):
        value = str(row.get(key, "")).strip()
        if value:
            return value
    return f"{stage}_learning_{fallback + 1:03d}"


def _auto_value(stage: str, row: dict[str, Any]) -> str:
    keys = {
        "open": ("auto_open_code", "open_code_label"),
        "axial": ("auto_axial_label", "auto_definition", "axial_label"),
        "selective": ("auto_storyline_label", "auto_storyline_summary", "storyline_label"),
    }.get(stage, ())
    return " | ".join(str(row.get(key, "")).strip() for key in keys if str(row.get(key, "")).strip()) or "(blank)"


def _human_value(stage: str, row: dict[str, Any]) -> str:
    keys = {
        "open": ("human_open_code", "open_code_label"),
        "axial": ("human_axial_label", "human_definition", "axial_label"),
        "selective": ("human_storyline_label", "human_storyline_summary", "storyline_label"),
    }.get(stage, ())
    return " | ".join(str(row.get(key, "")).strip() for key in keys if str(row.get(key, "")).strip()) or "(blank)"


def _learning_type(stage: str, row: dict[str, Any]) -> str:
    recommendation = str(row.get("learning_recommendation", "")).strip()
    change_type = str(row.get("detected_change_type") or row.get("change_type") or "").strip()
    if recommendation in {"memo_only", "unchanged"} or change_type == "unchanged":
        return "reference_case"
    if recommendation == "hold_for_human_review":
        return "researcher_decision"
    if stage == "axial":
        return "analytic_preference"
    if stage == "selective":
        return "analytic_preference"
    return "style_rule"


def _scope(row: dict[str, Any]) -> str:
    recommendation = str(row.get("learning_recommendation", "")).strip()
    decision = str(row.get("human_learning_decision", "")).strip().lower()
    if decision in ACCEPTED_LEARNING_DECISIONS:
        return "batch"
    if recommendation in {"learnable", "learnable_with_note"}:
        return "batch"
    return "local"


def _expected_generation_effect(stage: str, row: dict[str, Any]) -> str:
    change_type = str(row.get("detected_change_type") or row.get("change_type") or "style preference").strip()
    if stage == "open":
        return f"Weakly guide open coding toward {change_type} while preserving new candidate codes."
    if stage == "axial":
        return f"Weakly guide axial coding toward mechanism and boundary-aware use of {change_type}."
    if stage == "selective":
        return f"Weakly guide selective coding toward candidate storylines, process notes, and tension retention for {change_type}."
    return f"Weakly guide generation with {change_type}."


def _overfit_risk(row: dict[str, Any]) -> str:
    evidence_count = int(row.get("evidence_count") or 1)
    if evidence_count <= 1:
        return "Single-source signal; use as a style anchor, not label mapping."
    return "Repeated signal; still avoid copying labels without local evidence."


def _recommendation_bucket(row: dict[str, Any]) -> str:
    recommendation = str(row.get("learning_recommendation", "")).strip()
    if recommendation == "learnable":
        return "recommended"
    if recommendation == "learnable_with_note":
        return "candidate"
    return "not_recommended"


def _card(stage: str, row: dict[str, Any], index: int) -> list[str]:
    learning_id = _row_id(stage, row, index)
    change_type = str(row.get("detected_change_type") or row.get("change_type") or "(none)").strip()
    note = str(row.get("learning_note") or row.get("change_explanation") or "").strip() or "(none)"
    decision = str(row.get("human_learning_decision", "")).strip() or "(pending)"
    return [
        f"### {learning_id}",
        f"- learning_type: {_learning_type(stage, row)}",
        f"- scope: {_scope(row)}",
        f"- change_type: {change_type}",
        f"- auto: {_auto_value(stage, row)}",
        f"- human: {_human_value(stage, row)}",
        f"- proposed_learning: {note}",
        f"- overfit_risk: {_overfit_risk(row)}",
        f"- expected_generation_effect: {_expected_generation_effect(stage, row)}",
        f"- human_learning_decision: {decision}",
        "",
    ]


def build_learning_review_packet(stage: str, artifact_id: str, rows: list[dict[str, Any]]) -> str:
    """Render a human-readable audit packet for candidate learning items.

    This packet does not modify coding outputs. It only makes the learning
    candidates easier to inspect before they enter the persistent wiki layer.
    """

    buckets = {
        "recommended": ("## Recommended to learn", []),
        "candidate": ("## Keep as candidate", []),
        "not_recommended": ("## Not recommended for learning", []),
    }
    for index, row in enumerate(rows):
        buckets[_recommendation_bucket(row)][1].extend(_card(stage, row, index))

    lines = [
        "# Learning Review Packet",
        "",
        f"- Stage: {stage}",
        f"- Artifact: {artifact_id}",
        "- Purpose: audit learning candidates only; this is not a review mechanism for current coding outputs.",
        "",
    ]
    for _, (heading, body) in buckets.items():
        lines.extend([heading, ""])
        lines.extend(body or ["- No items.", ""])
    return "\n".join(lines).rstrip() + "\n"


def _load_review_rows(path_str: str) -> list[dict[str, Any]]:
    path = Path(path_str)
    if not path.exists():
        return []
    rows = load_json(path, [])
    return rows if isinstance(rows, list) else [rows]


def _review_sources(store: IndexStore) -> list[tuple[str, str, str, list[dict[str, Any]]]]:
    sources: list[tuple[str, str, str, list[dict[str, Any]]]] = []
    for item in store.open_codes():
        path = str(item.get("open_learning_review_json_path", "")).strip()
        if path:
            sources.append(("open", str(item.get("interview_id", "")), path, _load_review_rows(path)))
    for item in store.axial_codes():
        path = str(item.get("axial_learning_review_json_path", "")).strip()
        if path:
            sources.append(("axial", str(item.get("round_id", "")), path, _load_review_rows(path)))
    for item in store.selective_codes():
        path = str(item.get("selective_learning_review_json_path", "")).strip()
        if path:
            sources.append(("selective", str(item.get("round_id", "")), path, _load_review_rows(path)))
    return sources


def build_knowledge_change_preview(paths: AppPaths, store: IndexStore) -> str:
    del paths
    will_add: list[str] = []
    will_skip: list[str] = []
    high_risk: list[str] = []
    for stage, artifact_id, source_path, rows in _review_sources(store):
        for index, row in enumerate(rows):
            item_id = _row_id(stage, row, index)
            decision = str(row.get("human_learning_decision", "")).strip().lower()
            line = f"- {stage}/{artifact_id}/{item_id} from `{source_path}`"
            if decision in ACCEPTED_LEARNING_DECISIONS:
                will_add.append(f"{line}: accepted as {_learning_type(stage, row)} ({_scope(row)})")
                if int(row.get("evidence_count") or 1) <= 1:
                    high_risk.append(f"{line}: single-source accepted item; keep influence weak.")
            else:
                will_skip.append(f"{line}: No human learning decision, so it will not enter active wiki learning.")

    lines = [
        "# Knowledge Change Preview",
        "",
        "This preview shows what confirmed learning reviews would contribute to the wiki.",
        "It does not change formal coding outputs.",
        "",
        "## Will add",
        "",
        *(will_add or ["- No human-confirmed learning items ready to add."]),
        "",
        "## Will skip",
        "",
        *(will_skip or ["- No unconfirmed learning items found."]),
        "",
        "## High risk changes",
        "",
        *(high_risk or ["- No high-risk confirmed changes detected."]),
    ]
    return "\n".join(lines).rstrip() + "\n"


def build_knowledge_influence_report(
    stage: str,
    artifact_id: str,
    style_context: StageStyleContext | None,
    generated_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    note_keys = ("open_code_notes", "mechanism_summary", "boundary_notes", "storyline_summary", "process_model_notes")
    notes = [" ".join(str(row.get(key, "")).strip() for key in note_keys if str(row.get(key, "")).strip()) for row in generated_rows]
    matched_origins: Counter[str] = Counter()
    for note in notes:
        marker = "few-shot matched from "
        if marker in note:
            origin = note.split(marker, 1)[1].split(".", 1)[0].strip()
            if origin:
                matched_origins[origin] += 1

    labels = {
        "open": "open_code_label",
        "axial": "axial_label",
        "selective": "storyline_label",
    }
    label_key = labels.get(stage, "")
    new_candidates = [
        str(row.get(label_key, "")).strip()
        for row, note in zip(generated_rows, notes)
        if label_key and str(row.get(label_key, "")).strip() and "few-shot matched from" not in note
    ][:10]

    warnings: list[str] = []
    style_rules = style_context.rules if style_context else []
    style_examples = style_context.examples if style_context else []
    style_signals = style_context.signals if style_context else set()

    if style_examples:
        warnings.append("Few-shot cases are advisory style anchors, not label mappings.")
    if matched_origins:
        most_common_origin, count = matched_origins.most_common(1)[0]
        if count > 1:
            warnings.append(f"Multiple rows referenced the same style anchor `{most_common_origin}`; check for overuse.")
    if style_examples and not matched_origins:
        warnings.append("Style examples were available, but no per-row few-shot match was recorded.")
    if not new_candidates:
        warnings.append("No new candidate labels were detected; check whether existing knowledge is over-constraining generation.")

    return {
        "stage": stage,
        "artifact_id": artifact_id,
        "output_count": len(generated_rows),
        "used_style_rules": style_rules,
        "used_few_shot_cases": [
            {
                "origin": example.origin,
                "preferred_label": example.preferred_label,
                "tags": list(example.tags),
            }
            for example in style_examples
        ],
        "used_negative_patterns": sorted(style_signals),
        "new_candidate_codes": new_candidates,
        "uncovered_patterns": [] if matched_origins else ["No explicit per-row few-shot match recorded."],
        "possible_overfit_warnings": warnings,
    }


def build_knowledge_influence_report_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Knowledge Influence Report",
        "",
        f"- Stage: {report.get('stage', '')}",
        f"- Artifact: {report.get('artifact_id', '')}",
        "- Purpose: trace knowledge context supplied to generation; this does not review or rewrite current outputs.",
        "",
        "## Used Style Rules",
        "",
    ]
    lines.extend(f"- {rule}" for rule in report.get("used_style_rules", []) or ["No style rules supplied."])
    lines.extend(["", "## Used Few-Shot Cases", ""])
    few_shot_cases = report.get("used_few_shot_cases", [])
    if few_shot_cases:
        for case in few_shot_cases:
            tags = ", ".join(case.get("tags", [])) or "none"
            lines.append(f"- {case.get('origin', '')}: {case.get('preferred_label', '')} (tags: {tags})")
    else:
        lines.append("- No few-shot cases supplied.")
    lines.extend(["", "## New Candidate Codes", ""])
    lines.extend(f"- {code}" for code in report.get("new_candidate_codes", []) or ["No new candidate labels detected."])
    lines.extend(["", "## Uncovered Patterns", ""])
    lines.extend(f"- {item}" for item in report.get("uncovered_patterns", []) or ["No uncovered patterns recorded."])
    lines.extend(["", "## Possible Overfit Warnings", ""])
    lines.extend(f"- {item}" for item in report.get("possible_overfit_warnings", []) or ["No warnings."])
    return "\n".join(lines).rstrip() + "\n"

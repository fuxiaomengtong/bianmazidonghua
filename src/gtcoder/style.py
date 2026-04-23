from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .paths import AppPaths
from .storage import IndexStore, load_json


@dataclass(frozen=True)
class StyleExample:
    source_text: str
    preferred_label: str
    note: str
    origin: str
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class StageStyleContext:
    stage: str
    rules: list[str] = field(default_factory=list)
    examples: list[StyleExample] = field(default_factory=list)
    signals: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class RetrievedStyleExample:
    example: StyleExample
    score: int


@dataclass(frozen=True)
class FewShotPackage:
    stage: str
    rules: list[str] = field(default_factory=list)
    examples: list[RetrievedStyleExample] = field(default_factory=list)
    signals: set[str] = field(default_factory=set)


def _read_markdown(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def _extract_section_bullets(text: str, heading: str) -> list[str]:
    lines = text.splitlines()
    bullets: list[str] = []
    in_section = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## "):
            in_section = stripped == heading
            continue
        if in_section and stripped.startswith("- "):
            bullets.append(stripped[2:].strip())
    return bullets


def _load_json_rows(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    data = load_json(path, [])
    return data if isinstance(data, list) else [data]


def _extract_open_examples(store: IndexStore) -> list[StyleExample]:
    examples: list[StyleExample] = []
    for item in store.open_codes():
        diff_path_str = str(item.get("open_diff_path", "")).strip()
        if not diff_path_str:
            continue
        json_path = Path(diff_path_str).with_suffix(".json")
        for row in _load_json_rows(json_path):
            preferred = str(row.get("human_open_code", "") or row.get("auto_open_code", "")).strip()
            if not preferred:
                continue
            change_type = str(row.get("change_type", "")).strip()
            examples.append(
                StyleExample(
                    source_text=str(row.get("raw_text", "")).strip(),
                    preferred_label=preferred,
                    note=str(row.get("change_note", "") or ("changed" if row.get("changed_flag") else "aligned")),
                    origin=str(json_path),
                    tags=tuple(filter(None, [change_type])),
                )
            )
    return examples


def _extract_axial_examples(store: IndexStore) -> list[StyleExample]:
    examples: list[StyleExample] = []
    for item in store.axial_codes():
        diff_path_str = str(item.get("axial_diff_path", "")).strip()
        if not diff_path_str:
            continue
        json_path = Path(diff_path_str).with_suffix(".json")
        for row in _load_json_rows(json_path):
            preferred = str(row.get("human_axial_label", "") or row.get("auto_axial_label", "")).strip()
            if not preferred:
                continue
            examples.append(
                StyleExample(
                    source_text=" ".join(
                        part
                        for part in (
                            str(row.get("auto_axial_label", "")).strip(),
                            str(row.get("auto_definition", "")).strip(),
                        )
                        if part
                    ),
                    preferred_label=preferred,
                    note=str(row.get("human_definition", "") or row.get("auto_definition", "")).strip(),
                    origin=str(json_path),
                    tags=tuple(filter(None, [str(row.get("change_type", "")).strip()])),
                )
            )
    return examples


def _extract_selective_examples(paths: AppPaths) -> list[StyleExample]:
    path = paths.storyline_candidates_path()
    if not path.exists():
        return []
    examples: list[StyleExample] = []
    storyline = ""
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line.startswith("- Storyline: "):
            storyline = line.removeprefix("- Storyline: ").strip()
        elif line.startswith("  Summary: ") and storyline:
            examples.append(
                StyleExample(
                    source_text=storyline,
                    preferred_label=storyline,
                    note=line.removeprefix("  Summary: ").strip(),
                    origin=str(path),
                )
            )
    return examples


def _extract_selective_diff_examples(store: IndexStore) -> list[StyleExample]:
    examples: list[StyleExample] = []
    for item in store.selective_codes():
        diff_path_str = str(item.get("selective_diff_path", "")).strip()
        if not diff_path_str:
            continue
        json_path = Path(diff_path_str).with_suffix(".json")
        for row in _load_json_rows(json_path):
            preferred = str(row.get("human_storyline_label", "") or row.get("auto_storyline_label", "")).strip()
            if not preferred:
                continue
            examples.append(
                StyleExample(
                    source_text=" ".join(
                        part
                        for part in (
                            str(row.get("auto_storyline_label", "")).strip(),
                            str(row.get("auto_storyline_summary", "")).strip(),
                        )
                        if part
                    ),
                    preferred_label=preferred,
                    note=str(row.get("human_storyline_summary", "")).strip(),
                    origin=str(json_path),
                    tags=tuple(filter(None, [str(row.get("change_type", "")).strip()])),
                )
            )
    return examples


def _extract_curated_examples(paths: AppPaths, stage: str) -> list[StyleExample]:
    path = paths.few_shot_cases_path()
    if not path.exists():
        return []
    section_heading = {
        "open": "## Open Coding Cases",
        "axial": "## Axial Coding Cases",
        "selective": "## Selective Coding Cases",
    }.get(stage)
    if not section_heading:
        return []

    examples: list[StyleExample] = []
    in_section = False
    current: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line.startswith("## "):
            in_section = line == section_heading
            continue
        if not in_section:
            continue
        if line.startswith("### "):
            if current.get("raw") and current.get("preferred"):
                examples.append(
                    StyleExample(
                        source_text=current["raw"],
                        preferred_label=current["preferred"],
                        note=current.get("note", ""),
                        origin=f"{path}:{current.get('source', '')}".rstrip(":"),
                        tags=tuple(filter(None, [current.get("change_type", "")])),
                    )
                )
            current = {}
            continue
        if line.startswith("- Raw: "):
            current["raw"] = line.removeprefix("- Raw: ").strip()
        elif line.startswith("- Preferred label: "):
            current["preferred"] = line.removeprefix("- Preferred label: ").strip()
        elif line.startswith("- Note: "):
            current["note"] = line.removeprefix("- Note: ").strip()
        elif line.startswith("- Source: "):
            current["source"] = line.removeprefix("- Source: ").strip()
        elif line.startswith("- Change type: "):
            current["change_type"] = line.removeprefix("- Change type: ").strip()

    if current.get("raw") and current.get("preferred"):
        examples.append(
            StyleExample(
                source_text=current["raw"],
                preferred_label=current["preferred"],
                note=current.get("note", ""),
                origin=f"{path}:{current.get('source', '')}".rstrip(":"),
                tags=tuple(filter(None, [current.get("change_type", "")])),
            )
        )
    return examples


def infer_open_change_type_hints(text: str) -> set[str]:
    hints: set[str] = set()
    if any(token in text for token in ("但", "又", "怕", "后来", "其实")):
        hints.add("lost_tension_restored")
    if any(token in text for token in ("平台", "匿名", "群里", "评论区", "私信", "马甲")):
        hints.add("context_restored")
    if any(token in text for token in ("影响", "压力", "因素", "意愿", "理解", "变化")):
        hints.add("topic_to_process")
    if any(token in text for token in ("觉得", "感觉", "大家都", "反正", "没事")):
        hints.add("researcher_view_to_participant_view")
    return hints


def infer_axial_change_type_hints(text: str) -> set[str]:
    hints: set[str] = set()
    if any(token in text for token in ("因素", "差异", "行为", "反应", "影响", "平台")):
        hints.add("topic_bucket_to_mechanism")
    if any(token in text for token in ("边界", "不包含", "仅限", "适用", "而非")):
        hints.add("boundary_clarified")
    if any(token in text for token in ("分流", "公开", "私下", "不同", "内部差异", "差异")):
        hints.add("internal_variation_restored")
    if any(token in text for token in ("主线", "决策路径", "理论")):
        hints.add("premature_storyline_removed")
    return hints


def infer_selective_change_type_hints(text: str) -> set[str]:
    hints: set[str] = set()
    if any(token in text for token in ("主线", "候选", "整合", "框架", "核心")):
        hints.add("summary_to_storyline")
    if any(token in text for token in ("过程", "分流", "反馈", "演化", "进入")):
        hints.add("dynamic_process_restored")
    if any(token in text for token in ("中学生", "平台", "匿名", "熟人", "高可见")):
        hints.add("context_restored")
    if any(token in text for token in ("张力", "反例", "通常", "但", "多数情况下")):
        hints.add("tension_reintroduced")
    if any(token in text for token in ("模型", "唯一", "理论")):
        hints.add("premature_finalization_removed")
    return hints


def _infer_style_signals(rules: list[str]) -> set[str]:
    joined = "\n".join(rules)
    signals: set[str] = set()
    if any(token in joined for token in ("平台", "匿名", "情境", "场域", "context")):
        signals.add("preserve_context")
    if any(token in joined for token in ("犹豫", "张力", "顾虑", "风险", "tension")):
        signals.add("preserve_tension")
    if any(token in joined for token in ("动词", "行动", "分流", "修正")):
        signals.add("favor_action_label")
    if any(token in joined for token in ("机制", "共同机制", "why these open codes belong together")):
        signals.add("mechanism_first")
    if any(token in joined for token in ("边界", "boundary")):
        signals.add("boundary_first")
    if any(token in joined for token in ("主线候选", "storyline candidates", "候选")):
        signals.add("candidate_not_conclusion")
    if any(token in joined for token in ("unresolved tension", "反例", "边界案例", "张力备注", "未解决")):
        signals.add("keep_unresolved_tension")
    if any(token in joined for token in ("不要主题化", "不要变量化", "participant", "贴近原句")):
        signals.add("ocs_v2_guardrail")
    if any(token in joined for token in ("不要提前主线化", "避免提前主线化", "不要直接写成总主线")):
        signals.add("avoid_storyline_jump")
    if any(token in joined for token in ("过程感", "动态过程", "过程链")):
        signals.add("scs_process_first")
    if any(token in joined for token in ("研究情境", "中学生", "匿名性", "平台")):
        signals.add("scs_context_first")
    return signals


def build_stage_style_context(stage: str, paths: AppPaths, store: IndexStore) -> StageStyleContext:
    stage = stage.lower().strip()
    if stage == "open":
        rules = _extract_section_bullets(_read_markdown(paths.open_style_rules_path()), "## New Rules This Round")
        rules.extend(_extract_section_bullets(_read_markdown(paths.open_standard_v2_path()), "## 十四、给 Codex 的一句执行说明"))
        examples = _extract_curated_examples(paths, "open") + _extract_open_examples(store)
    elif stage == "axial":
        rules = _extract_section_bullets(_read_markdown(paths.axial_style_rules_path()), "## New Rules This Round")
        rules.extend(_extract_section_bullets(_read_markdown(paths.axial_standard_v2_path()), "## 十四、给 Codex 的一句执行说明"))
        examples = _extract_curated_examples(paths, "axial") + _extract_axial_examples(store)
    elif stage == "selective":
        rules = _extract_section_bullets(_read_markdown(paths.selective_style_rules_path()), "## New Rules This Round")
        rules.extend(_extract_section_bullets(_read_markdown(paths.selective_standard_v2_path()), "## 十四、给 Codex 的一句执行说明"))
        examples = _extract_curated_examples(paths, "selective") + _extract_selective_examples(paths) + _extract_selective_diff_examples(store)
    else:
        raise ValueError(f"Unsupported stage: {stage}")
    return StageStyleContext(
        stage=stage,
        rules=rules[:8],
        examples=examples[:12],
        signals=_infer_style_signals(rules[:8]),
    )


def _overlap_score(left: str, right: str) -> int:
    return len({char for char in left if char.strip()} & {char for char in right if char.strip()})


def retrieve_similar_examples(
    text: str,
    examples: list[StyleExample],
    max_examples: int = 3,
    minimum_overlap: int = 2,
    stage: str = "open",
) -> list[RetrievedStyleExample]:
    if stage == "axial":
        target_tags = infer_axial_change_type_hints(text)
    elif stage == "selective":
        target_tags = infer_selective_change_type_hints(text)
    else:
        target_tags = infer_open_change_type_hints(text)
    strong: list[RetrievedStyleExample] = []
    weak: list[RetrievedStyleExample] = []
    for example in examples:
        score = _overlap_score(text, example.source_text)
        if target_tags and set(example.tags) & target_tags:
            score += 3
        if score >= minimum_overlap:
            strong.append(RetrievedStyleExample(example=example, score=score))
        elif score > 0:
            weak.append(RetrievedStyleExample(example=example, score=score))
    strong.sort(key=lambda item: (-item.score, item.example.origin, item.example.preferred_label))
    weak.sort(key=lambda item: (-item.score, item.example.origin, item.example.preferred_label))
    ranked = strong + weak
    return ranked[:max_examples]


def match_style_example(text: str, examples: list[StyleExample], minimum_overlap: int = 2) -> StyleExample | None:
    matches = retrieve_similar_examples(text, examples, max_examples=1, minimum_overlap=minimum_overlap)
    return matches[0].example if matches else None


def build_few_shot_package(text: str, style_context: StageStyleContext, max_examples: int = 3) -> FewShotPackage:
    return FewShotPackage(
        stage=style_context.stage,
        rules=style_context.rules[:5],
        examples=retrieve_similar_examples(
            text,
            style_context.examples,
            max_examples=max_examples,
            stage=style_context.stage,
        ),
        signals=set(style_context.signals),
    )

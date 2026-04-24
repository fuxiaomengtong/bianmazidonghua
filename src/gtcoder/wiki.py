from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from .paths import AppPaths
from .state import build_run_state
from .storage import IndexStore, load_json


OPEN_CHANGE_TYPE_GUIDANCE = {
    "topic_to_process": "把主题词拉回行动、判断、分流或顾虑过程。",
    "abstract_to_grounded": "把抽象概括拉回贴句表达。",
    "lost_tension_restored": "恢复“想帮但怕”“本来后来”这类转折和张力。",
    "context_restored": "补回平台、匿名性、关系和事件位置等关键情境。",
    "in_vivo_restored": "尽量保留原生词和被访谈者自己的说法。",
    "researcher_view_to_participant_view": "从研究者视角退回被访谈者视角。",
    "split_multi_meaning_unit": "一句多义时拆开编码，不强压成一个标签。",
}

AXIAL_CHANGE_TYPE_GUIDANCE = {
    "topic_bucket_to_mechanism": "把大而空的主题桶收紧为能说明共同机制的中层范畴。",
    "boundary_clarified": "补回适用边界、限制条件和不覆盖的情况。",
    "internal_variation_restored": "把公开/私下、强/弱风险等内部差异重新写回范畴。",
    "mechanism_strengthened": "补强“为什么这些开放编码属于一类”的机制说明。",
    "premature_storyline_removed": "把过早的总主线或论文式总结退回轴心层表达。",
}

SELECTIVE_CHANGE_TYPE_GUIDANCE = {
    "summary_to_storyline": "把散点总结改成更有主线感和整合感的表达。",
    "dynamic_process_restored": "把静态关系改回带有进入、判断、分流、反馈的动态过程。",
    "context_restored": "把中学生、平台、匿名性和事件演化等研究情境补回来。",
    "tension_reintroduced": "把边界、反例和未解决张力重新写回主线候选。",
    "overabstracted_fixed": "把过虚、过大、过像终稿理论的表述降回更稳的候选框架。",
    "premature_finalization_removed": "把强行定稿的唯一理论退回暂时性整合或主线候选。",
}


def _utc_now() -> str:
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%SZ")


def _write_if_missing(path: Path, content: str) -> None:
    if not path.exists():
        path.write_text(content, encoding="utf-8")


def initialize_wiki(paths: AppPaths) -> None:
    paths.wiki_dir.mkdir(parents=True, exist_ok=True)
    _write_if_missing(
        paths.wiki_index_path(),
        "# Knowledge Wiki\n\n"
        "- [Project Log](log.md)\n"
        "- [Open Coding Style Rules](open_coding_style_rules.md)\n"
        "- [Open Coding Standard v2](open_coding_standard_v2.md)\n"
        "- [Axial Coding Style Rules](axial_coding_style_rules.md)\n"
        "- [Axial Coding Standard v2](axial_coding_standard_v2.md)\n"
        "- [Selective Coding Style Rules](selective_coding_style_rules.md)\n"
        "- [Selective Coding Standard v2](selective_coding_standard_v2.md)\n"
        "- [Boundary Cases](boundary_cases.md)\n"
        "- [Counterexamples](counterexamples.md)\n"
        "- [Current Storyline Candidates](current_storyline_candidates.md)\n"
        "- [Cross-Interview Comparisons](cross_interview_comparisons.md)\n"
        "- [Category Evolution Memos](category_evolution_memos.md)\n"
        "- [Negative Cases](negative_cases.md)\n"
        "- [Saturation Tracker](saturation_tracker.md)\n"
        "- [Researcher Decisions](researcher_decisions.md)\n"
        "- [Transcript Role Inference Rules](transcript_role_inference_rules.md)\n"
        "- [Few-Shot Cases](few_shot_cases.md)\n"
        "- [Stale Dependency Notes](stale_dependency_notes.md)\n"
        "- [Missing Artifacts](missing_artifacts.md)\n",
    )
    _write_if_missing(paths.wiki_log_path(), "# Project Log\n")
    _write_if_missing(paths.open_style_rules_path(), "# Open Coding Style Rules\n")
    _write_if_missing(paths.open_standard_v2_path(), "# 开放性编码标准（Open Coding Standard, OCS）v2\n")
    _write_if_missing(paths.axial_style_rules_path(), "# Axial Coding Style Rules\n")
    _write_if_missing(paths.axial_standard_v2_path(), "# 轴心编码标准（Axial Coding Standard, ACS）v2\n")
    _write_if_missing(paths.selective_style_rules_path(), "# Selective Coding Style Rules\n")
    _write_if_missing(paths.selective_standard_v2_path(), "# 选择性编码标准（Selective Coding Standard, SCS）v2\n")
    _write_if_missing(paths.boundary_cases_path(), "# Boundary Cases\n")
    _write_if_missing(paths.counterexamples_path(), "# Counterexamples\n")
    _write_if_missing(paths.storyline_candidates_path(), "# Current Storyline Candidates\n")
    _write_if_missing(paths.cross_interview_comparisons_path(), "# Cross-Interview Comparisons\n\n## Purpose\n")
    _write_if_missing(paths.category_evolution_memos_path(), "# Category Evolution Memos\n\n## Purpose\n")
    _write_if_missing(paths.negative_cases_path(), "# Negative Cases\n\n## Purpose\n")
    _write_if_missing(paths.saturation_tracker_path(), "# Saturation Tracker\n\n## Purpose\n")
    _write_if_missing(paths.researcher_decisions_path(), "# Researcher Decisions\n\n## Purpose\n")
    _write_if_missing(paths.transcript_role_rules_path(), "# Transcript Role Inference Rules\n")
    _write_if_missing(paths.few_shot_cases_path(), "# Few-Shot Cases\n")
    _write_if_missing(paths.stale_dependency_notes_path(), "# Stale Dependency Notes\n")
    _write_if_missing(paths.missing_artifacts_wiki_path(), "# Missing Artifacts\n")


def append_log(paths: AppPaths, message: str) -> None:
    existing = paths.wiki_log_path().read_text(encoding="utf-8") if paths.wiki_log_path().exists() else "# Project Log\n"
    if not existing.endswith("\n"):
        existing += "\n"
    paths.wiki_log_path().write_text(existing + f"- {_utc_now()} {message}\n", encoding="utf-8")


def _load_json_if_exists(path_str: str) -> list[dict[str, Any]]:
    if not path_str:
        return []
    path = Path(path_str)
    if not path.exists():
        return []
    data = load_json(path, [])
    return data if isinstance(data, list) else [data]


def _extract_case_titles(path: Path) -> list[str]:
    if not path.exists():
        return []
    return [line[3:].strip() for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("## ")]


def _approved_learning_keys(review_path_str: str, key_field: str) -> set[str] | None:
    review_path_str = review_path_str.strip()
    if not review_path_str:
        return None
    rows = _load_json_if_exists(review_path_str)
    accepted = {"learnable", "learnable_with_note", "accept", "accepted", "yes"}
    return {
        str(row.get(key_field, ""))
        for row in rows
        if str(row.get("human_learning_decision", "")).strip().lower() in accepted
    }


def _append_unique_rule(rules: list[str], rule: str, limit: int = 5) -> None:
    if rule not in rules and len(rules) < limit:
        rules.append(rule)


def _is_generic_axial_label(label: str) -> bool:
    generic_tokens = ("影响", "分类", "分析", "理解", "反应", "因素", "过程", "应对", "平台差异", "旁观者行为")
    return any(token in label for token in generic_tokens)


def _classify_axial_change(row: dict[str, Any]) -> str:
    change_type = str(row.get("change_type", "")).strip()
    if change_type == "topic_bucket_to_mechanism":
        return "大桶被收紧为更具体的共同机制"
    if change_type == "boundary_clarified":
        return "边界或适用条件被补足"
    if change_type == "internal_variation_restored":
        return "内部差异与行为分流被恢复"
    if change_type == "premature_storyline_removed":
        return "过早主线化表达被移除"
    if change_type == "mechanism_strengthened":
        return "共同机制说明被补强"

    auto_label = str(row.get("auto_axial_label", ""))
    human_label = str(row.get("human_axial_label", ""))
    auto_definition = str(row.get("auto_definition", ""))
    human_definition = str(row.get("human_definition", ""))
    if auto_label != human_label and _is_generic_axial_label(auto_label) and not _is_generic_axial_label(human_label):
        return "大桶被收紧为更具体的共同机制"
    if auto_label == human_label and auto_definition != human_definition:
        return "边界或机制说明被补足"
    if auto_label != human_label:
        return "轴心范畴名称与归并逻辑被人工重写"
    return "人工补充了机制与边界"


def _summarize_change_types(diff_rows: list[dict[str, Any]]) -> list[tuple[str, int]]:
    counts: dict[str, int] = {}
    for row in diff_rows:
        if not row.get("changed_flag"):
            continue
        change_type = str(row.get("change_type", "")).strip()
        if not change_type or change_type == "unchanged":
            continue
        counts[change_type] = counts.get(change_type, 0) + 1
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))


def _is_archived_demo_round(row: dict[str, Any]) -> bool:
    return str(row.get("selective_trust_status", "")).strip() == "archived_demo"


def _current_selective_anchor_rows(store: IndexStore) -> list[dict[str, Any]]:
    return [row for row in store.selective_codes() if not _is_archived_demo_round(row)]


def _load_project_outline_payload(paths: AppPaths) -> dict[str, Any] | None:
    structured_path = paths.inputs_dir / "outline_source_structured.json"
    if structured_path.exists():
        payload = load_json(structured_path, {})
        return payload if isinstance(payload, dict) else None
    return None


def _derive_open_rules(diff_rows: list[dict[str, Any]]) -> list[str]:
    rules: list[str] = []
    changed_rows = [row for row in diff_rows if row.get("changed_flag")]
    base_rows = changed_rows or diff_rows

    for row in base_rows:
        raw_text = str(row.get("raw_text", ""))
        auto_label = str(row.get("auto_open_code", ""))
        human_label = str(row.get("human_open_code", "")) or auto_label

        if any(token in raw_text for token in ("平台", "匿名", "群里", "评论区", "私信")):
            _append_unique_rule(rules, "遇到平台、匿名性或互动场域线索时，把它们保留为情境条件，不要抹平成通用心理标签。")
        if any(token in raw_text for token in ("想帮", "不知道怎么做", "纠结", "犹豫", "重新考虑")):
            _append_unique_rule(rules, "优先保留“想行动但拿不准怎么做”“重新考虑立场”这类过程张力，不要只剩一个静态态度词。")
        if any(token in raw_text for token in ("老师", "家长", "风险", "沉默", "害怕", "不敢")):
            _append_unique_rule(rules, "当原句在说风险、害怕、沉默或退缩时，要把压住行动的顾虑写出来，而不是只写成消极人格特质。")
        if len(human_label) > len(auto_label) and auto_label:
            _append_unique_rule(rules, "如果人工版本把标签写得更长，通常是在把过短的主题词拉回到更贴句子、更像行动或判断的表达。")
        if any(token in human_label for token in ("如何", "怎么", "但", "之间", "重新")):
            _append_unique_rule(rules, "优先使用能体现判断、分流、修正或拉扯的动作性表达，少用纯名词化标签。")

    if not rules:
        rules.extend(
            [
                "本轮还没有真实的人工改写样本，因此先把当前对齐示例当作保守风格锚点。",
                "开放编码继续以贴句、保留行动/判断/顾虑/分流为第一原则。",
                "在没有明确人工修信号前，不主动把句子压缩成更整齐的抽象词。",
            ]
        )
    return rules[:5]


def _derive_axial_rules(diff_rows: list[dict[str, Any]]) -> list[str]:
    rules: list[str] = []
    changed_rows = [row for row in diff_rows if row.get("changed_flag")]
    for row in changed_rows:
        change_type = str(row.get("change_type", "")).strip()
        auto_label = str(row.get("auto_axial_label", ""))
        human_label = str(row.get("human_axial_label", ""))
        auto_definition = str(row.get("auto_definition", ""))
        human_definition = str(row.get("human_definition", ""))

        if change_type == "topic_bucket_to_mechanism":
            _append_unique_rule(rules, "如果自动轴心标签过泛，优先把它收紧成能说明共同机制的范畴，而不是继续沿用大主题桶。")
        if change_type in {"boundary_clarified", "mechanism_strengthened"}:
            _append_unique_rule(rules, "当人工主要改定义时，通常是在补“为什么这些开放编码能放一起”和“边界到哪里为止”。")
        if change_type == "internal_variation_restored":
            _append_unique_rule(rules, "如果人工恢复了公开/私下、强/弱风险等差异，后续轴心编码也要把这些内部差异留在范畴说明里。")
        if change_type == "premature_storyline_removed":
            _append_unique_rule(rules, "轴心阶段宁可停在中层机制整合，也不要提前写成总主线、总模型或论文式总结。")
        if _is_generic_axial_label(auto_label) and not _is_generic_axial_label(human_label):
            _append_unique_rule(rules, "少用“影响”“分类”“分析”“过程”这类泛化标签，多写出是谁在什么拉力下怎么变化。")
        if len(human_definition) > len(auto_definition):
            _append_unique_rule(rules, "人工把定义写长，往往是在补条件-行动-结果关系或补边界，而不只是润色。")

    if not rules:
        rules.extend(
            [
                "本轮还没有真实的人工轴心改写，因此先保守维持“机制优先、边界清楚、避免大桶化”这三条核心要求。",
                "一旦出现人工拆桶或补边界，就优先把这类改法沉淀为下一轮轴心规则。",
                "当前轴心页继续把“为什么能放在一起”放在“表面像不像一类”之前。",
            ]
        )
    return rules[:5]


def _derive_selective_rules(store: IndexStore, paths: AppPaths) -> list[str]:
    rules: list[str] = []
    if store.selective_codes():
        _append_unique_rule(rules, "选择性编码先写“主线候选”，不要把它写成已经定稿的最终理论结论。")
        _append_unique_rule(rules, "每条主线至少保留一条 unresolved tension，避免把不同分流硬压成单一路径。")
        for item in store.selective_codes():
            diff_rows = _load_json_if_exists(str(item.get("selective_diff_path", "")).replace(".xlsx", ".json"))
            for row in [row for row in diff_rows if row.get("changed_flag")]:
                change_type = str(row.get("change_type", "")).strip()
                if change_type == "summary_to_storyline":
                    _append_unique_rule(rules, "如果自动结果只是概括前面内容，就把它重写成能整合关键轴心范畴的主线候选。")
                if change_type == "dynamic_process_restored":
                    _append_unique_rule(rules, "主线优先写进入、判断、分流、反馈这些过程链，而不是静态的“X 影响 Y”。")
                if change_type == "context_restored":
                    _append_unique_rule(rules, "主线不能抽空中学生、平台、匿名性和事件演化这些研究情境。")
                if change_type == "tension_reintroduced":
                    _append_unique_rule(rules, "保留边界和反例，不要为了整齐把张力抹掉。")
                if change_type == "premature_finalization_removed":
                    _append_unique_rule(rules, "支撑不足时只输出暂时性整合或多个候选，不强造唯一理论。")
    if _extract_case_titles(paths.boundary_cases_path()):
        _append_unique_rule(rules, "边界案例要作为主线的持续压力，而不是被删掉的噪音。")
    if _extract_case_titles(paths.counterexamples_path()):
        _append_unique_rule(rules, "反例页里的条目应继续进入 storyline candidates，提醒当前整合还没有封口。")
    _append_unique_rule(rules, "情境不是背景板，要把平台、匿名性、同伴压力和事件演化写进主线结构里。")
    return rules[:5]


def refresh_open_style_rules(paths: AppPaths, store: IndexStore) -> None:
    sections = [
        "# Open Coding Style Rules",
        "",
        "## Current Preference",
        "",
        "- Stay close to the respondent's sentence and preserve action, judgment, hesitation, risk, and behavioral branching.",
        "- Do not collapse material into keywords, summary tags, or pre-emptive variables.",
        "- Keep platform, anonymity, peer pressure, relationship distance, and event escalation as situational conditions when they matter.",
        "",
        "## Before/After Examples",
        "",
    ]

    changed_examples = 0
    aligned_examples = 0
    all_diff_rows: list[dict[str, Any]] = []
    for item in store.open_codes():
        diff_rows = _load_json_if_exists(str(item.get("open_diff_path", "")).replace(".xlsx", ".json"))
        all_diff_rows.extend(diff_rows)
        changed_rows = [row for row in diff_rows if row.get("changed_flag")]
        if changed_rows:
            sections.append(f"### {item['interview_id']}")
            for row in changed_rows[:5]:
                sections.extend(
                    [
                        f"- Raw: {row.get('raw_text', '')}",
                        f"  Before: {row.get('auto_open_code', '')}",
                        f"  After: {row.get('human_open_code', '')}",
                        "  Why it matters: Human revision pulled the code back toward a more grounded, process-aware expression.",
                    ]
                )
                changed_examples += 1
        elif diff_rows:
            sections.append(f"### {item['interview_id']}（暂时对齐示例）")
            for row in diff_rows[:3]:
                sections.extend(
                    [
                        f"- Raw: {row.get('raw_text', '')}",
                        f"  Auto/Human aligned: {row.get('auto_open_code', '')}",
                        "  Keep because: This aligned phrasing is close enough to current human style to serve as a provisional few-shot anchor.",
                    ]
                )
                aligned_examples += 1

    if changed_examples == 0 and aligned_examples == 0:
        sections.append("- No open_diff material has been recorded yet.")

    sections.extend(["", "## New Rules This Round", ""])
    for rule in _derive_open_rules(all_diff_rows):
        sections.append(f"- {rule}")

    sections.extend(["", "## Change-Type Signals This Round", ""])
    change_type_summary = _summarize_change_types(all_diff_rows)
    if change_type_summary:
        for change_type, count in change_type_summary:
            guidance = OPEN_CHANGE_TYPE_GUIDANCE.get(change_type, "Keep this human revision pattern as a reusable few-shot signal.")
            sections.append(f"- `{change_type}` x {count}: {guidance}")
    else:
        sections.append("- No changed open_diff rows with change_type signals yet.")

    sections.extend(
        [
            "",
            "## Stable Editing Tendencies",
            "",
            "- If human edits exist, prefer the post-edit version as the canonical before/after lesson.",
            "- If no edits exist yet, preserve current aligned examples as provisional style anchors instead of fabricating differences.",
            "- Prioritize codes that retain dilemma, behavioral branching, risk, and event-process cues.",
            "",
            "## Common Errors To Avoid",
            "",
            "- Turning one sentence into a neat topic label instead of preserving the actor's dilemma or action path.",
            "- Deleting tension: wanting to help but hesitating, or caring but staying silent, should remain visible.",
            "- Losing context from platform type, anonymity, relationship distance, or escalation stage.",
            "",
        ]
    )
    paths.open_style_rules_path().write_text("\n".join(sections), encoding="utf-8")


def refresh_axial_style_rules(paths: AppPaths, store: IndexStore) -> None:
    sections = [
        "# Axial Coding Style Rules",
        "",
        "## Current Preference",
        "",
        "- Axial coding should express a shared mechanism, not just a broad topic bucket.",
        "- Explain why these open codes belong together and what process or tension links them.",
        "- Preserve boundaries instead of swallowing materially different positions into one big category.",
        "",
        "## Bucket-Splitting / Boundary-Supplement Examples",
        "",
    ]

    examples_added = 0
    all_diff_rows: list[dict[str, Any]] = []
    for item in store.axial_codes():
        diff_rows = _load_json_if_exists(str(item.get("axial_diff_path", "")).replace(".xlsx", ".json"))
        all_diff_rows.extend(diff_rows)
        changed_rows = [row for row in diff_rows if row.get("changed_flag")]
        if changed_rows:
            sections.append(f"### {item['round_id']}")
            for row in changed_rows[:5]:
                sections.extend(
                    [
                        f"- Case type: {_classify_axial_change(row)}",
                        f"  Before label: {row.get('auto_axial_label', '')}",
                        f"  After label: {row.get('human_axial_label', '')}",
                        f"  Before definition: {row.get('auto_definition', '')}",
                        f"  After definition: {row.get('human_definition', '')}",
                    ]
                )
                examples_added += 1

    if examples_added == 0:
        sections.append("- No human-edited axial coding changes have been recorded yet, so there are no confirmed 'big bucket split' or 'boundary supplemented' cases to show.")

    sections.extend(["", "## New Rules This Round", ""])
    for rule in _derive_axial_rules(all_diff_rows):
        sections.append(f"- {rule}")

    sections.extend(["", "## Change-Type Signals This Round", ""])
    change_type_summary = _summarize_change_types(all_diff_rows)
    if change_type_summary:
        for change_type, count in change_type_summary:
            guidance = AXIAL_CHANGE_TYPE_GUIDANCE.get(change_type, "Keep this human axial revision pattern as a reusable few-shot signal.")
            sections.append(f"- `{change_type}` x {count}: {guidance}")
    else:
        sections.append("- No changed axial_diff rows with change_type signals yet.")

    sections.extend(
        [
            "",
            "## What To Look For When Human Edits Arrive",
            "",
            "- A broad axial label gets rewritten into a more mechanism-specific one.",
            "- The definition is tightened to show why the open codes belong together, not just what they are about.",
            "- Boundary notes are added to stop materially different processes from being swallowed into one category.",
            "",
            "## Common Errors To Avoid",
            "",
            "- Treating axial coding as clustering by surface similarity only.",
            "- Building oversized categories that erase process position and mechanism.",
            "- Jumping too early into storyline-level integration.",
            "",
        ]
    )
    paths.axial_style_rules_path().write_text("\n".join(sections), encoding="utf-8")


def refresh_selective_style_rules(paths: AppPaths, store: IndexStore) -> None:
    sections = [
        "# Selective Coding Style Rules",
        "",
        "## Current Preference",
        "",
        "- Selective coding should produce storyline candidates, not a generic summary of all material.",
        "- Keep the research situation visible: adolescents, platform environment, anonymity, peer pressure, event escalation, and behavioral branching.",
        "- Record unresolved tensions instead of forcing a single polished master narrative too early.",
        "",
        "## Unresolved Tension Policy",
        "",
        "- Each storyline candidate should keep at least one explicit unresolved tension or incompletely integrated point.",
        "- Boundary cases and counterexamples should be treated as live pressure on the current storyline, not discarded noise.",
        "",
        "## New Rules This Round",
        "",
    ]
    for rule in _derive_selective_rules(store, paths):
        sections.append(f"- {rule}")

    all_diff_rows: list[dict[str, Any]] = []
    for item in _current_selective_anchor_rows(store):
        diff_path_str = str(item.get("selective_diff_path", "")).strip()
        if not diff_path_str:
            continue
        all_diff_rows.extend(_load_json_if_exists(str(Path(diff_path_str).with_suffix(".json"))))

    sections.extend(["", "## Change-Type Signals This Round", ""])
    change_type_summary = _summarize_change_types(all_diff_rows)
    if change_type_summary:
        for change_type, count in change_type_summary:
            guidance = SELECTIVE_CHANGE_TYPE_GUIDANCE.get(change_type, "Keep this human selective revision pattern as a reusable few-shot signal.")
            sections.append(f"- `{change_type}` x {count}: {guidance}")
    else:
        aligned_confirmed = any(
            row.get("selective_codes_human_confirmed") and str(row.get("selective_diff_path", "")).strip()
            for row in _current_selective_anchor_rows(store)
        )
        if aligned_confirmed:
            sections.append("- No changed selective_diff rows with change_type signals yet, but confirmed aligned selective rounds can still act as demo-only current anchors.")
        else:
            sections.append("- No changed selective_diff rows with change_type signals yet.")

    sections.extend(["", "## Active Rounds", ""])
    active_rows = _current_selective_anchor_rows(store)
    if not active_rows:
        sections.append("- No selective coding rounds yet.")
    else:
        for item in active_rows:
            sections.append(f"- {item['round_id']}: {item.get('selective_summary_path', '')} (demo-only current anchor)")

    sections.extend(
        [
            "",
            "## Common Errors To Avoid",
            "",
            "- Converting the whole project into a final-sounding abstract.",
            "- Writing slogans instead of process-aware storyline candidates.",
            "- Hiding contradictory or weakly integrated material.",
            "",
        ]
    )
    paths.selective_style_rules_path().write_text("\n".join(sections), encoding="utf-8")


def refresh_storyline_candidates(paths: AppPaths, store: IndexStore) -> None:
    lines = ["# Current Storyline Candidates", ""]
    boundary_titles = _extract_case_titles(paths.boundary_cases_path())
    counterexample_titles = _extract_case_titles(paths.counterexamples_path())

    if not store.selective_codes():
        lines.append("- No selective coding output has been generated yet.")
    else:
        for item in _current_selective_anchor_rows(store):
            selective_rows = _load_json_if_exists(str(item.get("selective_auto_path", "")).replace(".xlsx", ".json"))
            lines.append(f"## {item['round_id']}")
            lines.append("")
            for row in selective_rows:
                lines.append(f"- Storyline: {row.get('storyline_label', '')}")
                lines.append(f"  Core category: {row.get('core_category', '')}")
                lines.append(f"  Related axial codes: {row.get('related_axial_code_ids', '')}")
                lines.append(f"  Summary: {row.get('storyline_summary', '')}")
                lines.append(f"  Unresolved tension: {row.get('boundary_or_tension_notes', '')}")
            if boundary_titles or counterexample_titles:
                lines.append("")
                lines.append("### Additional Unresolved Tensions")
                lines.append("")
                for title in boundary_titles:
                    lines.append(f"- Boundary case still to integrate: {title}")
                for title in counterexample_titles:
                    lines.append(f"- Counterexample still pressing on the storyline: {title}")
            lines.append("")
    paths.storyline_candidates_path().write_text("\n".join(lines), encoding="utf-8")


def refresh_few_shot_cases(paths: AppPaths, store: IndexStore) -> None:
    lines = ["# Few-Shot Cases", "", "## Open Coding Cases", ""]

    open_count = 0
    for item in store.open_codes():
        diff_path_str = str(item.get("open_diff_path", "")).strip()
        if not diff_path_str:
            continue
        diff_json_path = Path(diff_path_str).with_suffix(".json")
        diff_rows = _load_json_if_exists(str(diff_json_path))
        approved_keys = _approved_learning_keys(str(item.get("open_learning_review_json_path", "")), "segment_id")
        if approved_keys is not None and not approved_keys:
            lines.append(f"- `{item.get('interview_id', '')}` has a learning review draft, but no approved learning decisions yet.")
            continue
        candidate_rows = [row for row in diff_rows if row.get("changed_flag")]
        if approved_keys is not None:
            candidate_rows = [row for row in candidate_rows if str(row.get("segment_id", "")) in approved_keys]
        for row in candidate_rows[:5]:
            open_count += 1
            lines.extend(
                [
                    f"### {open_count}. {row.get('segment_id', '')}",
                    "",
                    f"- Raw: {row.get('raw_text', '')}",
                    f"- Preferred label: {row.get('human_open_code', '')}",
                    "- Note: curated from human-edited diff",
                    f"- Change type: {row.get('change_type', '')}",
                    f"- Source: {diff_json_path}",
                    "",
                ]
            )
    if open_count == 0:
        lines.extend(["- No human-edited open coding cases recorded yet.", ""])

    lines.extend(["## Axial Coding Cases", ""])
    axial_count = 0
    for item in store.axial_codes():
        diff_path_str = str(item.get("axial_diff_path", "")).strip()
        if not diff_path_str:
            continue
        diff_json_path = Path(diff_path_str).with_suffix(".json")
        diff_rows = _load_json_if_exists(str(diff_json_path))
        approved_keys = _approved_learning_keys(str(item.get("axial_learning_review_json_path", "")), "axial_code_id")
        if approved_keys is not None and not approved_keys:
            lines.append(f"- `{item.get('round_id', '')}` has a learning review draft, but no approved learning decisions yet.")
            continue
        candidate_rows = [row for row in diff_rows if row.get("changed_flag")]
        if approved_keys is not None:
            candidate_rows = [row for row in candidate_rows if str(row.get("axial_code_id", "")) in approved_keys]
        for row in candidate_rows[:5]:
            axial_count += 1
            lines.extend(
                [
                    f"### {axial_count}. {row.get('axial_code_id', '')}",
                    "",
                    f"- Raw: {row.get('auto_axial_label', '')} | {row.get('auto_definition', '')}",
                    f"- Preferred label: {row.get('human_axial_label', '')}",
                    f"- Note: {row.get('human_definition', '')}",
                    f"- Change type: {row.get('change_type', '')}",
                    f"- Source: {diff_json_path}",
                    "",
                ]
            )
    if axial_count == 0:
        lines.extend(["- No human-edited axial coding cases recorded yet.", ""])

    lines.extend(["## Selective Coding Cases", ""])
    selective_count = 0
    for item in _current_selective_anchor_rows(store):
        diff_path_str = str(item.get("selective_diff_path", "")).strip()
        if not diff_path_str:
            continue
        diff_json_path = Path(diff_path_str).with_suffix(".json")
        diff_rows = _load_json_if_exists(str(diff_json_path))
        approved_keys = _approved_learning_keys(str(item.get("selective_learning_review_json_path", "")), "selective_code_id")
        if approved_keys is not None and not approved_keys:
            lines.append(f"- `{item.get('round_id', '')}` has a learning review draft, but no approved learning decisions yet.")
            continue
        changed_rows = [row for row in diff_rows if row.get("changed_flag")]
        if approved_keys is not None:
            changed_rows = [row for row in changed_rows if str(row.get("selective_code_id", "")) in approved_keys]
        for row in changed_rows[:5]:
            selective_count += 1
            lines.extend(
                [
                    f"### {selective_count}. {row.get('selective_code_id', '')}",
                    "",
                    f"- Raw: {row.get('auto_storyline_label', '')} | {row.get('auto_storyline_summary', '')}",
                    f"- Preferred label: {row.get('human_storyline_label', '')}",
                    f"- Note: {row.get('human_storyline_summary', '')}",
                    f"- Change type: {row.get('change_type', '')}",
                    f"- Source: {diff_json_path}",
                    "",
                ]
            )
        if not changed_rows:
            aligned_rows = [row for row in diff_rows if not row.get("changed_flag")]
            for row in aligned_rows[:2]:
                selective_count += 1
                lines.extend(
                    [
                        f"### {selective_count}. {row.get('selective_code_id', '')}",
                        "",
                        f"- Raw: {row.get('auto_storyline_label', '')} | {row.get('auto_storyline_summary', '')}",
                        f"- Preferred label: {row.get('human_storyline_label', '')}",
                        "- Note: demo-only selective anchor",
                        f"- Change type: {row.get('change_type', '')}",
                        f"- Source: {diff_json_path}",
                        "",
                    ]
                )
    if selective_count == 0:
        lines.extend(["- No human-edited selective coding cases recorded yet.", ""])

    paths.few_shot_cases_path().write_text("\n".join(lines), encoding="utf-8")


def refresh_cross_interview_comparisons(paths: AppPaths, store: IndexStore) -> None:
    lines = [
        "# Cross-Interview Comparisons",
        "",
        "## Purpose",
        "",
        "- Compare mechanisms across interviews without forcing them into the same category too early.",
        "- Use this page as a lightweight memo layer between human-confirmed artifacts and later axial/selective decisions.",
        "",
        "## Current Interview Anchors",
        "",
    ]
    confirmed_open = [row for row in store.open_codes() if row.get("open_codes_human_confirmed")]
    if not confirmed_open:
        lines.append("- No human-confirmed open coding artifacts are available for cross-interview comparison yet.")
    else:
        for item in confirmed_open:
            lines.extend(
                [
                    f"### {item.get('interview_id', '')}",
                    "",
                    f"- Open human: `{item.get('open_human_path', '')}`",
                    f"- Open diff: `{item.get('open_diff_path', '')}`",
                    f"- Learning review: `{item.get('open_learning_review_path', '')}`",
                    "- Memo prompt: note same, opposite, or transformed mechanisms when this interview is compared with later real interviews.",
                    "",
                ]
            )
    paths.cross_interview_comparisons_path().write_text("\n".join(lines), encoding="utf-8")


def refresh_category_evolution_memos(paths: AppPaths, store: IndexStore) -> None:
    lines = [
        "# Category Evolution Memos",
        "",
        "## Purpose",
        "",
        "- Track how axial categories are split, merged, renamed, or boundary-clarified across batches.",
        "- Prefer mechanism evolution memos over static lists of category names.",
        "",
        "## Axial Revision Signals",
        "",
    ]
    any_rows = False
    for item in store.axial_codes():
        diff_path_str = str(item.get("axial_diff_path", "")).strip()
        if not diff_path_str:
            continue
        diff_rows = _load_json_if_exists(str(Path(diff_path_str).with_suffix(".json")))
        notable = [row for row in diff_rows if row.get("change_type") in {"topic_bucket_to_mechanism", "boundary_clarified", "internal_variation_restored"}]
        if not notable:
            continue
        any_rows = True
        lines.extend([f"### {item.get('round_id', '')}", ""])
        for row in notable[:8]:
            lines.append(
                f"- `{row.get('change_type', '')}`: {row.get('auto_axial_label', '')} -> {row.get('human_axial_label', '')}"
            )
        lines.append("")
    if not any_rows:
        lines.append("- No axial category evolution signals have been recorded yet.")
    paths.category_evolution_memos_path().write_text("\n".join(lines), encoding="utf-8")


def refresh_negative_cases(paths: AppPaths, store: IndexStore) -> None:
    lines = [
        "# Negative Cases",
        "",
        "## Purpose",
        "",
        "- Record material that challenges current storyline candidates or category boundaries.",
        "- Do not treat negative cases as errors by default; they may mark where the theory needs to split or bend.",
        "",
        "## Current Sources",
        "",
    ]
    counter_titles = _extract_case_titles(paths.counterexamples_path())
    boundary_titles = _extract_case_titles(paths.boundary_cases_path())
    if not counter_titles and not boundary_titles:
        lines.append("- No negative or boundary-pressure cases have been explicitly recorded yet.")
    for title in counter_titles:
        lines.append(f"- Counterexample pressure: {title}")
    for title in boundary_titles:
        lines.append(f"- Boundary pressure: {title}")
    paths.negative_cases_path().write_text("\n".join(lines), encoding="utf-8")


def refresh_saturation_tracker(paths: AppPaths, store: IndexStore) -> None:
    lines = [
        "# Saturation Tracker",
        "",
        "## Purpose",
        "",
        "- Track whether categories are stable across real interviews, still thin, or challenged by negative cases.",
        "- This is a lightweight memo, not an automatic theoretical saturation claim.",
        "",
        "## Current Coverage",
        "",
    ]
    real_open = [row for row in store.open_codes() if row.get("open_codes_human_confirmed") and bool(row.get("study_included", True))]
    real_axial = [row for row in store.axial_codes() if row.get("axial_codes_human_confirmed")]
    lines.extend(
        [
            f"- Human-confirmed study open artifacts: {len(real_open)}",
            f"- Human-confirmed axial rounds: {len(real_axial)}",
            "",
        ]
    )
    if len(real_open) < 3:
        lines.append("- Status: too early for saturation claims; continue building representative open coding anchors.")
    else:
        lines.append("- Status: enough material to start comparing whether recurring mechanisms are stable or still shifting.")
    paths.saturation_tracker_path().write_text("\n".join(lines), encoding="utf-8")


def refresh_researcher_decisions(paths: AppPaths, store: IndexStore) -> None:
    lines = [
        "# Researcher Decisions",
        "",
        "## Purpose",
        "",
        "- Preserve why human reviewers accepted, rejected, or changed automated coding suggestions.",
        "- Learning review drafts are treated as candidate learning inputs until the human decision fields are checked.",
        "",
        "## Learning Review Drafts",
        "",
    ]
    entries: list[tuple[str, str, str]] = []
    for item in store.open_codes():
        if str(item.get("open_learning_review_path", "")).strip():
            entries.append(("open", str(item.get("interview_id", "")), str(item.get("open_learning_review_path", ""))))
    for item in store.axial_codes():
        if str(item.get("axial_learning_review_path", "")).strip():
            entries.append(("axial", str(item.get("round_id", "")), str(item.get("axial_learning_review_path", ""))))
    for item in store.selective_codes():
        if str(item.get("selective_learning_review_path", "")).strip():
            entries.append(("selective", str(item.get("round_id", "")), str(item.get("selective_learning_review_path", ""))))
    if not entries:
        lines.append("- No learning review drafts have been generated yet.")
    else:
        for stage, key, path in entries:
            lines.append(f"- {stage} `{key}`: `{path}`")
    paths.researcher_decisions_path().write_text("\n".join(lines), encoding="utf-8")


def refresh_stale_dependency_notes(paths: AppPaths, store: IndexStore) -> None:
    run_state = build_run_state(paths, store)
    stale_round_ids = set(run_state.get("stale_dependencies", {}).get("selective_round_ids", []))
    missing_metadata_round_ids = set(
        run_state.get("stale_dependencies", {}).get("selective_round_ids_missing_source_metadata", [])
    )

    lines = [
        "# Stale Dependency Notes",
        "",
        "## Selective Rounds",
        "",
        "- This page tracks whether each selective round is aligned with the latest human-confirmed axial input.",
        "- A round can be structurally present but still not be trusted as the current best selective candidate.",
        "",
    ]

    selective_rows = store.selective_codes()
    if not selective_rows:
        lines.append("- No selective rounds recorded yet.")
    else:
        for row in selective_rows:
            round_id = str(row.get("round_id", ""))
            source_axial_round_id = str(row.get("source_axial_round_id", "")).strip() or "missing"
            trust_status = str(row.get("selective_trust_status", "")).strip() or "unknown"
            if round_id in missing_metadata_round_ids:
                status = "missing_source_metadata"
                note = "This round does not yet record which axial human artifact it came from."
            elif trust_status == "archived_demo":
                status = "archived_demo"
                note = "This round is intentionally kept as a historical demo artifact and is no longer treated as the current anchor."
            elif round_id in stale_round_ids:
                status = "stale"
                note = "This round still points to an older axial human round and should be treated as historical until regenerated."
            else:
                status = "current_or_aligned"
                note = "This round is aligned with its recorded axial source; check trust_status and saved diff fields to see whether it is still pending review or already human-confirmed."

            lines.extend(
                [
                    f"### {round_id}",
                    "",
                    f"- status: `{status}`",
                    f"- trust_status: `{trust_status}`",
                    f"- source_axial_round_id: `{source_axial_round_id}`",
                    f"- source_axial_human_path: `{row.get('source_axial_human_path', '')}`",
                    f"- review_template: `{row.get('selective_review_template_path', '')}`",
                    f"- review_notes: `{row.get('selective_review_notes_path', '')}`",
                    f"- note: {note}",
                    "",
                ]
            )
    paths.stale_dependency_notes_path().write_text("\n".join(lines), encoding="utf-8")


def refresh_missing_artifacts(paths: AppPaths, store: IndexStore) -> None:
    lines = ["# Missing Artifacts", ""]
    missing_rows = [row for row in store.missing_artifacts() if str(row.get("status", "missing")).strip() == "missing"]

    if not missing_rows:
        lines.append("- No explicitly recorded missing artifacts.")
    else:
        for row in missing_rows:
            lines.extend(
                [
                    f"## {row.get('artifact_id', 'unknown')}",
                    "",
                    f"- Stage: {row.get('stage', '')}",
                    f"- Reason: {row.get('reason', '')}",
                    f"- Expected artifact: {row.get('expected_artifact', '')}",
                    f"- Suggested next action: {row.get('next_action', '')}",
                    "",
                ]
            )

    excluded_transcripts = [row for row in store.transcripts() if not bool(row.get("study_included", True))]
    excluded_open = [row for row in store.open_codes() if not bool(row.get("study_included", True))]
    lines.extend(["## Excluded Non-Study Artifacts", ""])
    if not excluded_transcripts and not excluded_open:
        lines.append("- No excluded artifacts are currently recorded.")
    else:
        for row in excluded_transcripts:
            lines.append(
                f"- Transcript `{row.get('interview_id', '')}` excluded: {row.get('study_exclusion_reason', 'not part of the study corpus')}"
            )
        for row in excluded_open:
            lines.append(
                f"- Open coding `{row.get('interview_id', '')}` excluded: {row.get('study_exclusion_reason', 'derived from a non-study source')}"
            )

    paths.missing_artifacts_wiki_path().write_text("\n".join(lines), encoding="utf-8")


def refresh_transcript_role_rules(paths: AppPaths, store: IndexStore) -> None:
    run_state = build_run_state(paths, store)
    guidance = run_state.get("coverage", {}).get("transcript_guidance", {})
    outline_payload = _load_project_outline_payload(paths)
    transcripts = store.transcripts()

    lines = [
        "# Transcript Role Inference Rules",
        "",
        "## Current Strategy",
        "",
        "- Treat the interview outline as a soft prior for transcript cleanup, not as a fixed questionnaire.",
        "- Do not assume every outline question will appear in the transcript.",
        "- Do not force respondent answers into a predetermined slot just because a nearby outline topic exists.",
        "- Use the outline only to improve ASR hints, interviewer-question detection, and manual review focus.",
        "- Current role assignment remains an outline-guided role scoring step, not a hard template match.",
        "",
        "## Current Project State",
        "",
        f"- Outlines attached in transcript index: {guidance.get('outlines_attached', 0)}",
        f"- Outline-guided dialogue runs: {guidance.get('outline_guided_dialogue', 0)}",
        f"- Outline-guided ASR runs: {guidance.get('outline_guided_asr', 0)}",
        f"- Transcripts with role metadata: {guidance.get('role_inference_ready', 0)}",
        "",
        "## Interviewer Cues",
        "",
        "- Question punctuation, explicit question framing, and short prompts should push the line toward `访谈者`.",
        "- Strong lexical overlap with an outline question can increase interviewer confidence, but only as a weak cue.",
        "- Follow-up prompts that depend on the respondent's previous answer should still count as interviewer turns even when they do not literally copy the outline.",
        "",
        "## Respondent Cues",
        "",
        "- Longer explanatory sentences, first-person narration, reasons, hesitations, and retrospective sequences should push the line toward `被访谈者`.",
        "- A line can answer the spirit of an outline question without repeating its wording; that should still count as respondent content.",
        "- When the role is uncertain, preserve the material and leave the final correction to transcript human review instead of forcing a brittle split.",
        "",
        "## Guardrails",
        "",
        "- Outline matches are advisory only. They should raise or lower confidence, not override obvious turn-taking evidence.",
        "- If a transcript diverges from the outline, keep the divergence. It may contain the most valuable material.",
        "- Manual review should focus on low-confidence role switches, compressed follow-up questions, and places where a respondent answer may have been fragmented.",
        "",
        "## Current Outline Anchors",
        "",
    ]

    if outline_payload and outline_payload.get("questions"):
        source_path = str(outline_payload.get("source_path", "")).strip()
        if source_path:
            lines.append(f"- Source: `{source_path}`")
            lines.append("")
        for question in outline_payload.get("questions", [])[:8]:
            keywords = ", ".join(str(token) for token in question.get("keywords", []) if str(token).strip())
            lines.extend(
                [
                    f"### {question.get('question_id', '')}",
                    "",
                    f"- Question anchor: {question.get('question_text', '')}",
                    f"- Keywords: {keywords or 'n/a'}",
                    f"- Expected answer focus: {question.get('expected_answer_focus', '')}",
                    "",
                ]
            )
    else:
        lines.append("- No project-level outline source has been parsed into `outline_source_structured.json` yet.")
        lines.append("")

    lines.extend(["## Future Learning Hooks", ""])
    if transcripts:
        lines.append("- When human reviewers correct speaker roles, keep those corrections as future transcript-layer examples and role-inference rules.")
        lines.append("- Capture recurrent mistakes such as short follow-up probes being mislabeled as respondent text, or long answer lines being split into fake question turns.")
    else:
        lines.append("- No transcript artifacts exist yet, so transcript-layer role learning remains structural only.")

    paths.transcript_role_rules_path().write_text("\n".join(lines), encoding="utf-8")


def refresh_index(paths: AppPaths) -> None:
    lines = [
        "# Knowledge Wiki",
        "",
        "## Pages",
        "",
        "- [Project Log](log.md): append-only timeline of artifact ingests and wiki refreshes.",
        "- [Open Coding Style Rules](open_coding_style_rules.md): current open coding preferences, examples, and this-round rules.",
        "- [Open Coding Standard v2](open_coding_standard_v2.md): the current project-level open coding standard and change-type guidance.",
        "- [Axial Coding Style Rules](axial_coding_style_rules.md): current axial coding preferences, mechanism examples, and this-round rules.",
        "- [Axial Coding Standard v2](axial_coding_standard_v2.md): the current project-level axial coding standard and change-type guidance.",
        "- [Selective Coding Style Rules](selective_coding_style_rules.md): current storyline-writing preferences, unresolved-tension policy, and this-round rules.",
        "- [Selective Coding Standard v2](selective_coding_standard_v2.md): the current project-level selective coding standard and change-type guidance.",
        "- [Boundary Cases](boundary_cases.md): cases that are easy to code incorrectly but still fit the project.",
        "- [Counterexamples](counterexamples.md): cases that resist the current storyline or category system.",
        "- [Current Storyline Candidates](current_storyline_candidates.md): latest candidate storylines and unresolved tensions.",
        "- [Cross-Interview Comparisons](cross_interview_comparisons.md): comparative memos about same/opposite/transformed mechanisms across interviews.",
        "- [Category Evolution Memos](category_evolution_memos.md): how axial categories split, merge, rename, and clarify boundaries.",
        "- [Negative Cases](negative_cases.md): cases that press against current categories or storylines.",
        "- [Saturation Tracker](saturation_tracker.md): lightweight status of stable, thin, and still-shifting categories.",
        "- [Researcher Decisions](researcher_decisions.md): human decisions about which revisions should or should not become learning material.",
        "- [Transcript Role Inference Rules](transcript_role_inference_rules.md): transcript-layer role scoring strategy, outline anchors, and manual review focus.",
        "- [Few-Shot Cases](few_shot_cases.md): curated high-value human-edited examples for later style retrieval.",
        "- [Stale Dependency Notes](stale_dependency_notes.md): which selective rounds are current, stale, or still missing upstream metadata.",
        "- [Missing Artifacts](missing_artifacts.md): explicitly tracked missing study inputs and excluded non-study artifacts.",
        "",
        "## Rules",
        "",
        "- Raw sources remain the source of truth and must not be overwritten by the wiki.",
        "- The wiki summarizes style preferences, comparative memos, boundaries, negative cases, saturation notes, and storyline candidates.",
        "- Human-confirmed artifacts take precedence over auto-generated artifacts when extracting lessons.",
        "- Learning review drafts should be checked before their cases are promoted into stable few-shot anchors.",
        "",
    ]
    paths.wiki_index_path().write_text("\n".join(lines), encoding="utf-8")


def append_case(path: Path, title: str, body: str, source: str) -> None:
    existing = path.read_text(encoding="utf-8") if path.exists() else f"# {path.stem.replace('_', ' ').title()}\n"
    if not existing.endswith("\n"):
        existing += "\n"
    block = f"\n## {title}\n\n- Source: {source}\n- Note: {body}\n"
    path.write_text(existing + block, encoding="utf-8")


def refresh_all_wiki(paths: AppPaths, store: IndexStore) -> None:
    initialize_wiki(paths)
    refresh_open_style_rules(paths, store)
    refresh_axial_style_rules(paths, store)
    refresh_selective_style_rules(paths, store)
    refresh_storyline_candidates(paths, store)
    refresh_transcript_role_rules(paths, store)
    refresh_few_shot_cases(paths, store)
    refresh_cross_interview_comparisons(paths, store)
    refresh_category_evolution_memos(paths, store)
    refresh_negative_cases(paths, store)
    refresh_saturation_tracker(paths, store)
    refresh_researcher_decisions(paths, store)
    refresh_stale_dependency_notes(paths, store)
    refresh_missing_artifacts(paths, store)
    refresh_index(paths)

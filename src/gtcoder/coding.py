from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook

from .style import StageStyleContext, build_few_shot_package, match_style_example

RESPONDENT = "\u88ab\u8bbf\u8c08\u8005"

OPEN_COLUMNS = [
    "segment_id",
    "speaker_role",
    "raw_text",
    "context_window",
    "open_code_id",
    "open_code_label",
    "open_code_notes",
    "evidence_span",
    "coder_version",
    "change_note",
]

OPEN_DIFF_COLUMNS = [
    "segment_id",
    "raw_text",
    "auto_open_code",
    "human_open_code",
    "changed_flag",
    "change_type",
    "change_note",
]

AXIAL_COLUMNS = [
    "axial_code_id",
    "axial_label",
    "definition",
    "related_open_code_ids",
    "related_open_code_labels",
    "mechanism_summary",
    "boundary_notes",
    "coder_version",
    "change_note",
]

# Compatibility note:
# The current `axial` engineering layer temporarily carries focused coding
# outputs plus axial-analysis notes. Keep `axial_label` as a category/focused
# code candidate. Relationship or mechanism propositions belong in
# `mechanism_summary`, `boundary_notes`, or future relationship/proposition
# fields rather than in the label itself.

AXIAL_DIFF_COLUMNS = [
    "axial_code_id",
    "auto_axial_label",
    "human_axial_label",
    "auto_definition",
    "human_definition",
    "changed_flag",
    "change_type",
    "change_note",
]

SELECTIVE_COLUMNS = [
    "selective_code_id",
    "core_category",
    "storyline_label",
    "related_axial_code_ids",
    "related_axial_labels",
    "supporting_open_code_ids",
    "supporting_open_code_labels",
    "storyline_summary",
    "process_model_notes",
    "integration_rationale",
    "boundary_or_tension_notes",
    "coder_version",
    "change_note",
]

# Compatibility note:
# The current `selective` engineering layer temporarily carries theoretical
# coding outputs plus selective/core-storyline candidate analysis. Treat these
# rows as candidate integrations, not final theory. Preserve process notes,
# supporting evidence, and unresolved tensions so humans can decide later.

SELECTIVE_DIFF_COLUMNS = [
    "selective_code_id",
    "auto_storyline_label",
    "human_storyline_label",
    "auto_storyline_summary",
    "human_storyline_summary",
    "changed_flag",
    "change_type",
    "change_note",
]

OPEN_LEARNING_REVIEW_COLUMNS = [
    "segment_id",
    "raw_text",
    "auto_open_code",
    "human_open_code",
    "human_revision_reason",
    "detected_change_type",
    "change_explanation",
    "reason_quality",
    "evidence_check",
    "learning_recommendation",
    "learning_note",
    "human_learning_decision",
    "human_learning_note",
]

AXIAL_LEARNING_REVIEW_COLUMNS = [
    "axial_code_id",
    "auto_axial_label",
    "human_axial_label",
    "auto_definition",
    "human_definition",
    "human_revision_reason",
    "detected_change_type",
    "change_explanation",
    "reason_quality",
    "evidence_check",
    "learning_recommendation",
    "learning_note",
    "human_learning_decision",
    "human_learning_note",
]

SELECTIVE_LEARNING_REVIEW_COLUMNS = [
    "selective_code_id",
    "auto_storyline_label",
    "human_storyline_label",
    "auto_storyline_summary",
    "human_storyline_summary",
    "human_revision_reason",
    "detected_change_type",
    "change_explanation",
    "reason_quality",
    "evidence_check",
    "learning_recommendation",
    "learning_note",
    "human_learning_decision",
    "human_learning_note",
]

CLAUSE_SPLIT = re.compile(r"[，,；;。！？!?]")


@dataclass(frozen=True)
class MechanismRule:
    label: str
    note: str
    patterns: tuple[str, ...]


OPEN_MECHANISM_RULES = (
    MechanismRule(
        label="\u60f3\u4ecb\u5165\u4f46\u627e\u4e0d\u5230\u5408\u9002\u505a\u6cd5",
        note="\u4fdd\u7559\u5e2e\u52a9\u610f\u613f\u548c\u884c\u52a8\u65b9\u6cd5\u4e4b\u95f4\u7684\u62c9\u627f\u3002",
        patterns=("想帮", "不知道怎么做", "不知道该怎么做", "纠结", "犹豫"),
    ),
    MechanismRule(
        label="\u5148\u89c2\u5bdf\u4ed6\u4eba\u53cd\u5e94\u518d\u51b3\u5b9a\u81ea\u5df1\u600e\u4e48\u505a",
        note="\u4f53\u73b0\u65c1\u89c2\u8005\u5148\u770b\u7fa4\u4f53\u6c14\u6c1b\u518d\u8c03\u6574\u81ea\u5df1\u7684\u51b3\u7b56\u3002",
        patterns=("先看看", "先看", "别人怎么反应", "其他人怎么反应", "跟着大家"),
    ),
    MechanismRule(
        label="\u628a\u5173\u7cfb\u4eb2\u758f\u5f53\u4f5c\u662f\u5426\u51fa\u624b\u7684\u91cd\u8981\u4f9d\u636e",
        note="\u4fdd\u7559\u5bf9\u719f\u4eba/\u964c\u751f\u4eba\u754c\u9650\u7684\u654f\u611f\u3002",
        patterns=("熟人", "朋友", "同学", "关系好", "认识的人"),
    ),
    MechanismRule(
        label="\u628a\u533f\u540d\u73af\u5883\u7406\u89e3\u4e3a\u66f4\u5bb9\u6613\u51fa\u73b0\u8fc7\u706b\u8a00\u884c",
        note="\u5f3a\u8c03\u5bf9\u533f\u540d\u6027\u5982\u4f55\u653e\u5927\u4f24\u5bb3\u7684\u7406\u89e3\u3002",
        patterns=("匿名", "匿名发言", "匿名的人", "马甲"),
    ),
    MechanismRule(
        label="\u66f4\u503e\u5411\u7528\u79c1\u4e0b\u5b89\u6170\u4ee3\u66ff\u516c\u5f00\u53d1\u8a00",
        note="\u4e0d\u628a\u79c1\u4e0b\u5e2e\u52a9\u8bef\u5199\u6210\u7b80\u5355\u7684\u201c\u5e2e\u52a9\u201d\u3002",
        patterns=("私下", "私底下", "安慰", "单独找她", "不公开"),
    ),
    MechanismRule(
        label="\u5728\u7fa4\u4f53\u538b\u529b\u4e0b\u8ddf\u7740\u9644\u548c\u6216\u8d77\u54c4",
        note="\u4f53\u73b0\u9644\u548c\u5e76\u4e0d\u53ea\u662f\u6001\u5ea6\uff0c\u800c\u662f\u88ab\u73af\u5883\u63a8\u7740\u8d70\u3002",
        patterns=("附和", "跟着附和", "起哄", "跟着说", "跟风"),
    ),
    MechanismRule(
        label="\u56e0\u62c5\u5fc3\u88ab\u8001\u5e08\u6216\u5bb6\u957f\u77e5\u9053\u800c\u9009\u62e9\u6c89\u9ed8",
        note="\u4fdd\u7559\u5916\u90e8\u98ce\u9669\u6743\u8861\u5982\u4f55\u538b\u4f4f\u5e72\u9884\u884c\u52a8\u3002",
        patterns=("老师", "家长", "被知道", "风险", "沉默", "不敢说"),
    ),
    MechanismRule(
        label="\u4f1a\u56e0\u5e73\u53f0\u6c1b\u56f4\u4e0d\u540c\u800c\u8c03\u6574\u81ea\u5df1\u7684\u53cd\u5e94\u65b9\u5f0f",
        note="\u5e73\u53f0\u5dee\u5f02\u8981\u4f5c\u4e3a\u60c5\u5883\u7ebf\u7d22\u4fdd\u7559\uff0c\u4e0d\u88ab\u62b9\u5e73\u3002",
        patterns=("不同平台", "平台的环境", "平台环境", "群里", "评论区", "私聊"),
    ),
    MechanismRule(
        label="\u968f\u7740\u4e8b\u4ef6\u5347\u7ea7\u91cd\u65b0\u8c03\u6574\u81ea\u5df1\u7684\u7acb\u573a",
        note="\u4fdd\u7559\u4e8b\u4ef6\u6f14\u5316\u5e26\u6765\u7684\u51b3\u7b56\u4fee\u6b63\u8fc7\u7a0b\u3002",
        patterns=("升级", "重新考虑", "立场", "变严重", "发展下去"),
    ),
    MechanismRule(
        label="\u628a\u6c42\u52a9\u6216\u52a8\u5458\u4ed6\u4eba\u5f53\u4f5c\u95f4\u63a5\u5e72\u9884",
        note="\u4f53\u73b0\u5e72\u9884\u4e0d\u4e00\u5b9a\u662f\u76f4\u63a5\u51fa\u9762\uff0c\u4e5f\u53ef\u80fd\u662f\u8f6c\u624b\u53d1\u52a8\u3002",
        patterns=("告诉朋友", "让朋友帮", "不直接行动", "找别人帮", "转告"),
    ),
    MechanismRule(
        label="\u88ab\u5632\u8bbd\u6216\u654c\u610f\u6c14\u6c1b\u5427\u53d1\u8a00\u98ce\u9669\u611f\u5f80\u4e0a\u63a8",
        note="\u5f3a\u8c03\u604b\u6015\u3001\u5fc3\u7406\u538b\u529b\u548c\u8868\u8fbe\u6536\u7f29\u4e4b\u95f4\u7684\u5173\u7cfb\u3002",
        patterns=("害怕发言", "更害怕", "被嘲讽", "不敢发言", "怕被骂"),
    ),
    MechanismRule(
        label="\u4e8b\u540e\u56de\u770b\u65f6\u628a\u81ea\u5df1\u5f53\u65f6\u7684\u9009\u62e9\u91cd\u65b0\u8bc4\u4f30",
        note="\u4fdd\u7559\u53cd\u601d\u4e0d\u7b49\u4e8e\u60f3\u6e05\u695a\u4e86\uff0c\u800c\u662f\u4e8b\u540e\u5bf9\u5f53\u65f6\u51b3\u5b9a\u7684\u56de\u770b\u3002",
        patterns=("回想", "事后", "做得更好", "后悔", "现在看"),
    ),
)


def load_seed_rows(path: Path | None) -> list[dict[str, Any]]:
    if not path or not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _write_xlsx(path: Path, columns: list[str], rows: list[dict[str, Any]]) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "data"
    ws.append(columns)
    for row in rows:
        ws.append([row.get(column, "") for column in columns])
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def _read_xlsx(path: Path) -> list[dict[str, Any]]:
    wb = load_workbook(path)
    ws = wb.active
    values = list(ws.values)
    if not values:
        return []
    header = [str(cell) if cell is not None else "" for cell in values[0]]
    rows: list[dict[str, Any]] = []
    for data_row in values[1:]:
        rows.append(
            {
                header[index]: (data_row[index] if index < len(data_row) and data_row[index] is not None else "")
                for index in range(len(header))
            }
        )
    return rows


def write_open_xlsx(path: Path, rows: list[dict[str, Any]]) -> None:
    _write_xlsx(path, OPEN_COLUMNS, rows)


def read_open_xlsx(path: Path) -> list[dict[str, Any]]:
    return _read_xlsx(path)


def write_open_diff_xlsx(path: Path, rows: list[dict[str, Any]]) -> None:
    _write_xlsx(path, OPEN_DIFF_COLUMNS, rows)


def write_open_learning_review_xlsx(path: Path, rows: list[dict[str, Any]]) -> None:
    _write_xlsx(path, OPEN_LEARNING_REVIEW_COLUMNS, rows)


def read_open_learning_review_xlsx(path: Path) -> list[dict[str, Any]]:
    return _read_xlsx(path)


def write_axial_xlsx(path: Path, rows: list[dict[str, Any]]) -> None:
    _write_xlsx(path, AXIAL_COLUMNS, rows)


def read_axial_xlsx(path: Path) -> list[dict[str, Any]]:
    return _read_xlsx(path)


def write_axial_diff_xlsx(path: Path, rows: list[dict[str, Any]]) -> None:
    _write_xlsx(path, AXIAL_DIFF_COLUMNS, rows)


def write_axial_learning_review_xlsx(path: Path, rows: list[dict[str, Any]]) -> None:
    _write_xlsx(path, AXIAL_LEARNING_REVIEW_COLUMNS, rows)


def read_axial_learning_review_xlsx(path: Path) -> list[dict[str, Any]]:
    return _read_xlsx(path)


def write_selective_xlsx(path: Path, rows: list[dict[str, Any]]) -> None:
    _write_xlsx(path, SELECTIVE_COLUMNS, rows)


def read_selective_xlsx(path: Path) -> list[dict[str, Any]]:
    return _read_xlsx(path)


def write_selective_diff_xlsx(path: Path, rows: list[dict[str, Any]]) -> None:
    _write_xlsx(path, SELECTIVE_DIFF_COLUMNS, rows)


def write_selective_learning_review_xlsx(path: Path, rows: list[dict[str, Any]]) -> None:
    _write_xlsx(path, SELECTIVE_LEARNING_REVIEW_COLUMNS, rows)


def read_selective_learning_review_xlsx(path: Path) -> list[dict[str, Any]]:
    return _read_xlsx(path)


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", "", text.strip())


def _keyword_score(text: str, rule: MechanismRule) -> int:
    score = 0
    for pattern in rule.patterns:
        if pattern in text:
            score += max(1, len(pattern) // 2)
    return score


def _seed_score(text: str, seed_row: dict[str, Any]) -> int:
    sentence = str(seed_row.get("sentence", ""))
    overlap = 0
    for token in set(CLAUSE_SPLIT.split(sentence)):
        token = token.strip()
        if token and token in text:
            overlap += len(token)
    return overlap


def _fallback_open_label(text: str, seed_rows: list[dict[str, Any]]) -> tuple[str, str]:
    best_seed = max(seed_rows, key=lambda row: _seed_score(text, row), default=None)
    if best_seed and _seed_score(text, best_seed) > 0:
        return (
            str(best_seed.get("code_label", "\u8d34\u8fd1\u539f\u53e5\u63cf\u8ff0\u4e3b\u4f53\u7684\u5224\u65ad\u6216\u884c\u52a8")),
            str(best_seed.get("notes", "\u6839\u636e\u76f8\u8fd1\u6837\u672c\u56de\u9000\u5230\u8f83\u4fdd\u5b88\u7684\u5f00\u653e\u7f16\u7801\u63cf\u8ff0\u3002")),
        )
    if "\u4e0d" in text or "\u6ca1" in text:
        return (
            "\u5728\u5e72\u9884\u53ef\u80fd\u6027\u9762\u524d\u51fa\u73b0\u9000\u7f29\u6216\u4fdd\u7559",
            "\u6587\u672c\u5448\u73b0\u4e86\u62d2\u7edd\u3001\u9000\u540e\u6216\u65e0\u6cd5\u76f4\u63a5\u884c\u52a8\u7684\u7ebf\u7d22\u3002",
        )
    return (
        "\u987a\u7740\u539f\u53e5\u53bb\u63cf\u8ff0\u5f53\u4e8b\u4eba\u600e\u4e48\u5224\u65ad\u3001\u600e\u4e48\u884c\u52a8",
        "\u672a\u547d\u4e2d\u663e\u6027\u673a\u5236\u7ebf\u7d22\uff0c\u56de\u5230\u8d34\u8fd1\u539f\u53e5\u7684\u5f00\u653e\u7f16\u7801\u3002",
    )


def rule_based_open_label(text: str, seed_rows: list[dict[str, Any]]) -> tuple[str, str]:
    normalized = _normalize_text(text)
    scored = sorted(
        (
            (_keyword_score(normalized, rule), index, rule)
            for index, rule in enumerate(OPEN_MECHANISM_RULES)
        ),
        reverse=True,
    )
    if scored and scored[0][0] > 0:
        top_score = scored[0][0]
        matched = [item[2] for item in scored if item[0] == top_score][:2]
        if len(matched) == 1:
            return matched[0].label, matched[0].note
        return (
            "\u5148\u611f\u5230\u60f3\u4ecb\u5165\uff0c\u4f46\u53c8\u5728\u73af\u5883\u62c9\u529b\u91cc\u4fee\u6b63\u81ea\u5df1\u7684\u505a\u6cd5",
            "\u540c\u4e00\u53e5\u8bdd\u91cc\u540c\u65f6\u51fa\u73b0\u4e86\u4ecb\u5165\u610f\u613f\u548c\u73af\u5883\u7ea6\u675f\uff0c\u9700\u4fdd\u7559\u8fd9\u79cd\u62c9\u627f\u3002",
        )
    return _fallback_open_label(normalized, seed_rows)


def _context_window(texts: list[str], index: int) -> str:
    prev_text = texts[index - 1] if index - 1 >= 0 else ""
    curr_text = texts[index]
    next_text = texts[index + 1] if index + 1 < len(texts) else ""
    return " | ".join(part for part in (prev_text, curr_text, next_text) if part)


def classify_open_change_type(raw_text: str, auto_label: str, human_label: str) -> str:
    if auto_label == human_label:
        return "unchanged"

    lowered_auto = auto_label.strip()
    lowered_human = human_label.strip()
    text = raw_text.strip()

    if any(token in text for token in ("但", "又", "怕", "后来", "其实")) and not any(token in lowered_auto for token in ("但", "又", "怕", "后来", "其实")):
        return "lost_tension_restored"
    if any(token in text for token in ("平台", "匿名", "群里", "评论区", "私信", "马甲")) and not any(token in lowered_auto for token in ("平台", "匿名", "群里", "评论区", "私信", "马甲")):
        return "context_restored"
    if any(token in lowered_auto for token in ("影响", "因素", "压力", "意愿", "理解", "变化")) and len(lowered_human) > len(lowered_auto):
        return "topic_to_process"
    if any(token in lowered_auto for token in ("风险评估", "道德判断", "情绪变化", "理解", "判断")) and lowered_human != lowered_auto:
        return "abstract_to_grounded"
    if any(token in text for token in ("挂人", "带节奏", "开盒", "马甲")) and not any(token in lowered_auto for token in ("挂人", "带节奏", "开盒", "马甲")):
        return "in_vivo_restored"
    if any(token in lowered_auto for token in ("责任分散", "认知失调", "去个体化", "旁观者效应")):
        return "researcher_view_to_participant_view"
    if "；" in text or "、" in text:
        return "split_multi_meaning_unit"
    return "abstract_to_grounded"


def generate_open_rows(
    interview_id: str,
    segments: list[dict[str, str]],
    seed_rows: list[dict[str, Any]],
    style_context: StageStyleContext | None = None,
) -> list[dict[str, Any]]:
    respondent_segments = [segment for segment in segments if segment["speaker_role"] == RESPONDENT]
    respondent_texts = [segment["raw_text"] for segment in respondent_segments]
    rows: list[dict[str, Any]] = []
    for respondent_index, segment in enumerate(respondent_segments, start=1):
        few_shot = build_few_shot_package(segment["raw_text"], style_context, max_examples=3) if style_context else None
        matched_example = few_shot.examples[0].example if few_shot and few_shot.examples else None
        if matched_example is not None:
            label = matched_example.preferred_label
            note = f"Style-aware few-shot matched from {matched_example.origin}"
            if len(few_shot.examples) > 1:
                note = f"{note}; {len(few_shot.examples)} similar cases retrieved."
        else:
            label, note = rule_based_open_label(segment["raw_text"], seed_rows)
            if style_context and "ocs_v2_guardrail" in style_context.signals and any(token in label for token in ("影响", "因素", "压力", "意愿", "理解", "变化")):
                label = f"顺着原句去描述当事人如何判断和行动：{segment['raw_text'][:18]}"
                note = f"{note} OCS v2 guardrail: avoid theme/variable-style labels."
            if style_context and "preserve_context" in style_context.signals:
                note = f"{note} Style rule: preserve situational context."
            if style_context and "preserve_tension" in style_context.signals:
                note = f"{note} Style rule: preserve tension and hesitation."
        rows.append(
            {
                "segment_id": f"{interview_id}_SEG{respondent_index:03d}",
                "speaker_role": RESPONDENT,
                "raw_text": segment["raw_text"],
                "context_window": _context_window(respondent_texts, respondent_index - 1),
                "open_code_id": f"{interview_id}_OC{respondent_index:03d}",
                "open_code_label": label,
                "open_code_notes": note,
                "evidence_span": segment["raw_text"],
                "coder_version": "auto_v4_style_aware_few_shot" if style_context else "auto_v2_rule_seeded",
            }
        )
    return rows


def generate_open_diff_rows(auto_rows: list[dict[str, Any]], human_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    human_by_segment = {str(row.get("segment_id", "")): row for row in human_rows}
    diff_rows: list[dict[str, Any]] = []
    for auto_row in auto_rows:
        segment_id = str(auto_row.get("segment_id", ""))
        human_row = human_by_segment.get(segment_id, {})
        auto_label = str(auto_row.get("open_code_label", ""))
        human_label = str(human_row.get("open_code_label", ""))
        change_note = str(human_row.get("change_note", ""))
        change_type = classify_open_change_type(str(auto_row.get("raw_text", "")), auto_label, human_label)
        diff_rows.append(
            {
                "segment_id": segment_id,
                "raw_text": auto_row.get("raw_text", ""),
                "auto_open_code": auto_label,
                "human_open_code": human_label,
                "changed_flag": auto_label != human_label,
                "change_type": change_type,
                "change_note": change_note,
            }
        )
    return diff_rows


def _append_group(groups: dict[str, list[dict[str, Any]]], key: str, row: dict[str, Any]) -> None:
    groups.setdefault(key, []).append(row)


def _group_open_rows(open_rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in open_rows:
        label = str(row.get("open_code_label", ""))
        raw_text = str(row.get("raw_text", ""))
        merged = f"{label} {raw_text}"
        if any(token in merged for token in ("\u533f\u540d", "\u5e73\u53f0", "\u7fa4\u91cc", "\u8bc4\u8bba\u533a")):
            _append_group(groups, "\u5bf9\u4e8b\u4ef6\u73af\u5883\u7684\u611f\u77e5\u4e0e\u7406\u89e3", row)
        if any(token in merged for token in ("\u770b\u522b\u4eba", "\u5176\u4ed6\u4eba", "\u9644\u548c", "\u8d77\u54c4", "\u7fa4\u4f53")):
            _append_group(groups, "\u7fa4\u4f53\u6c14\u6c1b\u5982\u4f55\u63a8\u7740\u65c1\u89c2\u8005\u505a\u51b3\u5b9a", row)
        if any(token in merged for token in ("\u719f\u4eba", "\u670b\u53cb", "\u8001\u5e08", "\u5bb6\u957f", "\u98ce\u9669", "\u6c89\u9ed8")):
            _append_group(groups, "\u5173\u7cfb\u8fd1\u8fdc\u548c\u98ce\u9669\u6743\u8861\u5982\u4f55\u754c\u5b9a\u81ea\u5df1\u7684\u4f4d\u7f6e", row)
        if any(token in merged for token in ("\u79c1\u4e0b", "\u95f4\u63a5", "\u5b89\u6170", "\u5e72\u9884", "\u5e2e")):
            _append_group(groups, "\u65c1\u89c2\u8005\u4f1a\u5728\u516c\u5f00\u3001\u79c1\u4e0b\u4e0e\u95f4\u63a5\u4ecb\u5165\u4e4b\u95f4\u5206\u6d41", row)
        if any(token in merged for token in ("\u5347\u7ea7", "\u91cd\u65b0\u8003\u8651", "\u7acb\u573a", "\u4e8b\u540e", "\u56de\u60f3")):
            _append_group(groups, "\u4e8b\u4ef6\u6f14\u5316\u548c\u4e8b\u540e\u56de\u770b\u4f1a\u53cd\u8fc7\u6765\u91cd\u5199\u5148\u524d\u7684\u5224\u65ad", row)
        if any(token in merged for token in ("\u5bb3\u6015", "\u5632\u8bbd", "\u4e0d\u6562", "\u5fc3\u7406", "\u6050\u60e7")):
            _append_group(groups, "\u654c\u610f\u6c1b\u56f4\u4f1a\u628a\u53d1\u58f0\u98ce\u9669\u611f\u4e00\u6b65\u63a8\u9ad8", row)

    return groups


def _focused_axial_label(label: str, evidence: str = "") -> str:
    """Keep `axial_label` as a focused category candidate, not a mechanism sentence."""

    text = f"{label} {evidence}"
    if "匿名" in text or "马甲" in text or "实名" in text:
        return "匿名性感知"
    if "群体气氛" in text or "群体风向" in text or "起哄" in text or "附和" in text:
        return "群体气氛"
    if "排斥" in text or "踢出群" in text or "嘲讽" in text:
        return "群体排斥"
    if "风险" in text or "害怕" in text or "不敢" in text or "被认出" in text:
        return "旁观者风险感知"
    if "私下" in text or "间接" in text or "安慰" in text or "低可见" in text:
        return "低可见支持"
    if "事件演化" in text or "升级" in text or "反转" in text or "事后" in text:
        return "事件演化"
    if "平台" in text or "评论区" in text or "可见性" in text:
        return "平台特性"
    if "公开" in text or "干预" in text or "介入" in text or "分流" in text:
        return "介入方式分流"
    return label


def generate_axial_rows(
    round_id: str,
    open_rows: list[dict[str, Any]],
    seed_rows: list[dict[str, Any]],
    style_context: StageStyleContext | None = None,
) -> list[dict[str, Any]]:
    """Generate the current focused/axial compatibility layer.

    The function name stays `axial` for CLI/file compatibility, but the row
    label should be a focused category candidate. Mechanism propositions should
    stay in memo fields, not become category names.
    """

    seed_defs = {str(row.get("axial_label", "")): str(row.get("definition", "")) for row in seed_rows}
    grouped = _group_open_rows(open_rows)
    rows: list[dict[str, Any]] = []
    for index, (label, grouped_rows) in enumerate(grouped.items(), start=1):
        related_ids = [str(row["open_code_id"]) for row in grouped_rows]
        related_labels = [str(row["open_code_label"]) for row in grouped_rows]
        retrieval_query = f"{label} {' '.join(related_labels)}"
        few_shot = build_few_shot_package(retrieval_query, style_context, max_examples=2) if style_context else None
        mechanism_reference = label
        if few_shot and few_shot.examples:
            top_example = few_shot.examples[0].example
            mechanism_reference = top_example.preferred_label
            label = _focused_axial_label(top_example.preferred_label, retrieval_query)
        else:
            top_example = None
            label = _focused_axial_label(label, retrieval_query)
        definition = seed_defs.get(
            label,
            f"\u8fd9\u4e2a\u517c\u5bb9\u5c42\u8303\u7574\u5019\u9009\u4e0d\u662f\u7b80\u5355\u5730\u628a\u76f8\u4f3c\u53e5\u5b50\u653e\u5728\u4e00\u8d77\uff0c\u800c\u662f\u628a\u201c{label}\u201d\u4f5c\u4e3a\u53ef\u7ee7\u7eed\u4eba\u5de5\u4fee\u8ba2\u7684 focused category candidate\uff0c\u5e76\u5728\u8bf4\u660e\u5b57\u6bb5\u4fdd\u7559\u673a\u5236\u5173\u7cfb\u3002",
        )
        if top_example is not None:
            definition = f"{top_example.note} Retrieved from few-shot case {top_example.origin}."
        mechanism_summary = (
            f"\u8fd9\u4e9b\u5f00\u653e\u7f16\u7801\u90fd\u5728\u8bf4\u660e\uff1a{mechanism_reference}\uff0c"
            "\u5e76\u4e14\u8fd9\u79cd\u673a\u5236\u4e0d\u662f\u5355\u4e00\u7ed3\u679c\uff0c\u800c\u662f\u5728\u4e0d\u540c\u60c5\u5883\u4e0b\u63a8\u52a8\u65c1\u89c2\u8005\u53bb\u5e2e\u3001\u9000\u3001\u9644\u548c\u6216\u6539\u53d8\u7acb\u573a\u3002"
        )
        if mechanism_reference != label:
            mechanism_summary += f" The category label is kept as focused candidate `{label}` instead of a mechanism sentence."
        if top_example is not None and top_example.note:
            mechanism_summary += f" Few-shot rationale: {top_example.note}"
        if few_shot and few_shot.examples:
            mechanism_summary += f" Retrieved {len(few_shot.examples)} few-shot case(s) from human axial revisions."
        if style_context and "mechanism_first" in style_context.signals:
            mechanism_summary += " This round keeps shared mechanism ahead of surface similarity."
        boundary_notes = "\u4fdd\u7559\u5185\u90e8\u5dee\u5f02\uff0c\u907f\u514d\u628a\u4e0d\u540c\u9636\u6bb5\u7684\u6750\u6599\u786c\u5e76\u6210\u4e00\u4e2a\u4e3b\u9898\u6876\u3002"
        if style_context and "boundary_first" in style_context.signals:
            boundary_notes += " Keep category boundaries explicit when processes diverge."
        rows.append(
            {
                "axial_code_id": f"{round_id}_AC{index:03d}",
                "axial_label": label,
                "definition": definition,
                "related_open_code_ids": ", ".join(related_ids),
                "related_open_code_labels": " | ".join(related_labels),
                "mechanism_summary": mechanism_summary,
                "boundary_notes": boundary_notes,
                "coder_version": "auto_v4_style_aware_few_shot" if style_context else "auto_v2_mechanism_first",
            }
        )
    return rows


def _is_generic_axial_bucket(label: str) -> bool:
    generic_tokens = (
        "\u56e0\u7d20",
        "\u5dee\u5f02",
        "\u884c\u4e3a",
        "\u53cd\u5e94",
        "\u5f71\u54cd",
        "\u8fc7\u7a0b",
        "\u60c5\u7eea",
        "\u5e73\u53f0",
        "\u5b66\u751f",
    )
    return any(token in label for token in generic_tokens)


def classify_axial_change_type(
    auto_label: str,
    human_label: str,
    auto_definition: str,
    human_definition: str,
) -> str:
    if auto_label == human_label and auto_definition == human_definition:
        return "unchanged"

    if _is_generic_axial_bucket(auto_label) and not _is_generic_axial_bucket(human_label):
        return "topic_bucket_to_mechanism"

    if auto_label == human_label and human_definition != auto_definition:
        if any(token in human_definition for token in ("\u4e0d\u5305\u542b", "\u4ec5\u9650", "\u9002\u7528\u4e8e", "\u800c\u975e", "\u4e0d\u9002\u7528")):
            return "boundary_clarified"
        return "mechanism_strengthened"

    if any(token in human_label + human_definition for token in ("\u5dee\u5f02", "\u5206\u6d41", "\u516c\u5f00", "\u79c1\u4e0b", "\u5185\u90e8", "\u4e0d\u540c")):
        return "internal_variation_restored"

    if any(token in auto_label for token in ("\u4e3b\u7ebf", "\u51b3\u5b9a\u8def\u5f84", "\u51b3\u5b9a", "\u53d1\u5c55")) and not any(
        token in human_label for token in ("\u4e3b\u7ebf", "\u51b3\u5b9a\u8def\u5f84")
    ):
        return "premature_storyline_removed"

    return "mechanism_strengthened"


def generate_axial_diff_rows(auto_rows: list[dict[str, Any]], human_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    human_by_id = {str(row.get("axial_code_id", "")): row for row in human_rows}
    rows: list[dict[str, Any]] = []
    for auto_row in auto_rows:
        axial_id = str(auto_row.get("axial_code_id", ""))
        human_row = human_by_id.get(axial_id, {})
        auto_label = str(auto_row.get("axial_label", ""))
        human_label = str(human_row.get("axial_label", ""))
        auto_definition = str(auto_row.get("definition", ""))
        human_definition = str(human_row.get("definition", ""))
        changed_flag = auto_label != human_label or auto_definition != human_definition
        rows.append(
            {
                "axial_code_id": axial_id,
                "auto_axial_label": auto_label,
                "human_axial_label": human_label,
                "auto_definition": auto_definition,
                "human_definition": human_definition,
                "changed_flag": changed_flag,
                "change_type": classify_axial_change_type(
                    auto_label=auto_label,
                    human_label=human_label,
                    auto_definition=auto_definition,
                    human_definition=human_definition,
                ),
                "change_note": str(human_row.get("change_note", "")),
            }
        )
    return rows


def generate_selective_rows(
    round_id: str,
    axial_rows: list[dict[str, Any]],
    seed_rows: list[dict[str, Any]],
    style_context: StageStyleContext | None = None,
) -> list[dict[str, Any]]:
    """Generate the current theoretical/selective compatibility layer.

    The function name stays `selective` for CLI/file compatibility. Outputs are
    theoretical/storyline candidates with tensions and evidence links, not final
    grounded theory conclusions.
    """

    axial_ids = [str(row["axial_code_id"]) for row in axial_rows]
    axial_labels = [str(row.get("axial_label", "")) for row in axial_rows]
    supporting_open_ids: list[str] = []
    supporting_open_labels: list[str] = []
    for row in axial_rows:
        supporting_open_ids.extend(
            [part.strip() for part in str(row.get("related_open_code_ids", "")).split(",") if part.strip()]
        )
        supporting_open_labels.extend(
            [part.strip() for part in str(row.get("related_open_code_labels", "")).split("|") if part.strip()]
        )
    supporting_open_ids = list(dict.fromkeys(supporting_open_ids))
    supporting_open_labels = list(dict.fromkeys(supporting_open_labels))
    seed_defs = {str(row.get("selective_label", "")): str(row.get("definition", "")) for row in seed_rows}
    candidate_prefix = "\u4e3b\u7ebf\u5019\u9009\uff1a"
    tension_suffix = " \u4fdd\u7559 unresolved tension \u4ee5\u907f\u514d\u8fc7\u65e9\u5c01\u53e3\u3002" if style_context and "keep_unresolved_tension" in style_context.signals else ""
    process_prefix = "\u4ece\u4e8b\u4ef6\u8fdb\u5165\u3001\u98ce\u9669\u5224\u65ad\u5230\u884c\u4e3a\u5206\u6d41\u7684\u52a8\u6001\u8fc7\u7a0b\uff1a" if style_context and "scs_process_first" in style_context.signals else ""
    context_suffix = " \u4fdd\u7559\u4e2d\u5b66\u751f\u3001\u7f51\u7edc\u5e73\u53f0\u3001\u533f\u540d\u6027\u4e0e\u4e8b\u4ef6\u6f14\u5316\u7b49\u7814\u7a76\u60c5\u5883\u3002" if style_context and "scs_context_first" in style_context.signals else ""
    integration_rationale = (
        "\u8fd9\u6761\u4e3b\u7ebf\u5019\u9009\u662f\u4e00\u4e2a\u6682\u65f6\u6027\u6574\u5408\uff0c\u5728\u8f74\u5fc3\u8303\u7574\u5df2\u7ecf\u5b8c\u6210\u4e2d\u5c42\u6574\u5408\u7684\u57fa\u7840\u4e0a\uff0c"
        "\u518d\u5411\u4e0a\u8bf4\u660e\u5b83\u4eec\u600e\u4e48\u88ab\u540c\u4e00\u6761\u89e3\u91ca\u8def\u5f84\u4e32\u8d77\u6765\uff0c"
        "\u540c\u65f6\u4fdd\u7559\u53ef\u56de\u6307\u7684 axial/open \u652f\u6491\uff1b\u5173\u7cfb\u547d\u9898\u5019\u9009\u53ea\u8fdb\u5165\u8bf4\u660e\u5b57\u6bb5\uff0c\u4e0d\u76f4\u63a5\u5f53\u4f5c\u5b9a\u7a3f\u7ed3\u8bba\u3002"
    )

    return [
        {
            "selective_code_id": f"{round_id}_SC001",
            "core_category": "\u6838\u5fc3\u8303\u7574\u5019\u9009\uff1a\u7f51\u7edc\u6b3a\u51cc\u65c1\u89c2\u8005\u5e72\u9884\u51b3\u7b56\u8fc7\u7a0b",
            "storyline_label": f"{candidate_prefix}\u65c1\u89c2\u8005\u5982\u4f55\u4ece\u611f\u77e5\u4e8b\u4ef6\u8d70\u5230\u4e0d\u540c\u7684\u5e72\u9884\u5206\u6d41",
            "related_axial_code_ids": ", ".join(axial_ids),
            "related_axial_labels": " | ".join(axial_labels),
            "supporting_open_code_ids": ", ".join(supporting_open_ids),
            "supporting_open_code_labels": " | ".join(supporting_open_labels),
            "storyline_summary": seed_defs.get(
                "\u7f51\u7edc\u6b3a\u51cc\u65c1\u89c2\u8005\u5e72\u9884\u51b3\u7b56\u8fc7\u7a0b",
                process_prefix + "\u8fd9\u662f\u6682\u65f6\u6027\u6574\u5408\uff1a\u4e3b\u7ebf\u5019\u9009\u4e0d\u662f\u7b80\u5355\u7684\u201c\u662f\u5426\u5e72\u9884\u201d\uff0c\u800c\u662f\u65c1\u89c2\u8005\u5982\u4f55\u5728\u4e8b\u4ef6\u611f\u77e5\u3001\u7fa4\u4f53\u6c1b\u56f4\u3001\u5173\u7cfb\u8fd1\u8fdc\u3001\u98ce\u9669\u6743\u8861\u548c\u5e73\u53f0\u60c5\u5883\u4e4b\u95f4\u4e0d\u65ad\u4fee\u6b63\u81ea\u5df1\u7684\u7acb\u573a\uff0c\u6700\u540e\u5206\u6d41\u4e3a\u516c\u5f00\u5e72\u9884\u3001\u79c1\u4e0b\u5e2e\u52a9\u3001\u95f4\u63a5\u52a8\u5458\u3001\u6c89\u9ed8\u6216\u9644\u548c\u7b49\u4e0d\u540c\u884c\u52a8\u3002" + context_suffix,
            ),
            "process_model_notes": "\u5173\u7cfb\u547d\u9898\u5019\u9009\uff1a\u4fdd\u7559\u52a8\u6001\u8fc7\u7a0b\uff0c\u5f3a\u8c03\u4e8b\u4ef6\u6f14\u5316\u4f1a\u53cd\u8fc7\u6765\u91cd\u5199\u65e9\u5148\u7684\u5224\u65ad\u3002",
            "integration_rationale": integration_rationale,
            "boundary_or_tension_notes": "\u5f20\u529b / recheck note\uff1a\u4e0d\u628a\u5e72\u9884\u3001\u6c89\u9ed8\u3001\u9644\u548c\u538b\u6210\u4e00\u6761\u5355\u5411\u5ea6\u8def\u5f84\uff0c\u800c\u662f\u628a\u5b83\u4eec\u770b\u4f5c\u5728\u4e0d\u540c\u62c9\u529b\u4e0b\u53ef\u80fd\u51fa\u73b0\u7684\u5206\u6d41\u7ed3\u679c\uff1b\u82e5\u67d0\u4e2a axial/focused \u8303\u7574\u652f\u6491\u4e0d\u8db3\uff0c\u53ea\u751f\u6210 recheck \u63d0\u793a\uff0c\u4e0d\u81ea\u52a8\u4fee\u6539\u4e0a\u6e38\u7ed3\u679c\u3002" + tension_suffix,
            "coder_version": "auto_v4_style_aware_few_shot" if style_context else "auto_v2_storyline",
        },
        {
            "selective_code_id": f"{round_id}_SC002",
            "core_category": "\u6838\u5fc3\u8303\u7574\u5019\u9009\uff1a\u533f\u540d\u6027\u4e0e\u5e73\u53f0\u5dee\u5f02\u4e0b\u7684\u65c1\u89c2\u8005\u884c\u4e3a\u8c03\u8282",
            "storyline_label": f"{candidate_prefix}\u60c5\u5883\u600e\u4e48\u628a\u540c\u4e00\u4e2a\u65c1\u89c2\u8005\u63a8\u5411\u4e0d\u540c\u7684\u9009\u62e9",
            "related_axial_code_ids": ", ".join(axial_ids),
            "related_axial_labels": " | ".join(axial_labels),
            "supporting_open_code_ids": ", ".join(supporting_open_ids),
            "supporting_open_code_labels": " | ".join(supporting_open_labels),
            "storyline_summary": seed_defs.get(
                "\u533f\u540d\u6027\u4e0e\u5e73\u53f0\u5f71\u54cd",
                process_prefix + "\u8fd9\u662f\u6682\u65f6\u6027\u6574\u5408\uff1a\u4e0d\u540c\u5e73\u53f0\u7684\u53ef\u89c1\u5ea6\u3001\u56de\u5e94\u901f\u5ea6\u548c\u533f\u540d\u7a0b\u5ea6\uff0c\u4f1a\u6539\u53d8\u65c1\u89c2\u8005\u5bf9\u4e8b\u4ef6\u4e25\u91cd\u6027\u3001\u81ea\u8eab\u98ce\u9669\u548c\u5e72\u9884\u6210\u672c\u7684\u7406\u89e3\uff0c\u8fdb\u800c\u8c03\u8282\u4ed6\u4eec\u6700\u540e\u8d70\u5411\u4ec0\u4e48\u6837\u7684\u884c\u52a8\u65b9\u5f0f\u3002" + context_suffix,
            ),
            "process_model_notes": "\u5173\u7cfb\u547d\u9898\u5019\u9009\uff1a\u60c5\u5883\u4e0d\u662f\u80cc\u666f\u677f\uff0c\u800c\u662f\u4f1a\u5b9e\u9645\u6539\u53d8\u51b3\u7b56\u65b9\u5411\u7684\u8c03\u8282\u6761\u4ef6\u3002",
            "integration_rationale": integration_rationale,
            "boundary_or_tension_notes": "\u5f20\u529b / recheck note\uff1a\u4e0d\u5f3a\u9020\u5355\u4e00\u4e3b\u7ebf\uff0c\u5141\u8bb8\u540c\u4e00\u4eba\u5728\u4e0d\u540c\u5e73\u53f0\u548c\u4e8b\u4ef6\u8282\u70b9\u4e0a\u51fa\u73b0\u4e0d\u4e00\u6837\u7684\u53cd\u5e94\uff1b\u82e5\u5e73\u53f0\u7279\u6027\u8303\u7574\u8fc7\u5bbd\uff0c\u53ea\u8bb0\u5f55 recheck \u63d0\u793a\u7ed9\u4eba\u5de5\u590d\u6838\u3002" + tension_suffix,
            "coder_version": "auto_v4_style_aware_few_shot" if style_context else "auto_v2_storyline",
        },
    ]


def classify_selective_change_type(
    auto_storyline_label: str,
    human_storyline_label: str,
    auto_storyline_summary: str,
    human_storyline_summary: str,
    human_tension_notes: str,
) -> str:
    if (
        auto_storyline_label == human_storyline_label
        and auto_storyline_summary == human_storyline_summary
        and not human_tension_notes.strip()
    ):
        return "unchanged"

    if any(token in auto_storyline_label for token in ("\u73af\u5883", "\u5f71\u54cd", "\u8fc7\u7a0b", "\u9009\u62e9")) and any(
        token in human_storyline_label for token in ("\u5206\u6d41", "\u6743\u8861", "\u8def\u5f84", "\u91cd\u7ec4")
    ):
        return "summary_to_storyline"

    if any(token in human_storyline_summary for token in ("\u8fc7\u7a0b", "\u4ece", "\u5230", "\u5206\u6d41", "\u53cd\u9988", "\u6f14\u5316")) and not any(
        token in auto_storyline_summary for token in ("\u8fc7\u7a0b", "\u5206\u6d41", "\u53cd\u9988", "\u6f14\u5316")
    ):
        return "dynamic_process_restored"

    if any(token in human_storyline_label + human_storyline_summary for token in ("\u4e2d\u5b66\u751f", "\u5e73\u53f0", "\u533f\u540d", "\u9ad8\u53ef\u89c1", "\u719f\u4eba")) and not any(
        token in auto_storyline_label + auto_storyline_summary for token in ("\u4e2d\u5b66\u751f", "\u5e73\u53f0", "\u533f\u540d", "\u9ad8\u53ef\u89c1", "\u719f\u4eba")
    ):
        return "context_restored"

    if human_tension_notes.strip():
        return "tension_reintroduced"

    if any(token in auto_storyline_label + auto_storyline_summary for token in ("\u6a21\u578b", "\u552f\u4e00", "\u603b\u6a21\u578b", "\u7406\u8bba")) and not any(
        token in human_storyline_label + human_storyline_summary for token in ("\u6a21\u578b", "\u552f\u4e00", "\u603b\u6a21\u578b")
    ):
        return "premature_finalization_removed"

    return "overabstracted_fixed"


def generate_selective_diff_rows(auto_rows: list[dict[str, Any]], human_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    human_by_id = {str(row.get("selective_code_id", "")): row for row in human_rows}
    rows: list[dict[str, Any]] = []
    for auto_row in auto_rows:
        selective_id = str(auto_row.get("selective_code_id", ""))
        human_row = human_by_id.get(selective_id, {})
        auto_label = str(auto_row.get("storyline_label", ""))
        human_label = str(human_row.get("storyline_label", ""))
        auto_summary = str(auto_row.get("storyline_summary", ""))
        human_summary = str(human_row.get("storyline_summary", ""))
        human_tension = str(human_row.get("boundary_or_tension_notes", ""))
        changed_flag = auto_label != human_label or auto_summary != human_summary or human_tension != str(auto_row.get("boundary_or_tension_notes", ""))
        rows.append(
            {
                "selective_code_id": selective_id,
                "auto_storyline_label": auto_label,
                "human_storyline_label": human_label,
                "auto_storyline_summary": auto_summary,
                "human_storyline_summary": human_summary,
                "changed_flag": changed_flag,
                "change_type": classify_selective_change_type(
                    auto_storyline_label=auto_label,
                    human_storyline_label=human_label,
                    auto_storyline_summary=auto_summary,
                    human_storyline_summary=human_summary,
                    human_tension_notes=human_tension,
                ),
                "change_note": str(human_row.get("change_note", "")),
            }
        )
    return rows


def _truthy_changed(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"true", "1", "yes", "y"}


def _reason_quality(reason: str) -> str:
    normalized = re.sub(r"\s+", " ", reason.strip())
    if not normalized:
        return "missing"
    if len(normalized) < 12:
        return "weak"
    reason_markers = (
        "because",
        "why",
        "reason",
        "restore",
        "retains",
        "keeps",
        "avoid",
        "补",
        "因为",
        "理由",
        "保留",
        "避免",
        "体现",
    )
    return "strong" if any(marker in normalized for marker in reason_markers) else "partial"


def _learning_recommendation(changed_flag: Any, change_type: str, reason_quality: str) -> str:
    if not _truthy_changed(changed_flag) or change_type == "unchanged":
        return "memo_only"
    if reason_quality == "strong":
        return "learnable"
    if reason_quality == "partial":
        return "learnable_with_note"
    return "hold_for_human_review"


def _learning_note(change_type: str, recommendation: str) -> str:
    if recommendation == "learnable":
        return f"Candidate rule: learn this {change_type} revision as a style anchor after human acceptance."
    if recommendation == "learnable_with_note":
        return f"Candidate rule with caution: {change_type} is useful, but the revision reason should be sharpened."
    if recommendation == "memo_only":
        return "Use as an alignment memo only; this row does not show a substantive human correction."
    return "Do not write this into style rules or few-shot anchors until the revision reason is reviewed."


def _evidence_check(*values: str) -> str:
    joined = " ".join(value.strip() for value in values if value and value.strip())
    return "present" if joined else "missing"


def generate_open_learning_review_rows(diff_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row in diff_rows:
        change_type = str(row.get("change_type", ""))
        reason = str(row.get("change_note", ""))
        quality = _reason_quality(reason)
        recommendation = _learning_recommendation(row.get("changed_flag", False), change_type, quality)
        rows.append(
            {
                "segment_id": row.get("segment_id", ""),
                "raw_text": row.get("raw_text", ""),
                "auto_open_code": row.get("auto_open_code", ""),
                "human_open_code": row.get("human_open_code", ""),
                "human_revision_reason": reason,
                "detected_change_type": change_type,
                "change_explanation": f"Auto open code was revised using `{change_type}`.",
                "reason_quality": quality,
                "evidence_check": _evidence_check(str(row.get("raw_text", "")), str(row.get("human_open_code", ""))),
                "learning_recommendation": recommendation,
                "learning_note": _learning_note(change_type, recommendation),
                "human_learning_decision": "",
                "human_learning_note": "",
            }
        )
    return rows


def generate_axial_learning_review_rows(diff_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row in diff_rows:
        change_type = str(row.get("change_type", ""))
        reason = str(row.get("change_note", ""))
        quality = _reason_quality(reason)
        recommendation = _learning_recommendation(row.get("changed_flag", False), change_type, quality)
        rows.append(
            {
                "axial_code_id": row.get("axial_code_id", ""),
                "auto_axial_label": row.get("auto_axial_label", ""),
                "human_axial_label": row.get("human_axial_label", ""),
                "auto_definition": row.get("auto_definition", ""),
                "human_definition": row.get("human_definition", ""),
                "human_revision_reason": reason,
                "detected_change_type": change_type,
                "change_explanation": f"Auto axial category was revised using `{change_type}`.",
                "reason_quality": quality,
                "evidence_check": _evidence_check(str(row.get("human_axial_label", "")), str(row.get("human_definition", ""))),
                "learning_recommendation": recommendation,
                "learning_note": _learning_note(change_type, recommendation),
                "human_learning_decision": "",
                "human_learning_note": "",
            }
        )
    return rows


def generate_selective_learning_review_rows(diff_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row in diff_rows:
        change_type = str(row.get("change_type", ""))
        reason = str(row.get("change_note", ""))
        quality = _reason_quality(reason)
        recommendation = _learning_recommendation(row.get("changed_flag", False), change_type, quality)
        rows.append(
            {
                "selective_code_id": row.get("selective_code_id", ""),
                "auto_storyline_label": row.get("auto_storyline_label", ""),
                "human_storyline_label": row.get("human_storyline_label", ""),
                "auto_storyline_summary": row.get("auto_storyline_summary", ""),
                "human_storyline_summary": row.get("human_storyline_summary", ""),
                "human_revision_reason": reason,
                "detected_change_type": change_type,
                "change_explanation": f"Auto selective storyline was revised using `{change_type}`.",
                "reason_quality": quality,
                "evidence_check": _evidence_check(str(row.get("human_storyline_label", "")), str(row.get("human_storyline_summary", ""))),
                "learning_recommendation": recommendation,
                "learning_note": _learning_note(change_type, recommendation),
                "human_learning_decision": "",
                "human_learning_note": "",
            }
        )
    return rows


def write_selective_storyline_md(path: Path, rows: list[dict[str, Any]]) -> None:
    lines = ["# Selective Storyline", ""]
    for row in rows:
        lines.extend(
            [
                f"## {row['storyline_label']}",
                "",
                f"- \u6838\u5fc3\u8303\u7574\uff1a{row['core_category']}",
                f"- \u76f8\u5173\u8f74\u5fc3\u7f16\u7801\uff1a{row['related_axial_code_ids']}",
                f"- \u76f8\u5173\u8f74\u5fc3\u6807\u7b7e\uff1a{row.get('related_axial_labels', '')}",
                f"- \u652f\u6491\u5f00\u653e\u7f16\u7801ID\uff1a{row.get('supporting_open_code_ids', '')}",
                f"- \u652f\u6491\u5f00\u653e\u7f16\u7801\u6807\u7b7e\uff1a{row.get('supporting_open_code_labels', '')}",
                f"- \u4e3b\u7ebf\u6458\u8981\uff1a{row['storyline_summary']}",
                f"- \u8fc7\u7a0b\u8bf4\u660e\uff1a{row['process_model_notes']}",
                f"- \u6574\u5408\u7406\u7531\uff1a{row.get('integration_rationale', '')}",
                f"- \u8fb9\u754c/\u5f20\u529b\uff1a{row['boundary_or_tension_notes']}",
                "",
            ]
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def build_selective_review_notes(
    round_id: str,
    source_axial_round_id: str,
    source_axial_human_path: str,
    source_open_human_paths: list[str],
    rows: list[dict[str, Any]],
) -> str:
    lines = [
        f"# Selective Review Packet: {round_id}",
        "",
        "## Review Purpose",
        "",
        "This packet is for human review of the current selective coding candidate.",
        "Do not treat the auto selective output as trusted until a reviewed human version and selective diff both exist.",
        "",
        "## Trusted Upstream Snapshot",
        "",
        f"- Source axial round: `{source_axial_round_id or 'unknown'}`",
        f"- Source axial human path: `{source_axial_human_path or 'missing'}`",
        f"- Source open human count: `{len(source_open_human_paths)}`",
    ]
    for path in source_open_human_paths:
        lines.append(f"- Source open human path: `{path}`")

    lines.extend(
        [
            "",
            "## Human Review Checklist",
            "",
            "- Check that each storyline is a main-line candidate rather than a summary or slogan.",
            "- Check that process_model_notes keep event entry, risk judgment, branching, and feedback visible.",
            "- Check that boundary_or_tension_notes retain unresolved tension, counterexamples, and limits.",
            "- Check that platform, anonymity, middle-school context, and event evolution are still present.",
            "- Edit the copied human template `.xlsx` rather than the auto file.",
            "",
            "## Current Auto Storylines",
            "",
        ]
    )

    for row in rows:
        lines.extend(
            [
                f"### {row.get('selective_code_id', '')}: {row.get('storyline_label', '')}",
                "",
                f"- Core category: {row.get('core_category', '')}",
                f"- Related axial ids: {row.get('related_axial_code_ids', '')}",
                f"- Related axial labels: {row.get('related_axial_labels', '')}",
                f"- Supporting open ids: {row.get('supporting_open_code_ids', '')}",
                f"- Supporting open labels: {row.get('supporting_open_code_labels', '')}",
                f"- Storyline summary: {row.get('storyline_summary', '')}",
                f"- Process notes: {row.get('process_model_notes', '')}",
                f"- Integration rationale: {row.get('integration_rationale', '')}",
                f"- Boundary or tension notes: {row.get('boundary_or_tension_notes', '')}",
                "",
            ]
        )

    return "\n".join(lines)


def build_open_review_notes(
    interview_id: str,
    transcript_human_path: str,
    rows: list[dict[str, Any]],
) -> str:
    lines = [
        f"# Open Coding Review Packet: {interview_id}",
        "",
        "## Review Purpose",
        "",
        "This packet is for human review of the current open coding draft.",
        "Do not treat the auto open coding output as trusted until a reviewed human version and open diff both exist.",
        "",
        "## Trusted Upstream Snapshot",
        "",
        f"- Source transcript human path: `{transcript_human_path or 'missing'}`",
        f"- Open coding row count: `{len(rows)}`",
        "",
        "## Human Review Checklist",
        "",
        "- Check that labels stay close to the sentence rather than turning into topic buckets.",
        "- Check that action, judgment, hesitation, risk, and branching remain visible.",
        "- Check that platform, anonymity, relationship, and event-stage context are kept when needed.",
        "- Split one sentence into multiple open codes if it clearly contains multiple meaning units.",
        "- Edit the copied human template `.xlsx` rather than the auto file.",
        "",
        "## Current Auto Open Codes",
        "",
    ]

    for row in rows:
        lines.extend(
            [
                f"### {row.get('segment_id', '')}",
                "",
                f"- Raw text: {row.get('raw_text', '')}",
                f"- Auto label: {row.get('open_code_label', '')}",
                f"- Notes: {row.get('open_code_notes', '')}",
                f"- Evidence span: {row.get('evidence_span', '')}",
                "",
            ]
        )

    return "\n".join(lines)

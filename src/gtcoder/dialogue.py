from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .outline import match_outline_question


INTERVIEWER = "\u8bbf\u8c08\u8005"
RESPONDENT = "\u88ab\u8bbf\u8c08\u8005"
ROLE_SEPARATOR = "\uff1a"

_INTERVIEWER_NAMES = (
    INTERVIEWER,
    "\u91c7\u8bbf\u8005",
    "\u7814\u7a76\u8005",
    "\u63d0\u95ee\u8005",
    "Interviewer",
    "Question",
    "Q",
    "\u95ee",
)

_RESPONDENT_NAMES = (
    RESPONDENT,
    "\u53d7\u8bbf\u8005",
    "\u56de\u7b54\u8005",
    "\u5b66\u751f",
    "Respondent",
    "Answer",
    "A",
    "R",
    "\u7b54",
)

INTERVIEWER_SPLIT = re.compile(
    rf"^\s*(?:{'|'.join(re.escape(name) for name in _INTERVIEWER_NAMES)})\s*[:\uff1a]\s*(.*)$",
    re.IGNORECASE,
)
RESPONDENT_SPLIT = re.compile(
    rf"^\s*(?:{'|'.join(re.escape(name) for name in _RESPONDENT_NAMES)})\s*[:\uff1a]\s*(.*)$",
    re.IGNORECASE,
)


def read_text_input(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def read_text_with_fallback(path: Path) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="replace")


QUESTION_HINTS = (
    "你",
    "您",
    "请问",
    "如果",
    "那你",
    "当时",
    "为什么",
    "怎么",
    "怎样",
    "会不会",
    "有没有",
    "是否",
    "能不能",
)
ANSWER_HINTS = (
    "我",
    "我们",
    "当时",
    "后来",
    "因为",
    "其实",
    "可能",
    "一般",
    "先",
    "然后",
    "如果是我",
)


def infer_dialogue_segments(raw_text: str, outline_payload: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    lines = [line.strip() for line in raw_text.replace("\r\n", "\n").split("\n")]
    segments: list[dict[str, Any]] = []
    pending_role = ""

    for line in lines:
        if not line:
            continue

        interviewer = INTERVIEWER_SPLIT.match(line)
        respondent = RESPONDENT_SPLIT.match(line)

        if interviewer:
            segments.append(
                {
                    "speaker_role": INTERVIEWER,
                    "raw_text": interviewer.group(1).strip(),
                    "role_confidence": 0.99,
                    "role_reason": "explicit_interviewer_prefix",
                    "matched_outline_topic": "",
                }
            )
            pending_role = INTERVIEWER
            continue
        if respondent:
            segments.append(
                {
                    "speaker_role": RESPONDENT,
                    "raw_text": respondent.group(1).strip(),
                    "role_confidence": 0.99,
                    "role_reason": "explicit_respondent_prefix",
                    "matched_outline_topic": "",
                }
            )
            pending_role = RESPONDENT
            continue

        if line.startswith((f"{INTERVIEWER}{ROLE_SEPARATOR}", f"{RESPONDENT}{ROLE_SEPARATOR}")):
            role, text = line.split(ROLE_SEPARATOR, 1)
            segments.append(
                {
                    "speaker_role": role,
                    "raw_text": text.strip(),
                    "role_confidence": 0.99,
                    "role_reason": "explicit_existing_role",
                    "matched_outline_topic": "",
                }
            )
            pending_role = role
            continue

        if line.endswith(ROLE_SEPARATOR) and line[:-1] in {INTERVIEWER, RESPONDENT}:
            pending_role = line[:-1]
            continue

        inferred = _infer_role(line, pending_role, outline_payload)
        pending_role = inferred["speaker_role"]
        segments.append(inferred)

    return segments


def normalize_dialogue(
    raw_text: str,
    outline_payload: dict[str, Any] | None = None,
    return_metadata: bool = False,
) -> str | tuple[str, list[dict[str, Any]]]:
    """
    Convert raw text into a two-speaker transcript without summarizing content.
    Plain lines default to respondent content to preserve material rather than infer.
    """
    segments = infer_dialogue_segments(raw_text, outline_payload=outline_payload)
    cleaned = [f"{segment['speaker_role']}{ROLE_SEPARATOR}{segment['raw_text']}" for segment in segments]
    dialogue_text = "\n".join(cleaned).strip() + "\n"
    if return_metadata:
        return dialogue_text, segments
    return dialogue_text


def extract_confirmed_segments(dialogue_text: str) -> list[dict[str, str]]:
    segments: list[dict[str, str]] = []
    for raw_line in dialogue_text.splitlines():
        line = raw_line.strip()
        if not line or ROLE_SEPARATOR not in line:
            continue
        role, text = line.split(ROLE_SEPARATOR, 1)
        role = role.strip()
        text = text.strip()
        if not text:
            continue
        segments.append({"speaker_role": role, "raw_text": text})
    return segments


def build_transcript_review_packet(interview_id: str, segments: list[dict[str, Any]]) -> str:
    low_confidence = [segment for segment in segments if float(segment.get("role_confidence", 1.0) or 0.0) < 0.7]
    outline_matches = [segment for segment in segments if str(segment.get("matched_outline_topic", "")).strip()]
    long_same_role_runs = _long_same_role_runs(segments)

    lines = [
        f"# Transcript Review Packet: {interview_id}",
        "",
        "## Review Purpose",
        "",
        "- Use this packet to focus human transcript confirmation.",
        "- The interview outline is a soft prior only; outline_topic_score is not role truth.",
        "- Keep ASR wording conservative and preserve uncertainty for human review.",
        "",
        "## Low Confidence Role Checks",
        "",
    ]
    if not low_confidence:
        lines.append("- No low-confidence role segments found.")
    else:
        for index, segment in enumerate(low_confidence, start=1):
            lines.extend(_format_segment_check(index, segment))

    lines.extend(["", "## Outline-Matched Checks", ""])
    if not outline_matches:
        lines.append("- No outline-matched segments found.")
    else:
        for index, segment in enumerate(outline_matches[:20], start=1):
            lines.extend(_format_segment_check(index, segment))

    lines.extend(["", "## Long Same-Role Runs", ""])
    if not long_same_role_runs:
        lines.append("- No long same-role runs found.")
    else:
        for role, start, end in long_same_role_runs:
            lines.append(f"- {role}: segment {start} to {end}; check whether speaker turns were missed.")

    return "\n".join(lines) + "\n"


def _format_segment_check(index: int, segment: dict[str, Any]) -> list[str]:
    return [
        f"### {index}. {segment.get('speaker_role', '')}",
        "",
        f"- Text: {segment.get('raw_text', '')}",
        f"- Confidence: {segment.get('role_confidence', '')}",
        f"- Reason: {segment.get('role_reason', '')}",
        f"- Matched outline topic: {segment.get('matched_outline_topic', '')}",
        f"- Scores: question_form={segment.get('question_form_score', '')}; answer_form={segment.get('answer_form_score', '')}; outline_topic={segment.get('outline_topic_score', '')}; speaker_turn={segment.get('speaker_turn_score', '')}",
        "",
    ]


def _long_same_role_runs(segments: list[dict[str, Any]], min_run_length: int = 6) -> list[tuple[str, int, int]]:
    runs: list[tuple[str, int, int]] = []
    current_role = ""
    start = 0
    for index, segment in enumerate(segments, start=1):
        role = str(segment.get("speaker_role", ""))
        if role != current_role:
            if current_role and index - start >= min_run_length:
                runs.append((current_role, start, index - 1))
            current_role = role
            start = index
    if current_role and len(segments) + 1 - start >= min_run_length:
        runs.append((current_role, start, len(segments)))
    return runs


def _infer_role(line: str, pending_role: str, outline_payload: dict[str, Any] | None) -> dict[str, Any]:
    outline_match = match_outline_question(line, outline_payload)
    question_score = 0.0
    answer_score = 0.0
    question_form_score = 0.0
    answer_form_score = 0.0
    outline_topic_score = 0.0
    speaker_turn_score = 0.0
    reasons: list[str] = []

    if line.endswith(("？", "?")):
        question_score += 2.0
        question_form_score += 2.0
        reasons.append("question_punctuation")
    if line.startswith(QUESTION_HINTS):
        question_score += 1.5
        question_form_score += 1.5
        reasons.append("question_prefix")
    if outline_match["score"] > 0:
        question_score += outline_match["score"]
        outline_topic_score += float(outline_match["score"])
        reasons.append("outline_question_match")
    if len(line) <= 30:
        question_score += 0.25

    if line.startswith(ANSWER_HINTS):
        answer_score += 1.5
        answer_form_score += 1.5
        reasons.append("answer_prefix")
    if any(token in line for token in ("觉得", "因为", "后来", "当时", "一般", "可能", "然后")):
        answer_score += 1.0
        answer_form_score += 1.0
        reasons.append("answer_explanation")
    if pending_role == INTERVIEWER:
        answer_score += 0.75
        speaker_turn_score += 0.75
        reasons.append("turn_taking_after_question")
    if len(line) > 18:
        answer_score += 0.25

    if question_score <= 0 and answer_score <= 0:
        role = pending_role or RESPONDENT
        return {
            "speaker_role": role,
            "raw_text": line,
            "role_confidence": 0.55 if pending_role else 0.45,
            "role_reason": "fallback_to_previous_role" if pending_role else "fallback_default_respondent",
            "matched_outline_topic": "",
            "question_form_score": 0.0,
            "answer_form_score": 0.0,
            "outline_topic_score": 0.0,
            "speaker_turn_score": 0.0,
        }

    if question_score >= answer_score:
        role = INTERVIEWER
        confidence = min(0.95, 0.55 + (question_score - answer_score) * 0.1 + 0.15)
    else:
        role = RESPONDENT
        confidence = min(0.95, 0.55 + (answer_score - question_score) * 0.1 + 0.15)

    return {
        "speaker_role": role,
        "raw_text": line,
        "role_confidence": round(confidence, 2),
        "role_reason": ",".join(reasons) if reasons else "heuristic_role_inference",
        "matched_outline_topic": outline_match["question_id"] if role == INTERVIEWER else outline_match["question_id"],
        "question_form_score": round(question_form_score, 2),
        "answer_form_score": round(answer_form_score, 2),
        "outline_topic_score": round(outline_topic_score, 2),
        "speaker_turn_score": round(speaker_turn_score, 2),
    }

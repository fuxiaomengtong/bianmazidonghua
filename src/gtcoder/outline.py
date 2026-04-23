from __future__ import annotations

import re
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree


QUESTION_PREFIX = re.compile(r"^\s*(?:[0-9]+|[一二三四五六七八九十]+)[\.\、\)]\s*")
QUESTION_HINTS = (
    "你",
    "您",
    "请问",
    "如果",
    "当时",
    "为什么",
    "怎么",
    "怎样",
    "会不会",
    "有没有",
    "是否",
    "能不能",
)
KEYWORD_STOPWORDS = {
    "请问",
    "你们",
    "你会",
    "你在",
    "一个",
    "什么",
    "怎么",
    "怎样",
    "为什么",
    "如果",
    "时候",
    "自己",
    "觉得",
    "一般",
    "主要",
    "同学",
}


def read_outline_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".docx":
        return _read_docx_text(path)
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="replace")


def _read_docx_text(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        xml_bytes = archive.read("word/document.xml")
    root = ElementTree.fromstring(xml_bytes)
    texts = [node.text for node in root.iter() if node.text]
    return "\n".join(chunk.strip() for chunk in texts if chunk.strip())


def parse_outline_text(raw_text: str) -> dict[str, Any]:
    lines = [line.strip() for line in raw_text.replace("\r\n", "\n").split("\n") if line.strip()]
    questions: list[dict[str, Any]] = []
    keyword_lexicon: list[str] = []

    for line in lines:
        question_text = _normalize_outline_line(line)
        if not _looks_like_question(question_text):
            continue
        keywords = _extract_keywords(question_text)
        for keyword in keywords:
            if keyword not in keyword_lexicon:
                keyword_lexicon.append(keyword)
        question_id = f"Q{len(questions) + 1:03d}"
        questions.append(
            {
                "question_id": question_id,
                "question_text": question_text,
                "keywords": keywords,
                "expected_answer_focus": f"围绕“{question_text.rstrip('？?')}”的经历、判断、做法与顾虑",
            }
        )

    return {
        "question_count": len(questions),
        "questions": questions,
        "keyword_lexicon": keyword_lexicon,
    }


def load_outline_payload(path: Path | str) -> dict[str, Any]:
    outline_path = Path(path)
    text = read_outline_text(outline_path)
    payload = parse_outline_text(text)
    payload["source_path"] = str(outline_path)
    return payload


def match_outline_question(text: str, outline_payload: dict[str, Any] | None) -> dict[str, Any]:
    if not outline_payload:
        return {"question_id": "", "score": 0.0, "question_text": ""}

    best = {"question_id": "", "score": 0.0, "question_text": ""}
    normalized_text = text.strip()
    for question in outline_payload.get("questions", []):
        score = 0.0
        question_text = str(question.get("question_text", ""))
        if question_text and question_text.rstrip("？?") in normalized_text:
            score += 3.0
        for keyword in question.get("keywords", []):
            if keyword and keyword in normalized_text:
                score += 1.0
        if question_text and any(fragment and fragment in question_text for fragment in _extract_keywords(normalized_text)):
            score += 0.5
        if score > best["score"]:
            best = {
                "question_id": str(question.get("question_id", "")),
                "score": score,
                "question_text": question_text,
            }
    return best


def _normalize_outline_line(line: str) -> str:
    stripped = QUESTION_PREFIX.sub("", line).strip(" -\t")
    return stripped


def _looks_like_question(line: str) -> bool:
    if not line or len(line) < 4:
        return False
    if line.endswith(("？", "?")):
        return True
    return line.startswith(QUESTION_HINTS)


def _extract_keywords(text: str) -> list[str]:
    candidates = re.findall(r"[\u4e00-\u9fff]{2,8}", text)
    keywords: list[str] = []
    for token in candidates:
        if token in KEYWORD_STOPWORDS:
            continue
        if token not in keywords:
            keywords.append(token)
        if len(keywords) >= 5:
            break
    return keywords

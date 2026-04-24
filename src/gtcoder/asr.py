from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


LEGACY_LOCAL_FASTER_WHISPER_REPO = Path(r"D:\faster-whisper-master\faster-whisper-master")

CONSERVATIVE_ASR_PROMPT = (
    "这是中文半结构式访谈。请尽量保持原话，不要补全、改写或规范化说话内容。"
    "仅在音频证据支持时识别提示术语。"
)
WEAK_TOPIC_WORDS = {
    "影响",
    "看法",
    "经历",
    "参与",
    "态度",
    "感受",
    "关系",
    "问题",
    "时候",
    "自己",
    "觉得",
    "一般",
    "主要",
}


@dataclass(frozen=True)
class AsrConfig:
    model_size: str = "small"
    device: str = "cpu"
    compute_type: str = "int8"
    language: str | None = "zh"
    beam_size: int = 5
    vad_filter: bool = True
    initial_prompt: str | None = None
    hotwords: str | None = None


def _resolve_local_faster_whisper_repo() -> Path | None:
    env_value = os.getenv("GTCODER_FASTER_WHISPER_REPO", "").strip()
    candidate_paths: list[Path] = []
    if env_value:
        candidate_paths.append(Path(env_value).expanduser())
    candidate_paths.append(LEGACY_LOCAL_FASTER_WHISPER_REPO)

    for candidate in candidate_paths:
        if candidate.exists() and candidate.is_dir():
            return candidate
    return None


def ensure_local_faster_whisper_import() -> None:
    repo_path = _resolve_local_faster_whisper_repo()
    if repo_path and str(repo_path) not in sys.path:
        sys.path.insert(0, str(repo_path))


def transcribe_audio(
    audio_path: Path,
    transcript_path: Path,
    segments_path: Path,
    config: AsrConfig,
) -> dict[str, Any]:
    try:
        from faster_whisper import WhisperModel
    except ModuleNotFoundError as exc:
        ensure_local_faster_whisper_import()
        try:
            from faster_whisper import WhisperModel
        except ModuleNotFoundError:
            raise RuntimeError(
                "Could not import `faster_whisper`. Install the Python package or set "
                "`GTCODER_FASTER_WHISPER_REPO` to a local faster-whisper source checkout."
            ) from exc

    model = WhisperModel(config.model_size, device=config.device, compute_type=config.compute_type)
    segments_iter, info = model.transcribe(
        str(audio_path),
        beam_size=config.beam_size,
        language=config.language,
        vad_filter=config.vad_filter,
        initial_prompt=config.initial_prompt,
        hotwords=config.hotwords,
    )
    segment_rows: list[dict[str, Any]] = []
    transcript_lines: list[str] = []
    for index, segment in enumerate(list(segments_iter), start=1):
        text = segment.text.strip()
        if not text:
            continue
        transcript_lines.append(text)
        segment_rows.append(
            {
                "segment_index": index,
                "start": float(segment.start),
                "end": float(segment.end),
                "text": text,
            }
        )

    transcript_path.parent.mkdir(parents=True, exist_ok=True)
    transcript_path.write_text("\n".join(transcript_lines).strip() + "\n", encoding="utf-8")
    segments_path.write_text(json.dumps(segment_rows, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "language": getattr(info, "language", None),
        "language_probability": getattr(info, "language_probability", None),
        "duration": getattr(info, "duration", None),
        "segments_count": len(segment_rows),
        "transcript_path": str(transcript_path),
        "segments_path": str(segments_path),
        "initial_prompt": config.initial_prompt or "",
        "hotwords": config.hotwords or "",
    }


def build_asr_hints(outline_payload: dict[str, Any] | None, prior_strength: str = "weak") -> dict[str, str]:
    if prior_strength not in {"off", "weak", "medium"}:
        raise ValueError("outline prior strength must be one of: off, weak, medium")
    if not outline_payload or prior_strength == "off":
        return {"initial_prompt": "", "hotwords": ""}

    question_texts: list[str] = []
    hotwords: list[str] = []
    for question in outline_payload.get("questions", [])[:4]:
        question_text = str(question.get("question_text", "")).strip()
        if question_text:
            question_texts.append(question_text.rstrip("？?"))
        for keyword in question.get("keywords", []):
            keyword_text = str(keyword).strip()
            if keyword_text and keyword_text not in hotwords:
                hotwords.append(keyword_text)

    for keyword in outline_payload.get("keyword_lexicon", []):
        keyword_text = str(keyword).strip()
        if keyword_text and keyword_text not in hotwords:
            hotwords.append(keyword_text)
        if len(hotwords) >= 12:
            break

    if prior_strength != "medium":
        hotwords = [word for word in hotwords if _is_strong_glossary_term(word)]
        terms = "、".join(hotwords[:8])
        initial_prompt = CONSERVATIVE_ASR_PROMPT + (f" 可能出现的术语：{terms}。" if terms else "")
        return {
            "initial_prompt": initial_prompt[:200],
            "hotwords": " ".join(hotwords[:12]),
        }

    initial_prompt = ""
    if question_texts:
        initial_prompt = "访谈围绕这些问题展开：" + "；".join(question_texts)

    return {
        "initial_prompt": initial_prompt[:200],
        "hotwords": " ".join(hotwords[:12]),
    }


def _is_strong_glossary_term(term: str) -> bool:
    stripped = term.strip()
    if not stripped or stripped in WEAK_TOPIC_WORDS:
        return False
    if any(char.isascii() and char.isalnum() for char in stripped):
        return True
    if stripped in {"网暴", "网络暴力", "旁观者", "匿名", "校园墙", "人肉搜索", "开盒", "小红书", "抖音", "群聊"}:
        return True
    return len(stripped) <= 4

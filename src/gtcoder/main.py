from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from .asr import AsrConfig, build_asr_hints, transcribe_audio
from .audit import (
    build_knowledge_change_preview,
    build_knowledge_influence_report,
    build_knowledge_influence_report_markdown,
    build_learning_review_packet,
)
from .coding import (
    build_open_review_notes,
    build_selective_review_notes,
    generate_axial_diff_rows,
    generate_axial_learning_review_rows,
    generate_axial_rows,
    generate_open_diff_rows,
    generate_open_learning_review_rows,
    generate_open_rows,
    generate_selective_diff_rows,
    generate_selective_learning_review_rows,
    generate_selective_rows,
    load_seed_rows,
    read_axial_learning_review_xlsx,
    read_axial_xlsx,
    read_open_learning_review_xlsx,
    read_open_xlsx,
    read_selective_learning_review_xlsx,
    read_selective_xlsx,
    write_axial_diff_xlsx,
    write_axial_learning_review_xlsx,
    write_axial_xlsx,
    write_open_diff_xlsx,
    write_open_learning_review_xlsx,
    write_open_xlsx,
    write_selective_diff_xlsx,
    write_selective_learning_review_xlsx,
    write_selective_storyline_md,
    write_selective_xlsx,
)
from .doctor import run_project_doctor
from .dialogue import (
    build_dialogue_auto_full_markdown,
    build_transcript_organizer_payload,
    build_transcript_review_packet,
    extract_confirmed_segments,
    infer_dialogue_segments,
    normalize_dialogue,
    read_text_with_fallback,
)
from .outline import load_outline_payload, read_outline_text
from .paths import AppPaths
from .state import refresh_state_files
from .reporting import write_project_status_report
from .style import build_stage_style_context
from .storage import IndexStore, copy_into_workspace, save_json
from .wiki import (
    append_case,
    append_log,
    initialize_wiki,
    refresh_all_wiki,
)
from .wiki_utils import lint_wiki, query_wiki


APP_ROOT = Path(__file__).resolve().parents[2]
SEED_DIR_CANDIDATES = tuple(
    candidate
    for candidate in (
        Path(os.getenv("GTCODER_SEED_DIR", "")).expanduser() if os.getenv("GTCODER_SEED_DIR", "").strip() else None,
        APP_ROOT / "resources" / "seeds",
        Path(r"D:\程序下载"),
    )
    if candidate is not None
)


def resolve_seed_path(filename: str) -> Path | None:
    for base in SEED_DIR_CANDIDATES:
        candidate = base / filename
        if candidate.exists():
            return candidate
    return None


DEFAULT_OPEN_SEED = resolve_seed_path("open_codes_original_v1.json")
DEFAULT_AXIAL_SEED = resolve_seed_path("axial_codes_original_v1.json")
DEFAULT_SELECTIVE_SEED = resolve_seed_path("selective_codes_original_v1.json")


def app_paths() -> AppPaths:
    paths = AppPaths.from_root(APP_ROOT)
    paths.ensure()
    return paths


def ensure_initialized(store: IndexStore) -> None:
    for index_path in (
        store.paths.transcript_index_path(),
        store.paths.open_index_path(),
        store.paths.axial_index_path(),
        store.paths.selective_index_path(),
        store.paths.missing_artifacts_index_path(),
    ):
        if not index_path.exists():
            raise SystemExit("Project not initialized. Run `python cli.py init` first.")


def write_influence_report(
    md_path: Path,
    stage: str,
    artifact_id: str,
    style_context: Any,
    rows: list[dict[str, Any]],
) -> tuple[Path, Path]:
    report = build_knowledge_influence_report(stage, artifact_id, style_context, rows)
    json_path = md_path.with_suffix(".json")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(build_knowledge_influence_report_markdown(report), encoding="utf-8")
    save_json(json_path, report)
    return md_path, json_path


def refresh_wiki_with_audit(paths: AppPaths, store: IndexStore) -> None:
    paths.knowledge_change_preview_path().write_text(
        build_knowledge_change_preview(paths, store),
        encoding="utf-8",
    )
    refresh_all_wiki(paths, store)


def find_required(rows: list[dict[str, Any]], key: str, value: str, label: str) -> dict[str, Any]:
    for row in rows:
        if row.get(key) == value:
            return row
    raise SystemExit(f"{label} not found for {value}.")


def cmd_init(_: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    store.init_indexes()
    initialize_wiki(paths)
    refresh_state_files(paths, store)
    print("Initialized indexes:")
    print(paths.transcript_index_path())
    print(paths.open_index_path())
    print(paths.axial_index_path())
    print(paths.selective_index_path())
    print(paths.missing_artifacts_index_path())
    print(paths.project_manifest_path())
    print(paths.run_state_path())
    print(paths.wiki_dir)


def _build_transcript_item(args: argparse.Namespace, raw_target: Path, dialogue_auto_path: Path) -> dict[str, Any]:
    return {
        "interview_id": args.interview_id,
        "raw_input_type": args.input_type,
        "raw_file_path": str(raw_target),
        "dialogue_auto_path": str(dialogue_auto_path),
        "dialogue_auto_full_path": "",
        "dialogue_auto_segments_path": "",
        "transcript_review_packet_path": "",
        "dialogue_human_path": "",
        "transcript_human_confirmed": False,
        "asr_transcript_path": "",
        "asr_segments_path": "",
        "asr_language": "",
        "outline_path": "",
        "outline_structured_path": "",
        "outline_attached": False,
        "outline_guided_asr_used": False,
        "outline_guided_dialogue_used": False,
        "role_inference_status": "",
        "outline_prior_strength": getattr(args, "outline_prior_strength", "weak"),
    }


def _find_existing_transcript(store: IndexStore, interview_id: str) -> dict[str, Any]:
    for row in store.transcripts():
        if row.get("interview_id") == interview_id:
            return row
    return {}


def _load_attached_outline_payload(transcript_row: dict[str, Any]) -> dict[str, Any] | None:
    outline_structured_path_str = str(transcript_row.get("outline_structured_path", "")).strip()
    if not outline_structured_path_str:
        return None
    outline_structured_path = Path(outline_structured_path_str)
    if outline_structured_path.exists() and outline_structured_path.is_file():
        return json.loads(outline_structured_path.read_text(encoding="utf-8-sig"))
    return None


def _preserve_existing_transcript_context(
    existing: dict[str, Any],
    transcript_item: dict[str, Any],
) -> dict[str, Any]:
    preserved = dict(transcript_item)
    for key in (
        "outline_path",
        "outline_structured_path",
        "outline_attached",
        "study_included",
        "study_exclusion_reason",
    ):
        existing_value = existing.get(key)
        new_value = preserved.get(key)
        if existing_value not in ("", None, False) and new_value in ("", None, False):
            preserved[key] = existing_value
    return preserved


def _write_transcript_review_packet(interview_id: str, interview_dir: Path, dialogue_segments: list[dict[str, Any]]) -> Path:
    review_packet_path = interview_dir / f"{interview_id}_transcript_review_packet.md"
    review_packet_path.write_text(build_transcript_review_packet(interview_id, dialogue_segments), encoding="utf-8")
    return review_packet_path


def _write_transcript_organizer_outputs(
    interview_id: str,
    interview_dir: Path,
    dialogue_segments: list[dict[str, Any]],
    outline_prior_strength: str,
) -> tuple[Path, Path, Path]:
    organizer_payload = build_transcript_organizer_payload(
        interview_id,
        dialogue_segments,
        outline_prior_strength=outline_prior_strength,
    )
    dialogue_auto_segments_path = interview_dir / f"{interview_id}_dialogue_auto_segments.json"
    dialogue_auto_full_path = interview_dir / f"{interview_id}_dialogue_auto_full.md"
    transcript_review_packet_path = interview_dir / f"{interview_id}_transcript_review_packet.md"
    save_json(dialogue_auto_segments_path, organizer_payload)
    dialogue_auto_full_path.write_text(build_dialogue_auto_full_markdown(organizer_payload), encoding="utf-8")
    transcript_review_packet_path.write_text(
        build_transcript_review_packet(interview_id, organizer_payload["segments"]),
        encoding="utf-8",
    )
    return dialogue_auto_segments_path, dialogue_auto_full_path, transcript_review_packet_path


def backfill_transcript_guidance(paths: AppPaths, store: IndexStore, interview_id: str | None = None) -> int:
    updated = 0
    transcript_rows = store.transcripts()
    result_rows: list[dict[str, Any]] = []
    for row in transcript_rows:
        current_interview_id = str(row.get("interview_id", ""))
        if interview_id and current_interview_id != interview_id:
            result_rows.append(row)
            continue

        dialogue_auto_path = Path(str(row.get("dialogue_auto_path", "")).strip())
        if not dialogue_auto_path.exists():
            result_rows.append(row)
            continue

        outline_payload = _load_attached_outline_payload(row)
        dialogue_text = read_text_with_fallback(dialogue_auto_path)
        segments = infer_dialogue_segments(dialogue_text, outline_payload=outline_payload)
        outline_prior_strength = str(row.get("outline_prior_strength") or "weak")
        segments_path, full_path, review_packet_path = _write_transcript_organizer_outputs(
            current_interview_id,
            dialogue_auto_path.parent,
            segments,
            outline_prior_strength,
        )

        updated_row = {
            **row,
            "dialogue_auto_segments_path": str(segments_path),
            "dialogue_auto_full_path": str(full_path),
            "transcript_review_packet_path": str(review_packet_path),
            "outline_guided_dialogue_used": bool(outline_payload),
            "role_inference_status": "outline_guided" if outline_payload else "heuristic_only",
        }
        result_rows.append(updated_row)
        updated += 1

    if updated:
        store.save_transcripts(result_rows)
    return updated


def cmd_ingest_outline(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    interview_dir = paths.interview_dir(args.interview_id)
    interview_dir.mkdir(parents=True, exist_ok=True)

    input_path = Path(args.input).resolve()
    outline_target = interview_dir / input_path.name
    copy_into_workspace(input_path, outline_target)

    outline_payload = load_outline_payload(outline_target)
    outline_structured_path = interview_dir / f"{args.interview_id}_outline_structured.json"
    save_json(outline_structured_path, outline_payload)

    existing = _find_existing_transcript(store, args.interview_id)
    transcript_item = {
        **existing,
        "interview_id": args.interview_id,
        "outline_path": str(outline_target),
        "outline_structured_path": str(outline_structured_path),
        "outline_attached": True,
    }
    transcript_rows = store.upsert_by_key(store.transcripts(), transcript_item, "interview_id")
    store.save_transcripts(transcript_rows)
    refresh_state_files(paths, store)
    append_log(paths, f"attached outline for `{args.interview_id}`")
    print(outline_target)
    print(outline_structured_path)


def cmd_ingest_transcript(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    interview_dir = paths.interview_dir(args.interview_id)
    interview_dir.mkdir(parents=True, exist_ok=True)

    input_path = Path(args.input).resolve()
    raw_target = interview_dir / input_path.name
    copy_into_workspace(input_path, raw_target)

    existing = _find_existing_transcript(store, args.interview_id)
    outline_payload = _load_attached_outline_payload(existing)
    transcript_item: dict[str, Any]
    if args.input_type == "audio":
        asr_transcript_path = interview_dir / f"{args.interview_id}_asr_raw.txt"
        asr_segments_path = interview_dir / f"{args.interview_id}_asr_segments.json"
        asr_hints = build_asr_hints(outline_payload, prior_strength=args.outline_prior_strength)
        asr_info = transcribe_audio(
            audio_path=raw_target,
            transcript_path=asr_transcript_path,
            segments_path=asr_segments_path,
            config=AsrConfig(
                model_size=args.asr_model_size,
                device=args.asr_device,
                compute_type=args.asr_compute_type,
                language=args.asr_language,
                beam_size=args.asr_beam_size,
                vad_filter=not args.no_vad_filter,
                initial_prompt=asr_hints["initial_prompt"] or None,
                hotwords=asr_hints["hotwords"] or None,
            ),
        )
        raw_text = read_text_with_fallback(asr_transcript_path)
        dialogue_text, dialogue_segments = normalize_dialogue(raw_text, outline_payload=outline_payload, return_metadata=True)
        dialogue_auto_path = interview_dir / f"{args.interview_id}_dialogue_auto.txt"
        dialogue_auto_path.write_text(dialogue_text, encoding="utf-8")
        dialogue_auto_segments_path, dialogue_auto_full_path, transcript_review_packet_path = _write_transcript_organizer_outputs(
            args.interview_id,
            interview_dir,
            dialogue_segments,
            args.outline_prior_strength,
        )

        transcript_item = _preserve_existing_transcript_context(
            existing,
            {**existing, **_build_transcript_item(args, raw_target, dialogue_auto_path)},
        )
        transcript_item["dialogue_auto_segments_path"] = str(dialogue_auto_segments_path)
        transcript_item["dialogue_auto_full_path"] = str(dialogue_auto_full_path)
        transcript_item["transcript_review_packet_path"] = str(transcript_review_packet_path)
        transcript_item["asr_transcript_path"] = str(asr_transcript_path)
        transcript_item["asr_segments_path"] = str(asr_segments_path)
        transcript_item["asr_language"] = str(asr_info.get("language") or "")
        transcript_item["outline_guided_asr_used"] = bool(asr_hints["initial_prompt"] or asr_hints["hotwords"])
        transcript_item["outline_guided_dialogue_used"] = bool(outline_payload)
        transcript_item["role_inference_status"] = "outline_guided" if outline_payload else "heuristic_only"
        transcript_item["outline_prior_strength"] = args.outline_prior_strength
        transcript_item["asr_initial_prompt"] = str(asr_info.get("initial_prompt") or "")
        transcript_item["asr_hotwords"] = str(asr_info.get("hotwords") or "")
    else:
        raw_text = read_text_with_fallback(input_path)
        dialogue_text, dialogue_segments = normalize_dialogue(raw_text, outline_payload=outline_payload, return_metadata=True)
        dialogue_auto_path = interview_dir / f"{args.interview_id}_dialogue_auto.txt"
        dialogue_auto_path.write_text(dialogue_text, encoding="utf-8")
        dialogue_auto_segments_path, dialogue_auto_full_path, transcript_review_packet_path = _write_transcript_organizer_outputs(
            args.interview_id,
            interview_dir,
            dialogue_segments,
            args.outline_prior_strength,
        )
        transcript_item = _preserve_existing_transcript_context(
            existing,
            {**existing, **_build_transcript_item(args, raw_target, dialogue_auto_path)},
        )
        transcript_item["dialogue_auto_segments_path"] = str(dialogue_auto_segments_path)
        transcript_item["dialogue_auto_full_path"] = str(dialogue_auto_full_path)
        transcript_item["transcript_review_packet_path"] = str(transcript_review_packet_path)
        transcript_item["outline_guided_asr_used"] = False
        transcript_item["outline_guided_dialogue_used"] = bool(outline_payload)
        transcript_item["role_inference_status"] = "outline_guided" if outline_payload else "heuristic_only"
        transcript_item["outline_prior_strength"] = args.outline_prior_strength

    transcript_rows = store.upsert_by_key(store.transcripts(), transcript_item, "interview_id")
    store.save_transcripts(transcript_rows)
    refresh_state_files(paths, store)
    append_log(paths, f"ingested transcript source for `{args.interview_id}` ({args.input_type})")
    print(dialogue_auto_path)


def cmd_backfill_transcript_guidance(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    updated = backfill_transcript_guidance(paths, store, interview_id=getattr(args, "interview_id", None))
    refresh_state_files(paths, store)
    append_log(paths, "backfilled transcript role guidance metadata")
    print(json.dumps({"updated_transcripts": updated}, ensure_ascii=False, indent=2))


def cmd_confirm_transcript(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    transcript = find_required(store.transcripts(), "interview_id", args.interview_id, "Transcript")
    interview_dir = paths.interview_dir(args.interview_id)
    human_src = Path(args.human_file).resolve()
    human_dest = interview_dir / f"{args.interview_id}_dialogue_human.txt"
    copy_into_workspace(human_src, human_dest)

    transcript["dialogue_human_path"] = str(human_dest)
    transcript["transcript_human_confirmed"] = True
    store.save_transcripts(store.upsert_by_key(store.transcripts(), transcript, "interview_id"))
    refresh_state_files(paths, store)
    append_log(paths, f"confirmed transcript for `{args.interview_id}`")
    refresh_wiki_with_audit(paths, store)
    print(human_dest)


def cmd_generate_open(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    transcript = find_required(store.transcripts(), "interview_id", args.interview_id, "Transcript")
    if not transcript.get("transcript_human_confirmed"):
        raise SystemExit("Cannot generate open codes before transcript human confirmation.")

    human_dialogue_path = Path(str(transcript["dialogue_human_path"]))
    dialogue_text = read_text_with_fallback(human_dialogue_path)
    segments = extract_confirmed_segments(dialogue_text)
    seed_path = Path(args.seed_open) if args.seed_open else DEFAULT_OPEN_SEED
    style_context = build_stage_style_context("open", paths, store)
    open_rows = generate_open_rows(args.interview_id, segments, load_seed_rows(seed_path), style_context=style_context)

    interview_dir = paths.interview_dir(args.interview_id)
    open_auto_path = interview_dir / f"{args.interview_id}_open_auto.xlsx"
    open_auto_json_path = interview_dir / f"{args.interview_id}_open_auto.json"
    write_open_xlsx(open_auto_path, open_rows)
    save_json(open_auto_json_path, open_rows)
    influence_path, influence_json_path = write_influence_report(
        paths.open_knowledge_influence_report_path(args.interview_id),
        "open",
        args.interview_id,
        style_context,
        open_rows,
    )

    open_item = {
        "interview_id": args.interview_id,
        "open_auto_path": str(open_auto_path),
        "open_knowledge_influence_report_path": str(influence_path),
        "open_knowledge_influence_report_json_path": str(influence_json_path),
        "open_human_path": "",
        "open_diff_path": "",
        "open_codes_human_confirmed": False,
        "open_review_template_path": "",
        "open_review_notes_path": "",
    }
    store.save_open_codes(store.upsert_by_key(store.open_codes(), open_item, "interview_id"))
    refresh_state_files(paths, store)
    append_log(paths, f"generated open coding for `{args.interview_id}`")
    print(open_auto_path)


def cmd_prepare_open_review(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    transcript = find_required(store.transcripts(), "interview_id", args.interview_id, "Transcript")
    open_item = find_required(store.open_codes(), "interview_id", args.interview_id, "Open coding")
    auto_path = Path(str(open_item.get("open_auto_path", "")))
    if not auto_path.exists():
        raise SystemExit("Cannot prepare open review before open auto output exists.")

    interview_dir = paths.interview_dir(args.interview_id)
    review_template_path = interview_dir / f"{args.interview_id}_open_human_template.xlsx"
    review_notes_path = interview_dir / f"{args.interview_id}_open_review_packet.md"

    open_rows = read_open_xlsx(auto_path)
    write_open_xlsx(review_template_path, open_rows)
    review_notes = build_open_review_notes(
        interview_id=args.interview_id,
        transcript_human_path=str(transcript.get("dialogue_human_path", "")),
        rows=open_rows,
    )
    review_notes_path.write_text(review_notes, encoding="utf-8")

    open_item["open_review_template_path"] = str(review_template_path)
    open_item["open_review_notes_path"] = str(review_notes_path)
    store.save_open_codes(store.upsert_by_key(store.open_codes(), open_item, "interview_id"))
    refresh_state_files(paths, store)
    append_log(paths, f"prepared open review packet for `{args.interview_id}`")
    print(review_template_path)
    print(review_notes_path)


def cmd_confirm_open(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    open_item = find_required(store.open_codes(), "interview_id", args.interview_id, "Open coding")
    interview_dir = paths.interview_dir(args.interview_id)
    human_src = Path(args.human_file).resolve()
    human_dest = interview_dir / f"{args.interview_id}_open_human.xlsx"
    copy_into_workspace(human_src, human_dest)

    open_item["open_human_path"] = str(human_dest)
    open_item["open_codes_human_confirmed"] = True
    store.save_open_codes(store.upsert_by_key(store.open_codes(), open_item, "interview_id"))
    refresh_state_files(paths, store)
    append_log(paths, f"confirmed open coding for `{args.interview_id}`")
    refresh_wiki_with_audit(paths, store)
    print(human_dest)


def cmd_diff_open(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    open_item = find_required(store.open_codes(), "interview_id", args.interview_id, "Open coding")
    if not open_item.get("open_codes_human_confirmed"):
        raise SystemExit("Cannot diff open codes before human-confirmed open coding exists.")

    auto_rows = read_open_xlsx(Path(str(open_item["open_auto_path"])))
    human_rows = read_open_xlsx(Path(str(open_item["open_human_path"])))
    diff_rows = generate_open_diff_rows(auto_rows, human_rows)

    interview_dir = paths.interview_dir(args.interview_id)
    diff_path = interview_dir / f"open_diff_{args.interview_id}.xlsx"
    diff_json_path = interview_dir / f"open_diff_{args.interview_id}.json"
    learning_review_path = interview_dir / f"open_learning_review_{args.interview_id}.xlsx"
    learning_review_json_path = interview_dir / f"open_learning_review_{args.interview_id}.json"
    learning_review_packet_path = paths.open_learning_review_packet_path(args.interview_id)
    write_open_diff_xlsx(diff_path, diff_rows)
    save_json(diff_json_path, diff_rows)
    learning_review_rows = generate_open_learning_review_rows(diff_rows)
    write_open_learning_review_xlsx(learning_review_path, learning_review_rows)
    save_json(learning_review_json_path, learning_review_rows)
    learning_review_packet_path.write_text(
        build_learning_review_packet("open", args.interview_id, learning_review_rows),
        encoding="utf-8",
    )

    open_item["open_diff_path"] = str(diff_path)
    open_item["open_learning_review_path"] = str(learning_review_path)
    open_item["open_learning_review_json_path"] = str(learning_review_json_path)
    open_item["open_learning_review_packet_path"] = str(learning_review_packet_path)
    store.save_open_codes(store.upsert_by_key(store.open_codes(), open_item, "interview_id"))
    refresh_state_files(paths, store)
    append_log(paths, f"saved open coding diff and learning review draft for `{args.interview_id}`")
    refresh_wiki_with_audit(paths, store)
    print(diff_path)
    print(learning_review_path)


def _all_open_human_rows(store: IndexStore) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in store.open_codes():
        if not item.get("open_codes_human_confirmed"):
            raise SystemExit("All open codes must be human-confirmed before axial coding.")
        rows.extend(read_open_xlsx(Path(str(item["open_human_path"]))))
    return rows


def cmd_generate_axial(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    transcript_rows = store.transcripts()
    if not transcript_rows or any(not row.get("transcript_human_confirmed") for row in transcript_rows):
        raise SystemExit("All transcripts must be human-confirmed before axial coding.")

    open_rows = _all_open_human_rows(store)
    seed_path = Path(args.seed_axial) if args.seed_axial else DEFAULT_AXIAL_SEED
    style_context = build_stage_style_context("axial", paths, store)
    axial_rows = generate_axial_rows(args.round_id, open_rows, load_seed_rows(seed_path), style_context=style_context)

    round_dir = paths.round_dir(args.round_id)
    round_dir.mkdir(parents=True, exist_ok=True)
    axial_auto_path = round_dir / f"axial_codes_auto_{args.round_id}.xlsx"
    axial_json_path = round_dir / f"axial_codes_auto_{args.round_id}.json"
    write_axial_xlsx(axial_auto_path, axial_rows)
    save_json(axial_json_path, axial_rows)
    influence_path, influence_json_path = write_influence_report(
        paths.axial_knowledge_influence_report_path(args.round_id),
        "axial",
        args.round_id,
        style_context,
        axial_rows,
    )

    axial_item = {
        "round_id": args.round_id,
        "axial_auto_path": str(axial_auto_path),
        "axial_knowledge_influence_report_path": str(influence_path),
        "axial_knowledge_influence_report_json_path": str(influence_json_path),
        "axial_human_path": "",
        "axial_diff_path": "",
        "axial_codes_human_confirmed": False,
        "source_open_interview_ids": [str(item.get("interview_id", "")) for item in store.open_codes() if item.get("open_codes_human_confirmed")],
        "source_open_human_paths": [str(item.get("open_human_path", "")) for item in store.open_codes() if item.get("open_codes_human_confirmed")],
    }
    store.save_axial_codes(store.upsert_by_key(store.axial_codes(), axial_item, "round_id"))
    refresh_state_files(paths, store)
    append_log(paths, f"generated axial coding for `{args.round_id}`")
    print(axial_auto_path)


def cmd_confirm_axial(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    axial_item = find_required(store.axial_codes(), "round_id", args.round_id, "Axial coding round")
    round_dir = paths.round_dir(args.round_id)
    human_src = Path(args.human_file).resolve()
    human_dest = round_dir / f"axial_codes_human_{args.round_id}.xlsx"
    copy_into_workspace(human_src, human_dest)

    axial_item["axial_human_path"] = str(human_dest)
    axial_item["axial_codes_human_confirmed"] = True
    store.save_axial_codes(store.upsert_by_key(store.axial_codes(), axial_item, "round_id"))
    refresh_state_files(paths, store)
    append_log(paths, f"confirmed axial coding for `{args.round_id}`")
    refresh_wiki_with_audit(paths, store)
    print(human_dest)


def cmd_diff_axial(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    axial_item = find_required(store.axial_codes(), "round_id", args.round_id, "Axial coding round")
    if not axial_item.get("axial_codes_human_confirmed"):
        raise SystemExit("Cannot diff axial codes before human-confirmed axial coding exists.")

    auto_rows = read_axial_xlsx(Path(str(axial_item["axial_auto_path"])))
    human_rows = read_axial_xlsx(Path(str(axial_item["axial_human_path"])))
    diff_rows = generate_axial_diff_rows(auto_rows, human_rows)

    round_dir = paths.round_dir(args.round_id)
    diff_path = round_dir / f"axial_diff_{args.round_id}.xlsx"
    diff_json_path = round_dir / f"axial_diff_{args.round_id}.json"
    learning_review_path = round_dir / f"axial_learning_review_{args.round_id}.xlsx"
    learning_review_json_path = round_dir / f"axial_learning_review_{args.round_id}.json"
    learning_review_packet_path = paths.axial_learning_review_packet_path(args.round_id)
    write_axial_diff_xlsx(diff_path, diff_rows)
    save_json(diff_json_path, diff_rows)
    learning_review_rows = generate_axial_learning_review_rows(diff_rows)
    write_axial_learning_review_xlsx(learning_review_path, learning_review_rows)
    save_json(learning_review_json_path, learning_review_rows)
    learning_review_packet_path.write_text(
        build_learning_review_packet("axial", args.round_id, learning_review_rows),
        encoding="utf-8",
    )

    axial_item["axial_diff_path"] = str(diff_path)
    axial_item["axial_learning_review_path"] = str(learning_review_path)
    axial_item["axial_learning_review_json_path"] = str(learning_review_json_path)
    axial_item["axial_learning_review_packet_path"] = str(learning_review_packet_path)
    store.save_axial_codes(store.upsert_by_key(store.axial_codes(), axial_item, "round_id"))
    refresh_state_files(paths, store)
    append_log(paths, f"saved axial coding diff and learning review draft for `{args.round_id}`")
    refresh_wiki_with_audit(paths, store)
    print(diff_path)
    print(learning_review_path)


def cmd_generate_selective(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    transcript_rows = store.transcripts()
    if not transcript_rows or any(not row.get("transcript_human_confirmed") for row in transcript_rows):
        raise SystemExit("All transcripts must be human-confirmed before selective coding.")

    open_rows_meta = store.open_codes()
    if not open_rows_meta or any(not row.get("open_codes_human_confirmed") for row in open_rows_meta):
        raise SystemExit("All open codes must be human-confirmed before selective coding.")

    axial_item = find_required(store.axial_codes(), "round_id", args.round_id, "Axial coding round")
    if not axial_item.get("axial_codes_human_confirmed"):
        raise SystemExit("Human-confirmed axial coding is required before selective coding.")

    human_axial_rows = read_axial_xlsx(Path(str(axial_item["axial_human_path"])))
    seed_path = Path(args.seed_selective) if args.seed_selective else DEFAULT_SELECTIVE_SEED
    style_context = build_stage_style_context("selective", paths, store)
    selective_rows = generate_selective_rows(args.round_id, human_axial_rows, load_seed_rows(seed_path), style_context=style_context)

    round_dir = paths.round_dir(args.round_id)
    selective_path = round_dir / f"selective_codes_auto_{args.round_id}.xlsx"
    summary_path = round_dir / f"selective_storyline_auto_{args.round_id}.md"
    selective_json_path = round_dir / f"selective_codes_auto_{args.round_id}.json"
    write_selective_xlsx(selective_path, selective_rows)
    write_selective_storyline_md(summary_path, selective_rows)
    save_json(selective_json_path, selective_rows)
    influence_path, influence_json_path = write_influence_report(
        paths.selective_knowledge_influence_report_path(args.round_id),
        "selective",
        args.round_id,
        style_context,
        selective_rows,
    )

    selective_item = {
        "round_id": args.round_id,
        "selective_auto_path": str(selective_path),
        "selective_summary_path": str(summary_path),
        "selective_knowledge_influence_report_path": str(influence_path),
        "selective_knowledge_influence_report_json_path": str(influence_json_path),
        "selective_human_path": "",
        "selective_diff_path": "",
        "selective_started": True,
        "selective_codes_human_confirmed": False,
        "source_axial_round_id": args.round_id,
        "source_axial_human_path": str(axial_item.get("axial_human_path", "")),
        "source_open_interview_ids": [str(item.get("interview_id", "")) for item in open_rows_meta if item.get("open_codes_human_confirmed")],
        "source_open_human_paths": [str(item.get("open_human_path", "")) for item in open_rows_meta if item.get("open_codes_human_confirmed")],
        "selective_review_template_path": "",
        "selective_review_notes_path": "",
        "selective_trust_status": "auto_generated",
    }
    store.save_selective_codes(store.upsert_by_key(store.selective_codes(), selective_item, "round_id"))
    refresh_state_files(paths, store)
    append_log(paths, f"generated selective coding for `{args.round_id}`")
    refresh_wiki_with_audit(paths, store)
    print(selective_path)
    print(summary_path)


def cmd_prepare_selective_review(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    selective_item = find_required(store.selective_codes(), "round_id", args.round_id, "Selective coding round")
    auto_path = Path(str(selective_item.get("selective_auto_path", "")))
    if not auto_path.exists():
        raise SystemExit("Cannot prepare selective review before selective auto output exists.")

    round_dir = paths.round_dir(args.round_id)
    review_template_path = round_dir / f"selective_codes_human_template_{args.round_id}.xlsx"
    review_notes_path = round_dir / f"selective_review_packet_{args.round_id}.md"

    selective_rows = read_selective_xlsx(auto_path)
    write_selective_xlsx(review_template_path, selective_rows)
    review_notes = build_selective_review_notes(
        round_id=args.round_id,
        source_axial_round_id=str(selective_item.get("source_axial_round_id", "")),
        source_axial_human_path=str(selective_item.get("source_axial_human_path", "")),
        source_open_human_paths=[str(path) for path in selective_item.get("source_open_human_paths", [])],
        rows=selective_rows,
    )
    review_notes_path.write_text(review_notes, encoding="utf-8")

    selective_item["selective_review_template_path"] = str(review_template_path)
    selective_item["selective_review_notes_path"] = str(review_notes_path)
    selective_item["selective_trust_status"] = "review_pending"
    store.save_selective_codes(store.upsert_by_key(store.selective_codes(), selective_item, "round_id"))
    refresh_state_files(paths, store)
    append_log(paths, f"prepared selective review packet for `{args.round_id}`")
    print(review_template_path)
    print(review_notes_path)


def cmd_rebase_selective(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    transcript_rows = store.transcripts()
    if not transcript_rows or any(not row.get("transcript_human_confirmed") for row in transcript_rows):
        raise SystemExit("All transcripts must be human-confirmed before rebasing selective coding.")

    open_rows_meta = store.open_codes()
    if not open_rows_meta or any(not row.get("open_codes_human_confirmed") for row in open_rows_meta):
        raise SystemExit("All open codes must be human-confirmed before rebasing selective coding.")

    axial_item = find_required(store.axial_codes(), "round_id", args.source_axial_round_id, "Axial coding round")
    if not axial_item.get("axial_codes_human_confirmed"):
        raise SystemExit("Human-confirmed axial coding is required before rebasing selective coding.")

    human_axial_rows = read_axial_xlsx(Path(str(axial_item["axial_human_path"])))
    seed_path = Path(args.seed_selective) if args.seed_selective else DEFAULT_SELECTIVE_SEED
    style_context = build_stage_style_context("selective", paths, store)
    selective_rows = generate_selective_rows(args.round_id, human_axial_rows, load_seed_rows(seed_path), style_context=style_context)

    round_dir = paths.round_dir(args.round_id)
    selective_path = round_dir / f"selective_codes_auto_{args.round_id}.xlsx"
    summary_path = round_dir / f"selective_storyline_auto_{args.round_id}.md"
    selective_json_path = round_dir / f"selective_codes_auto_{args.round_id}.json"
    write_selective_xlsx(selective_path, selective_rows)
    write_selective_storyline_md(summary_path, selective_rows)
    save_json(selective_json_path, selective_rows)
    influence_path, influence_json_path = write_influence_report(
        paths.selective_knowledge_influence_report_path(args.round_id),
        "selective",
        args.round_id,
        style_context,
        selective_rows,
    )

    selective_item = {
        "round_id": args.round_id,
        "selective_auto_path": str(selective_path),
        "selective_summary_path": str(summary_path),
        "selective_knowledge_influence_report_path": str(influence_path),
        "selective_knowledge_influence_report_json_path": str(influence_json_path),
        "selective_human_path": "",
        "selective_diff_path": "",
        "selective_started": True,
        "selective_codes_human_confirmed": False,
        "source_axial_round_id": args.source_axial_round_id,
        "source_axial_human_path": str(axial_item.get("axial_human_path", "")),
        "source_open_interview_ids": [str(item.get("interview_id", "")) for item in open_rows_meta if item.get("open_codes_human_confirmed")],
        "source_open_human_paths": [str(item.get("open_human_path", "")) for item in open_rows_meta if item.get("open_codes_human_confirmed")],
        "selective_review_template_path": "",
        "selective_review_notes_path": "",
        "selective_trust_status": "rebased_auto",
    }
    store.save_selective_codes(store.upsert_by_key(store.selective_codes(), selective_item, "round_id"))
    refresh_state_files(paths, store)
    append_log(paths, f"rebased selective coding for `{args.round_id}` from axial `{args.source_axial_round_id}`")
    print(selective_path)
    print(summary_path)


def cmd_confirm_selective(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    selective_item = find_required(store.selective_codes(), "round_id", args.round_id, "Selective coding round")
    round_dir = paths.round_dir(args.round_id)
    human_src = Path(args.human_file).resolve()
    human_dest = round_dir / f"selective_codes_human_{args.round_id}.xlsx"
    copy_into_workspace(human_src, human_dest)

    selective_item["selective_human_path"] = str(human_dest)
    selective_item["selective_codes_human_confirmed"] = True
    selective_item["selective_trust_status"] = "human_confirmed"
    store.save_selective_codes(store.upsert_by_key(store.selective_codes(), selective_item, "round_id"))
    refresh_state_files(paths, store)
    append_log(paths, f"confirmed selective coding for `{args.round_id}`")
    refresh_wiki_with_audit(paths, store)
    print(human_dest)


def cmd_diff_selective(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    selective_item = find_required(store.selective_codes(), "round_id", args.round_id, "Selective coding round")
    if not selective_item.get("selective_codes_human_confirmed"):
        raise SystemExit("Cannot diff selective codes before human-confirmed selective coding exists.")

    auto_rows = read_selective_xlsx(Path(str(selective_item["selective_auto_path"])))
    human_rows = read_selective_xlsx(Path(str(selective_item["selective_human_path"])))
    diff_rows = generate_selective_diff_rows(auto_rows, human_rows)

    round_dir = paths.round_dir(args.round_id)
    diff_path = round_dir / f"selective_diff_{args.round_id}.xlsx"
    diff_json_path = round_dir / f"selective_diff_{args.round_id}.json"
    learning_review_path = round_dir / f"selective_learning_review_{args.round_id}.xlsx"
    learning_review_json_path = round_dir / f"selective_learning_review_{args.round_id}.json"
    learning_review_packet_path = paths.selective_learning_review_packet_path(args.round_id)
    write_selective_diff_xlsx(diff_path, diff_rows)
    save_json(diff_json_path, diff_rows)
    learning_review_rows = generate_selective_learning_review_rows(diff_rows)
    write_selective_learning_review_xlsx(learning_review_path, learning_review_rows)
    save_json(learning_review_json_path, learning_review_rows)
    learning_review_packet_path.write_text(
        build_learning_review_packet("selective", args.round_id, learning_review_rows),
        encoding="utf-8",
    )

    selective_item["selective_diff_path"] = str(diff_path)
    selective_item["selective_learning_review_path"] = str(learning_review_path)
    selective_item["selective_learning_review_json_path"] = str(learning_review_json_path)
    selective_item["selective_learning_review_packet_path"] = str(learning_review_packet_path)
    store.save_selective_codes(store.upsert_by_key(store.selective_codes(), selective_item, "round_id"))
    refresh_state_files(paths, store)
    append_log(paths, f"saved selective coding diff and learning review draft for `{args.round_id}`")
    refresh_wiki_with_audit(paths, store)
    print(diff_path)
    print(learning_review_path)


def cmd_confirm_learning_review(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)

    stage = args.stage
    source = Path(args.human_file).resolve()
    if stage == "open":
        item = find_required(store.open_codes(), "interview_id", args.artifact_id, "Open coding")
        dest = paths.interview_dir(args.artifact_id) / f"open_learning_review_human_{args.artifact_id}.xlsx"
        copy_into_workspace(source, dest)
        rows = read_open_learning_review_xlsx(dest)
        json_path = dest.with_suffix(".json")
        save_json(json_path, rows)
        item["open_learning_review_path"] = str(dest)
        item["open_learning_review_json_path"] = str(json_path)
        item["open_learning_review_confirmed"] = True
        store.save_open_codes(store.upsert_by_key(store.open_codes(), item, "interview_id"))
    elif stage == "axial":
        item = find_required(store.axial_codes(), "round_id", args.artifact_id, "Axial coding round")
        dest = paths.round_dir(args.artifact_id) / f"axial_learning_review_human_{args.artifact_id}.xlsx"
        copy_into_workspace(source, dest)
        rows = read_axial_learning_review_xlsx(dest)
        json_path = dest.with_suffix(".json")
        save_json(json_path, rows)
        item["axial_learning_review_path"] = str(dest)
        item["axial_learning_review_json_path"] = str(json_path)
        item["axial_learning_review_confirmed"] = True
        store.save_axial_codes(store.upsert_by_key(store.axial_codes(), item, "round_id"))
    else:
        item = find_required(store.selective_codes(), "round_id", args.artifact_id, "Selective coding round")
        dest = paths.round_dir(args.artifact_id) / f"selective_learning_review_human_{args.artifact_id}.xlsx"
        copy_into_workspace(source, dest)
        rows = read_selective_learning_review_xlsx(dest)
        json_path = dest.with_suffix(".json")
        save_json(json_path, rows)
        item["selective_learning_review_path"] = str(dest)
        item["selective_learning_review_json_path"] = str(json_path)
        item["selective_learning_review_confirmed"] = True
        store.save_selective_codes(store.upsert_by_key(store.selective_codes(), item, "round_id"))

    refresh_state_files(paths, store)
    append_log(paths, f"confirmed {stage} learning review for `{args.artifact_id}`")
    refresh_wiki_with_audit(paths, store)
    print(dest)
    print(json_path)


def cmd_refresh_wiki(_: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)
    append_log(paths, "refreshed knowledge wiki")
    state_payload = refresh_state_files(paths, store)
    refresh_wiki_with_audit(paths, store)
    write_project_status_report(paths, state_payload["run_state"])
    print(paths.wiki_dir)


def cmd_query_wiki(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)
    print(json.dumps(query_wiki(paths, args.query), ensure_ascii=False, indent=2))


def cmd_lint_wiki(_: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)
    print(json.dumps(lint_wiki(paths), ensure_ascii=False, indent=2))


def cmd_rebuild_wiki(_: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)
    append_log(paths, "rebuilt knowledge wiki")
    state_payload = refresh_state_files(paths, store)
    refresh_wiki_with_audit(paths, store)
    write_project_status_report(paths, state_payload["run_state"])
    print(paths.wiki_dir)


def cmd_project_report(_: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)
    state_payload = refresh_state_files(paths, store)
    report_path = write_project_status_report(paths, state_payload["run_state"])
    print(report_path)


def cmd_doctor(_: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)
    print(json.dumps(run_project_doctor(paths, store), ensure_ascii=False, indent=2))


def cmd_add_boundary_case(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)
    initialize_wiki(paths)
    append_case(paths.boundary_cases_path(), args.title, args.note, args.source)
    append_log(paths, f"added boundary case `{args.title}`")
    refresh_wiki_with_audit(paths, store)
    print(paths.boundary_cases_path())


def cmd_add_counterexample(args: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)
    initialize_wiki(paths)
    append_case(paths.counterexamples_path(), args.title, args.note, args.source)
    append_log(paths, f"added counterexample `{args.title}`")
    refresh_wiki_with_audit(paths, store)
    print(paths.counterexamples_path())


def cmd_status(_: argparse.Namespace) -> None:
    paths = app_paths()
    store = IndexStore(paths)
    ensure_initialized(store)
    state_payload = refresh_state_files(paths, store)
    payload = {
        "project_manifest": state_payload["project_manifest"],
        "run_state": state_payload["run_state"],
        "transcripts": store.transcripts(),
        "open_coding": store.open_codes(),
        "axial_coding": store.axial_codes(),
        "selective_coding": store.selective_codes(),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Grounded-theory coding automation CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init")
    init_parser.set_defaults(func=cmd_init)

    ingest_parser = subparsers.add_parser("ingest-transcript")
    ingest_parser.add_argument("--interview-id", required=True)
    ingest_parser.add_argument("--input", required=True)
    ingest_parser.add_argument("--input-type", required=True, choices=["text", "audio"])
    ingest_parser.add_argument("--asr-model-size", default="small")
    ingest_parser.add_argument("--asr-device", default="cpu")
    ingest_parser.add_argument("--asr-compute-type", default="int8")
    ingest_parser.add_argument("--asr-language", default="zh")
    ingest_parser.add_argument("--asr-beam-size", type=int, default=5)
    ingest_parser.add_argument("--no-vad-filter", action="store_true")
    ingest_parser.add_argument("--outline-prior-strength", default="weak", choices=["off", "weak", "medium"])
    ingest_parser.set_defaults(func=cmd_ingest_transcript)

    ingest_outline = subparsers.add_parser("ingest-outline")
    ingest_outline.add_argument("--interview-id", required=True)
    ingest_outline.add_argument("--input", required=True)
    ingest_outline.set_defaults(func=cmd_ingest_outline)

    backfill_guidance = subparsers.add_parser("backfill-transcript-guidance")
    backfill_guidance.add_argument("--interview-id")
    backfill_guidance.set_defaults(func=cmd_backfill_transcript_guidance)

    confirm_transcript = subparsers.add_parser("confirm-transcript")
    confirm_transcript.add_argument("--interview-id", required=True)
    confirm_transcript.add_argument("--human-file", required=True)
    confirm_transcript.set_defaults(func=cmd_confirm_transcript)

    generate_open = subparsers.add_parser("generate-open")
    generate_open.add_argument("--interview-id", required=True)
    generate_open.add_argument("--seed-open")
    generate_open.set_defaults(func=cmd_generate_open)

    prepare_open_review = subparsers.add_parser("prepare-open-review")
    prepare_open_review.add_argument("--interview-id", required=True)
    prepare_open_review.set_defaults(func=cmd_prepare_open_review)

    confirm_open = subparsers.add_parser("confirm-open")
    confirm_open.add_argument("--interview-id", required=True)
    confirm_open.add_argument("--human-file", required=True)
    confirm_open.set_defaults(func=cmd_confirm_open)

    diff_open = subparsers.add_parser("diff-open")
    diff_open.add_argument("--interview-id", required=True)
    diff_open.set_defaults(func=cmd_diff_open)

    generate_axial = subparsers.add_parser("generate-axial")
    generate_axial.add_argument("--round-id", required=True)
    generate_axial.add_argument("--seed-axial")
    generate_axial.set_defaults(func=cmd_generate_axial)

    confirm_axial = subparsers.add_parser("confirm-axial")
    confirm_axial.add_argument("--round-id", required=True)
    confirm_axial.add_argument("--human-file", required=True)
    confirm_axial.set_defaults(func=cmd_confirm_axial)

    diff_axial = subparsers.add_parser("diff-axial")
    diff_axial.add_argument("--round-id", required=True)
    diff_axial.set_defaults(func=cmd_diff_axial)

    generate_selective = subparsers.add_parser("generate-selective")
    generate_selective.add_argument("--round-id", required=True)
    generate_selective.add_argument("--seed-selective")
    generate_selective.set_defaults(func=cmd_generate_selective)

    rebase_selective = subparsers.add_parser("rebase-selective")
    rebase_selective.add_argument("--round-id", required=True)
    rebase_selective.add_argument("--source-axial-round-id", required=True)
    rebase_selective.add_argument("--seed-selective")
    rebase_selective.set_defaults(func=cmd_rebase_selective)

    prepare_selective_review = subparsers.add_parser("prepare-selective-review")
    prepare_selective_review.add_argument("--round-id", required=True)
    prepare_selective_review.set_defaults(func=cmd_prepare_selective_review)

    confirm_selective = subparsers.add_parser("confirm-selective")
    confirm_selective.add_argument("--round-id", required=True)
    confirm_selective.add_argument("--human-file", required=True)
    confirm_selective.set_defaults(func=cmd_confirm_selective)

    diff_selective = subparsers.add_parser("diff-selective")
    diff_selective.add_argument("--round-id", required=True)
    diff_selective.set_defaults(func=cmd_diff_selective)

    confirm_learning_review = subparsers.add_parser("confirm-learning-review")
    confirm_learning_review.add_argument("--stage", required=True, choices=["open", "axial", "selective"])
    confirm_learning_review.add_argument("--artifact-id", required=True)
    confirm_learning_review.add_argument("--human-file", required=True)
    confirm_learning_review.set_defaults(func=cmd_confirm_learning_review)

    status = subparsers.add_parser("status")
    status.set_defaults(func=cmd_status)

    refresh_wiki = subparsers.add_parser("refresh-wiki")
    refresh_wiki.set_defaults(func=cmd_refresh_wiki)

    query_wiki_parser = subparsers.add_parser("query-wiki")
    query_wiki_parser.add_argument("--query", required=True)
    query_wiki_parser.set_defaults(func=cmd_query_wiki)

    lint_wiki_parser = subparsers.add_parser("lint-wiki")
    lint_wiki_parser.set_defaults(func=cmd_lint_wiki)

    rebuild_wiki_parser = subparsers.add_parser("rebuild-wiki")
    rebuild_wiki_parser.set_defaults(func=cmd_rebuild_wiki)

    project_report_parser = subparsers.add_parser("project-report")
    project_report_parser.set_defaults(func=cmd_project_report)

    doctor_parser = subparsers.add_parser("doctor")
    doctor_parser.set_defaults(func=cmd_doctor)

    boundary = subparsers.add_parser("add-boundary-case")
    boundary.add_argument("--title", required=True)
    boundary.add_argument("--note", required=True)
    boundary.add_argument("--source", required=True)
    boundary.set_defaults(func=cmd_add_boundary_case)

    counterexample = subparsers.add_parser("add-counterexample")
    counterexample.add_argument("--title", required=True)
    counterexample.add_argument("--note", required=True)
    counterexample.add_argument("--source", required=True)
    counterexample.set_defaults(func=cmd_add_counterexample)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

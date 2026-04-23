from __future__ import annotations

from pathlib import Path
from typing import Any

from .paths import AppPaths
from .storage import IndexStore, save_json


def _path_exists(path_str: str) -> bool:
    return bool(path_str) and Path(path_str).exists()


def _is_study_included(row: dict[str, Any]) -> bool:
    return bool(row.get("study_included", True))


def build_project_manifest(paths: AppPaths) -> dict[str, Any]:
    return {
        "project_name": "GTCoder",
        "schema_version": "0.3",
        "workflow_mode": "human_led_simplified",
        "structure_layers": [
            "raw_sources",
            "indexes_and_state",
            "coding_runtime",
            "diff_and_style_learning",
            "knowledge_wiki",
            "project_governance",
        ],
        "workspace_root": str(paths.root),
        "indexes_dir": str(paths.indexes_dir),
        "workspace_dir": str(paths.workspace_dir),
        "wiki_dir": str(paths.wiki_dir),
    }


def _coverage_bucket(total: int, confirmed: int) -> dict[str, int]:
    return {
        "total": total,
        "confirmed": confirmed,
        "pending": max(total - confirmed, 0),
    }


def _latest_confirmed_round_id(rows: list[dict[str, Any]], key: str) -> str:
    latest = ""
    for row in rows:
        if row.get(key):
            latest = str(row.get("round_id", ""))
    return latest


def _find_stale_selective_rounds(
    axial_rows: list[dict[str, Any]],
    selective_rows: list[dict[str, Any]],
) -> list[str]:
    latest_confirmed_axial_round_id = _latest_confirmed_round_id(axial_rows, "axial_codes_human_confirmed")
    stale_round_ids: list[str] = []
    if not latest_confirmed_axial_round_id:
        return stale_round_ids

    for row in selective_rows:
        if not row.get("selective_started"):
            continue
        if str(row.get("selective_trust_status", "")).strip() == "archived_demo":
            continue
        source_round_id = str(row.get("source_axial_round_id", "")).strip()
        if source_round_id and source_round_id != latest_confirmed_axial_round_id:
            stale_round_ids.append(str(row.get("round_id", "")))
    return stale_round_ids


def _find_selective_rounds_missing_source_metadata(selective_rows: list[dict[str, Any]]) -> list[str]:
    missing_round_ids: list[str] = []
    for row in selective_rows:
        if not row.get("selective_started"):
            continue
        if not str(row.get("source_axial_round_id", "")).strip():
            missing_round_ids.append(str(row.get("round_id", "")))
    return missing_round_ids


def build_run_state(paths: AppPaths, store: IndexStore) -> dict[str, Any]:
    transcripts = store.transcripts()
    open_rows = store.open_codes()
    axial_rows = store.axial_codes()
    selective_rows = store.selective_codes()
    missing_artifacts = store.missing_artifacts()

    study_transcripts = [row for row in transcripts if _is_study_included(row)]
    excluded_transcripts = [row for row in transcripts if not _is_study_included(row)]
    study_open_rows = [row for row in open_rows if _is_study_included(row)]
    excluded_open_rows = [row for row in open_rows if not _is_study_included(row)]
    active_missing_artifacts = [row for row in missing_artifacts if str(row.get("status", "missing")).strip() == "missing"]

    transcript_total = len(study_transcripts)
    transcript_confirmed = sum(1 for row in study_transcripts if row.get("transcript_human_confirmed"))
    outlines_attached = sum(1 for row in transcripts if row.get("outline_attached"))
    outline_guided_dialogue = sum(1 for row in transcripts if row.get("outline_guided_dialogue_used"))
    outline_guided_asr = sum(1 for row in transcripts if row.get("outline_guided_asr_used"))
    role_inference_ready = sum(1 for row in transcripts if str(row.get("role_inference_status", "")).strip())

    open_total = max(transcript_total, len(study_open_rows))
    open_confirmed = sum(1 for row in study_open_rows if row.get("open_codes_human_confirmed"))
    open_diff_complete = sum(
        1 for row in study_open_rows if row.get("open_codes_human_confirmed") and _path_exists(str(row.get("open_diff_path", "")))
    )

    axial_total = len(axial_rows)
    axial_confirmed = sum(1 for row in axial_rows if row.get("axial_codes_human_confirmed"))
    axial_diff_complete = sum(
        1 for row in axial_rows if row.get("axial_codes_human_confirmed") and _path_exists(str(row.get("axial_diff_path", "")))
    )

    selective_total = max(axial_total, len(selective_rows))
    selective_started = sum(1 for row in selective_rows if row.get("selective_started"))
    selective_confirmed = sum(1 for row in selective_rows if row.get("selective_codes_human_confirmed"))
    selective_diff_complete = sum(
        1
        for row in selective_rows
        if row.get("selective_codes_human_confirmed") and _path_exists(str(row.get("selective_diff_path", "")))
    )

    gates = {
        "transcript_ingest_ready": True,
        "open_generation_ready": transcript_total > 0 and transcript_confirmed == transcript_total,
        "axial_generation_ready": open_total > 0 and open_confirmed == open_total,
        "selective_generation_ready": open_total > 0 and axial_total > 0 and axial_confirmed == axial_total,
        "open_diff_complete": open_total > 0 and open_diff_complete == open_total,
        "axial_diff_complete": open_total > 0 and axial_total > 0 and axial_diff_complete == axial_total,
        "selective_diff_complete": open_total > 0 and selective_total > 0 and selective_diff_complete == selective_total,
    }
    latest_confirmed_axial_round_id = _latest_confirmed_round_id(axial_rows, "axial_codes_human_confirmed")
    latest_confirmed_selective_round_id = _latest_confirmed_round_id(selective_rows, "selective_codes_human_confirmed")
    stale_selective_round_ids = _find_stale_selective_rounds(axial_rows, selective_rows)
    selective_round_ids_missing_source_metadata = _find_selective_rounds_missing_source_metadata(selective_rows)

    if transcript_total == 0 and active_missing_artifacts:
        current_stage = "awaiting_real_transcripts"
    elif gates["selective_generation_ready"] and gates["selective_diff_complete"]:
        current_stage = "closed_loop_complete"
    elif transcript_total > 0 and selective_started:
        current_stage = "selective_in_review"
    elif transcript_total > 0 and axial_total:
        current_stage = "axial_in_review"
    elif open_total:
        current_stage = "open_in_review"
    elif transcript_total:
        current_stage = "transcript_in_review"
    else:
        current_stage = "transcript_ingest"

    return {
        "current_stage": current_stage,
        "gates": gates,
        "coverage": {
            "transcripts": _coverage_bucket(transcript_total, transcript_confirmed),
            "open": {
                **_coverage_bucket(open_total, open_confirmed),
                "diff_complete": open_diff_complete,
                "excluded": len(excluded_open_rows),
            },
            "axial": {
                "total_rounds": axial_total,
                "human_confirmed_rounds": axial_confirmed,
                "pending_rounds": max(axial_total - axial_confirmed, 0),
                "diff_complete_rounds": axial_diff_complete,
            },
            "selective": {
                "total_rounds": selective_total,
                "started_rounds": selective_started,
                "human_confirmed_rounds": selective_confirmed,
                "pending_rounds": max(selective_total - selective_confirmed, 0),
                "diff_complete_rounds": selective_diff_complete,
            },
            "study_scope": {
                "included_transcripts": len(study_transcripts),
                "excluded_transcripts": len(excluded_transcripts),
                "included_open": len(study_open_rows),
                "excluded_open": len(excluded_open_rows),
                "missing_artifacts": len(active_missing_artifacts),
            },
            "transcript_guidance": {
                "outlines_attached": outlines_attached,
                "outline_guided_dialogue": outline_guided_dialogue,
                "outline_guided_asr": outline_guided_asr,
                "role_inference_ready": role_inference_ready,
            },
            "demo_scope": {
                "transcripts": len(excluded_transcripts),
                "open": len(excluded_open_rows),
                "axial_rounds": axial_total,
                "selective_rounds": len(selective_rows),
            },
        },
        "artifacts": {
            "transcript_ids": [str(row.get("interview_id", "")) for row in study_transcripts],
            "excluded_transcript_ids": [str(row.get("interview_id", "")) for row in excluded_transcripts],
            "open_ids": [str(row.get("interview_id", "")) for row in study_open_rows],
            "excluded_open_ids": [str(row.get("interview_id", "")) for row in excluded_open_rows],
            "outline_attached_transcript_ids": [
                str(row.get("interview_id", "")) for row in transcripts if row.get("outline_attached")
            ],
            "axial_round_ids": [str(row.get("round_id", "")) for row in axial_rows],
            "selective_round_ids": [str(row.get("round_id", "")) for row in selective_rows],
            "latest_confirmed_axial_round_id": latest_confirmed_axial_round_id,
            "latest_confirmed_selective_round_id": latest_confirmed_selective_round_id,
            "missing_artifact_ids": [str(row.get("artifact_id", "")) for row in active_missing_artifacts],
        },
        "stale_dependencies": {
            "selective_round_ids": stale_selective_round_ids,
            "selective_round_ids_missing_source_metadata": selective_round_ids_missing_source_metadata,
        },
    }


def refresh_state_files(paths: AppPaths, store: IndexStore) -> dict[str, Any]:
    manifest = build_project_manifest(paths)
    run_state = build_run_state(paths, store)
    save_json(paths.project_manifest_path(), manifest)
    save_json(paths.run_state_path(), run_state)
    return {"project_manifest": manifest, "run_state": run_state}

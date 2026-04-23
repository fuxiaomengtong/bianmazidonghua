from __future__ import annotations

from pathlib import Path
from typing import Any

from .paths import AppPaths
from .state import build_run_state
from .storage import IndexStore
from .wiki_utils import lint_wiki


def _add(findings: list[dict[str, Any]], severity: str, scope: str, message: str) -> None:
    findings.append({"severity": severity, "scope": scope, "message": message})


def _path_exists(path_str: str) -> bool:
    return bool(path_str) and Path(path_str).exists()


def _is_study_included(row: dict[str, Any]) -> bool:
    return bool(row.get("study_included", True))


def _latest_artifact_mtime(paths: AppPaths) -> float:
    latest = 0.0
    for base in (paths.indexes_dir, paths.workspace_dir):
        for path in base.rglob("*"):
            if path.is_file():
                if path == paths.run_state_path() or path == paths.project_manifest_path():
                    continue
                latest = max(latest, path.stat().st_mtime)
    return latest


def run_project_doctor(paths: AppPaths, store: IndexStore) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []

    if not paths.project_manifest_path().exists():
        _add(findings, "error", "state", "project_manifest.json is missing")
    if not paths.run_state_path().exists():
        _add(findings, "error", "state", "run_state.json is missing")

    for row in store.transcripts():
        interview_id = str(row.get("interview_id", "unknown"))
        if row.get("transcript_human_confirmed") and not _path_exists(str(row.get("dialogue_human_path", ""))):
            _add(findings, "error", "transcript", f"confirmed transcript `{interview_id}` is missing its human file")
        if not _path_exists(str(row.get("dialogue_auto_path", ""))):
            _add(findings, "warning", "transcript", f"transcript `{interview_id}` is missing its auto dialogue file")
        if row.get("outline_attached") and not _path_exists(str(row.get("outline_structured_path", ""))):
            _add(findings, "warning", "transcript", f"transcript `{interview_id}` is missing its structured outline file")
        if _path_exists(str(row.get("dialogue_auto_path", ""))) and not str(row.get("role_inference_status", "")).strip():
            _add(findings, "warning", "transcript", f"transcript `{interview_id}` does not have role inference metadata yet")

    transcript_confirmed = {str(row.get("interview_id", "")): bool(row.get("transcript_human_confirmed")) for row in store.transcripts()}

    for row in store.open_codes():
        interview_id = str(row.get("interview_id", "unknown"))
        if not _is_study_included(row):
            continue
        if row.get("open_codes_human_confirmed") and not transcript_confirmed.get(interview_id, False):
            _add(findings, "error", "open", f"open coding `{interview_id}` is confirmed before transcript confirmation")
        if not row.get("open_codes_human_confirmed") and _path_exists(str(row.get("open_auto_path", ""))) and not _path_exists(str(row.get("open_review_template_path", ""))):
            _add(findings, "warning", "open", f"open coding `{interview_id}` does not have a review template yet")
        if row.get("open_codes_human_confirmed") and not _path_exists(str(row.get("open_human_path", ""))):
            _add(findings, "error", "open", f"confirmed open coding `{interview_id}` is missing its human xlsx")
        if row.get("open_codes_human_confirmed") and not _path_exists(str(row.get("open_diff_path", ""))):
            _add(findings, "warning", "open", f"confirmed open coding `{interview_id}` does not have a saved diff yet")

    any_open_unconfirmed = any(not row.get("open_codes_human_confirmed") for row in store.open_codes() if _is_study_included(row))
    for row in store.axial_codes():
        round_id = str(row.get("round_id", "unknown"))
        if row.get("axial_codes_human_confirmed") and any_open_unconfirmed:
            _add(findings, "error", "axial", f"axial round `{round_id}` is confirmed while some open coding remains unconfirmed")
        if row.get("axial_codes_human_confirmed") and not _path_exists(str(row.get("axial_human_path", ""))):
            _add(findings, "error", "axial", f"confirmed axial round `{round_id}` is missing its human xlsx")
        if row.get("axial_codes_human_confirmed") and not _path_exists(str(row.get("axial_diff_path", ""))):
            _add(findings, "warning", "axial", f"confirmed axial round `{round_id}` does not have a saved diff yet")

    axial_confirmed = {str(row.get("round_id", "")): bool(row.get("axial_codes_human_confirmed")) for row in store.axial_codes()}
    for row in store.selective_codes():
        round_id = str(row.get("round_id", "unknown"))
        if row.get("selective_started") and not axial_confirmed.get(round_id, False):
            _add(findings, "error", "selective", f"selective round `{round_id}` started before axial confirmation")
        if row.get("selective_started") and not _path_exists(str(row.get("selective_auto_path", ""))):
            _add(findings, "error", "selective", f"selective round `{round_id}` is missing its auto xlsx")
        if row.get("selective_started") and not row.get("selective_codes_human_confirmed") and not _path_exists(str(row.get("selective_review_template_path", ""))):
            _add(findings, "warning", "selective", f"selective round `{round_id}` does not have a review template yet")
        if row.get("selective_codes_human_confirmed") and not _path_exists(str(row.get("selective_human_path", ""))):
            _add(findings, "error", "selective", f"confirmed selective round `{round_id}` is missing its human xlsx")
        if row.get("selective_codes_human_confirmed") and not _path_exists(str(row.get("selective_diff_path", ""))):
            _add(findings, "warning", "selective", f"confirmed selective round `{round_id}` does not have a saved diff yet")

    wiki_issues = lint_wiki(paths)
    for issue in wiki_issues:
        _add(findings, issue["severity"], "wiki", f"{issue['page']}: {issue['message']}")

    wiki_index = paths.wiki_index_path()
    if wiki_index.exists():
        latest_artifact = _latest_artifact_mtime(paths)
        if latest_artifact and latest_artifact - wiki_index.stat().st_mtime > 2.0:
            _add(findings, "warning", "wiki", "wiki appears older than the latest project artifact; consider running `refresh-wiki`")
    else:
        _add(findings, "error", "wiki", "knowledge wiki index is missing")

    run_state = build_run_state(paths, store)
    if run_state.get("coverage", {}).get("study_scope", {}).get("included_transcripts", 0) == 0:
        _add(
            findings,
            "warning",
            "study_scope",
            "no real study transcripts are currently ingested; existing coding artifacts should be treated as demo or structure-validation outputs",
        )
    if run_state["gates"]["selective_generation_ready"] and not run_state["gates"]["selective_diff_complete"]:
        _add(findings, "warning", "state", "selective stage is reachable but selective human/diff closure is still incomplete")
    stale_selective_round_ids = run_state.get("stale_dependencies", {}).get("selective_round_ids", [])
    for round_id in stale_selective_round_ids:
        _add(
            findings,
            "warning",
            "state",
            f"selective round `{round_id}` is using stale upstream axial input; regenerate it from the latest human-confirmed axial round",
        )
    missing_source_metadata_round_ids = run_state.get("stale_dependencies", {}).get(
        "selective_round_ids_missing_source_metadata",
        [],
    )
    for round_id in missing_source_metadata_round_ids:
        _add(
            findings,
            "warning",
            "state",
            f"selective round `{round_id}` does not record its upstream axial source yet; treat it as untrusted until regenerated or re-confirmed",
        )
    for row in store.missing_artifacts():
        if str(row.get("status", "missing")).strip() != "missing":
            continue
        artifact_id = str(row.get("artifact_id", "unknown"))
        scope = str(row.get("stage", "artifact"))
        reason = str(row.get("reason", "")).strip()
        message = f"missing required artifact `{artifact_id}`"
        if reason:
            message += f": {reason}"
        _add(findings, "warning", scope, message)

    if not findings:
        _add(findings, "info", "project", "no structural issues detected")
    return findings

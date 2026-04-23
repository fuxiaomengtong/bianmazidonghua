from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from .paths import AppPaths


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


class IndexStore:
    def __init__(self, paths: AppPaths) -> None:
        self.paths = paths

    def init_indexes(self) -> None:
        save_json(self.paths.transcript_index_path(), [])
        save_json(self.paths.open_index_path(), [])
        save_json(self.paths.axial_index_path(), [])
        save_json(self.paths.selective_index_path(), [])
        save_json(self.paths.missing_artifacts_index_path(), [])
        save_json(
            self.paths.project_manifest_path(),
            {
                "project_name": "GTCoder",
                "schema_version": "0.3",
                "workflow_mode": "human_led_simplified",
            },
        )
        save_json(
            self.paths.run_state_path(),
            {
                "current_stage": "transcript_ingest",
                "gates": {
                    "transcript_ingest_ready": True,
                    "open_generation_ready": False,
                    "axial_generation_ready": False,
                    "selective_generation_ready": False,
                    "open_diff_complete": False,
                    "axial_diff_complete": False,
                    "selective_diff_complete": False,
                },
                "coverage": {
                    "transcripts": {"total": 0, "confirmed": 0, "pending": 0},
                    "open": {"total": 0, "confirmed": 0, "pending": 0, "diff_complete": 0},
                    "axial": {"total_rounds": 0, "human_confirmed_rounds": 0, "pending_rounds": 0, "diff_complete_rounds": 0},
                    "selective": {
                        "total_rounds": 0,
                        "started_rounds": 0,
                        "human_confirmed_rounds": 0,
                        "pending_rounds": 0,
                        "diff_complete_rounds": 0,
                    },
                    "transcript_guidance": {
                        "outlines_attached": 0,
                        "outline_guided_dialogue": 0,
                        "outline_guided_asr": 0,
                        "role_inference_ready": 0,
                    },
                },
                "artifacts": {
                    "transcript_ids": [],
                    "outline_attached_transcript_ids": [],
                    "open_ids": [],
                    "axial_round_ids": [],
                    "selective_round_ids": [],
                },
            },
        )

    def transcripts(self) -> list[dict[str, Any]]:
        rows = load_json(self.paths.transcript_index_path(), [])
        return rows if isinstance(rows, list) else [rows]

    def open_codes(self) -> list[dict[str, Any]]:
        rows = load_json(self.paths.open_index_path(), [])
        return rows if isinstance(rows, list) else [rows]

    def axial_codes(self) -> list[dict[str, Any]]:
        rows = load_json(self.paths.axial_index_path(), [])
        return rows if isinstance(rows, list) else [rows]

    def selective_codes(self) -> list[dict[str, Any]]:
        rows = load_json(self.paths.selective_index_path(), [])
        return rows if isinstance(rows, list) else [rows]

    def missing_artifacts(self) -> list[dict[str, Any]]:
        rows = load_json(self.paths.missing_artifacts_index_path(), [])
        return rows if isinstance(rows, list) else [rows]

    def save_transcripts(self, rows: list[dict[str, Any]]) -> None:
        save_json(self.paths.transcript_index_path(), rows)

    def save_open_codes(self, rows: list[dict[str, Any]]) -> None:
        save_json(self.paths.open_index_path(), rows)

    def save_axial_codes(self, rows: list[dict[str, Any]]) -> None:
        save_json(self.paths.axial_index_path(), rows)

    def save_selective_codes(self, rows: list[dict[str, Any]]) -> None:
        save_json(self.paths.selective_index_path(), rows)

    def save_missing_artifacts(self, rows: list[dict[str, Any]]) -> None:
        save_json(self.paths.missing_artifacts_index_path(), rows)

    def upsert_by_key(
        self,
        rows: list[dict[str, Any]],
        item: dict[str, Any],
        key: str,
    ) -> list[dict[str, Any]]:
        updated = False
        result = []
        for row in rows:
            if row.get(key) == item.get(key):
                result.append(item)
                updated = True
            else:
                result.append(row)
        if not updated:
            result.append(item)
        return result


def copy_into_workspace(src: Path, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.resolve() == dest.resolve():
        return dest
    shutil.copy2(src, dest)
    return dest

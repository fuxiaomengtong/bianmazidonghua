from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppPaths:
    root: Path
    data_dir: Path
    inputs_dir: Path
    workspace_dir: Path
    exports_dir: Path
    indexes_dir: Path
    wiki_dir: Path

    @classmethod
    def from_root(cls, root: Path) -> "AppPaths":
        data_dir = root / "data"
        return cls(
            root=root,
            data_dir=data_dir,
            inputs_dir=data_dir / "inputs",
            workspace_dir=data_dir / "workspace",
            exports_dir=root / "exports",
            indexes_dir=data_dir / "indexes",
            wiki_dir=root / "knowledge_wiki",
        )

    def ensure(self) -> None:
        for path in (
            self.data_dir,
            self.inputs_dir,
            self.workspace_dir,
            self.exports_dir,
            self.indexes_dir,
            self.wiki_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)

    def transcript_index_path(self) -> Path:
        return self.indexes_dir / "transcript_index.json"

    def open_index_path(self) -> Path:
        return self.indexes_dir / "open_coding_index.json"

    def axial_index_path(self) -> Path:
        return self.indexes_dir / "axial_coding_index.json"

    def selective_index_path(self) -> Path:
        return self.indexes_dir / "selective_coding_index.json"

    def missing_artifacts_index_path(self) -> Path:
        return self.indexes_dir / "missing_artifacts.json"

    def project_manifest_path(self) -> Path:
        return self.indexes_dir / "project_manifest.json"

    def run_state_path(self) -> Path:
        return self.indexes_dir / "run_state.json"

    def interview_dir(self, interview_id: str) -> Path:
        return self.workspace_dir / interview_id

    def round_dir(self, round_id: str) -> Path:
        return self.workspace_dir / "rounds" / round_id

    def wiki_index_path(self) -> Path:
        return self.wiki_dir / "index.md"

    def wiki_log_path(self) -> Path:
        return self.wiki_dir / "log.md"

    def open_style_rules_path(self) -> Path:
        return self.wiki_dir / "open_coding_style_rules.md"

    def open_standard_v2_path(self) -> Path:
        return self.wiki_dir / "open_coding_standard_v2.md"

    def axial_style_rules_path(self) -> Path:
        return self.wiki_dir / "axial_coding_style_rules.md"

    def axial_standard_v2_path(self) -> Path:
        return self.wiki_dir / "axial_coding_standard_v2.md"

    def selective_style_rules_path(self) -> Path:
        return self.wiki_dir / "selective_coding_style_rules.md"

    def selective_standard_v2_path(self) -> Path:
        return self.wiki_dir / "selective_coding_standard_v2.md"

    def boundary_cases_path(self) -> Path:
        return self.wiki_dir / "boundary_cases.md"

    def counterexamples_path(self) -> Path:
        return self.wiki_dir / "counterexamples.md"

    def storyline_candidates_path(self) -> Path:
        return self.wiki_dir / "current_storyline_candidates.md"

    def cross_interview_comparisons_path(self) -> Path:
        return self.wiki_dir / "cross_interview_comparisons.md"

    def category_evolution_memos_path(self) -> Path:
        return self.wiki_dir / "category_evolution_memos.md"

    def negative_cases_path(self) -> Path:
        return self.wiki_dir / "negative_cases.md"

    def saturation_tracker_path(self) -> Path:
        return self.wiki_dir / "saturation_tracker.md"

    def researcher_decisions_path(self) -> Path:
        return self.wiki_dir / "researcher_decisions.md"

    def few_shot_cases_path(self) -> Path:
        return self.wiki_dir / "few_shot_cases.md"

    def stale_dependency_notes_path(self) -> Path:
        return self.wiki_dir / "stale_dependency_notes.md"

    def missing_artifacts_wiki_path(self) -> Path:
        return self.wiki_dir / "missing_artifacts.md"

    def transcript_role_rules_path(self) -> Path:
        return self.wiki_dir / "transcript_role_inference_rules.md"

    def knowledge_change_preview_path(self) -> Path:
        return self.wiki_dir / "knowledge_change_preview.md"

    def open_learning_review_packet_path(self, interview_id: str) -> Path:
        return self.interview_dir(interview_id) / f"open_learning_review_packet_{interview_id}.md"

    def axial_learning_review_packet_path(self, round_id: str) -> Path:
        return self.round_dir(round_id) / f"axial_learning_review_packet_{round_id}.md"

    def selective_learning_review_packet_path(self, round_id: str) -> Path:
        return self.round_dir(round_id) / f"selective_learning_review_packet_{round_id}.md"

    def open_knowledge_influence_report_path(self, interview_id: str) -> Path:
        return self.interview_dir(interview_id) / f"open_knowledge_influence_{interview_id}.md"

    def axial_knowledge_influence_report_path(self, round_id: str) -> Path:
        return self.round_dir(round_id) / f"axial_knowledge_influence_{round_id}.md"

    def selective_knowledge_influence_report_path(self, round_id: str) -> Path:
        return self.round_dir(round_id) / f"selective_knowledge_influence_{round_id}.md"

from __future__ import annotations

from pathlib import Path
from typing import Any

from .paths import AppPaths


def build_project_status_report(run_state: dict[str, Any]) -> str:
    study_scope = run_state.get("coverage", {}).get("study_scope", {})
    demo_scope = run_state.get("coverage", {}).get("demo_scope", {})
    axial = run_state.get("coverage", {}).get("axial", {})
    selective = run_state.get("coverage", {}).get("selective", {})
    artifacts = run_state.get("artifacts", {})
    stale = run_state.get("stale_dependencies", {})

    lines = [
        "# GTCoder 项目现状报告",
        "",
        "## 基本结论",
        "",
        f"- 当前阶段：{run_state.get('current_stage', 'unknown')}",
        f"- 真实研究访谈文本：{study_scope.get('included_transcripts', 0)}",
        f"- 演示 / benchmark 访谈文本：{demo_scope.get('transcripts', 0)}",
        "- 后端结构完成度：75%",
        "- 研究就绪完成度：20%",
        "- 综合完成度建议口径：35%",
        "",
        "## 研究链",
        "",
        f"- 真实 transcript：{study_scope.get('included_transcripts', 0)}",
        f"- 真实 open：{study_scope.get('included_open', 0)}",
        "- 真实 axial：0",
        "- 真实 selective：0",
        f"- 缺失 artifact：{', '.join(artifacts.get('missing_artifact_ids', [])) or '无'}",
        "",
        "## 演示链",
        "",
        f"- transcript：{demo_scope.get('transcripts', 0)}",
        f"- open：{demo_scope.get('open', 0)}",
        f"- axial rounds：{demo_scope.get('axial_rounds', 0)}",
        f"- selective rounds：{demo_scope.get('selective_rounds', 0)}",
        f"- 排除的 transcript ids：{', '.join(artifacts.get('excluded_transcript_ids', [])) or '无'}",
        "",
        "## 仍然有效的能力",
        "",
        f"- axial human-confirmed rounds：{axial.get('human_confirmed_rounds', 0)}/{axial.get('total_rounds', 0)}",
        f"- axial diff-complete rounds：{axial.get('diff_complete_rounds', 0)}/{axial.get('total_rounds', 0)}",
        f"- selective human-confirmed rounds：{selective.get('human_confirmed_rounds', 0)}/{selective.get('total_rounds', 0)}",
        f"- selective diff-complete rounds：{selective.get('diff_complete_rounds', 0)}/{selective.get('total_rounds', 0)}",
        "- wiki / few-shot / doctor / graphify 仍然可作为结构验证与演示能力使用",
        "",
        "## 当前不应误判为真实研究进展的内容",
        "",
        "- 现有 coding artifacts 主要来自 demo/sample/benchmark 材料。",
        "- 当前 human/diff 更接近结构验证，不等于真实研究上的人工修订闭环。",
        "- style learning 目前主要沉淀的是 demo few-shot，而不是研究语料上的稳定风格。",
        "",
        "## 关键缺口",
        "",
        "- 第一份真实研究访谈文本尚未进入系统。",
        f"- stale selective rounds：{', '.join(stale.get('selective_round_ids', [])) or '无'}",
        "- 在真实 transcript 为 0 的前提下，研究链上的 open / axial / selective 都应视为 0。",
        "",
    ]
    return "\n".join(lines)


def write_project_status_report(paths: AppPaths, run_state: dict[str, Any]) -> Path:
    output_dir = paths.root / "graphify-out"
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "PROJECT_STATUS_REPORT.md"
    report_path.write_text(build_project_status_report(run_state), encoding="utf-8")
    return report_path

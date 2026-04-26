# Current Status

Last updated: 2026-04-26

## Repository State

- GitHub repository: `https://github.com/fuxiaomengtong/bianmazidonghua`
- Main branch is the deployment branch.
- Local research data and generated workspace state are intentionally ignored by git.

## Implemented Core Capabilities

- Project initialization and indexes.
- Text/audio ingest.
- Local `faster-whisper` ASR integration.
- Outline ingest and `outline_structured.json`.
- Outline-guided ASR hints with `outline_prior_strength`.
- Dialogue normalization into `访谈者` / `被访谈者`.
- Role inference metadata and transcript review packet generation.
- Open / axial / selective auto, human, diff structures.
- Methodology compatibility guidance: current `axial` is treated as focused coding plus axial analysis; current `selective` is treated as theoretical coding plus selective/core-storyline analysis.
- Runtime compatibility: `generate_axial_rows` now keeps `axial_label` as a focused/category candidate and moves mechanism propositions into explanatory fields.
- Runtime compatibility: `generate_selective_rows` now uses theoretical-candidate language, including core/storyline candidates, temporary integration, relationship-proposition notes, tensions, and recheck notes.
- Golden sample regression coverage for open -> axial(focused-compatible) -> selective(theoretical-compatible) generation semantics.
- Learning review drafts for open / axial / selective diffs.
- `confirm-learning-review` to approve learning material.
- Learning audit packets, wiki change preview, and generation influence reports.
- Wiki style pages, few-shot anchors, comparative memo pages, doctor, status, and project report.
- GPU machine helper docs and `scripts/batch-transcribe.ps1`.

## Most Recent Change

The learning layer was made auditable:

- `diff-open`, `diff-axial`, and `diff-selective` write readable `*_learning_review_packet_*.md` files.
- `refresh-wiki` writes `knowledge_wiki/knowledge_change_preview.md`.
- `generate-open`, `generate-axial`, and `generate-selective` write `*_knowledge_influence_*.md/json`.
- These files do not review or rewrite current coding outputs; they only help humans decide what enters persistent knowledge and inspect later knowledge influence.

The coding-layer migration has begun at runtime while preserving compatibility:

- Current engineering names remain `open / axial / selective`.
- `axial` runtime output is now focused-compatible: short category candidates in `axial_label`, mechanism explanation in `mechanism_summary`.
- `selective` runtime output is now theoretical-compatible: candidate language, temporary integration, relationship proposition notes, tensions, and recheck notes.
- No CLI names, file names, or schemas have been renamed yet.

The raw material handling layer was also hardened:

- `--outline-prior-strength off|weak|medium` was added to `ingest-transcript`.
- Default is `weak`.
- Weak ASR mode uses a conservative prompt and strong glossary terms instead of full outline questions.
- Transcript role metadata now separates `question_form_score`, `answer_form_score`, `outline_topic_score`, and `speaker_turn_score`.
- Each transcript ingest writes `*_dialogue_auto_full.md`, organizer payload `*_dialogue_auto_segments.json`, and `*_transcript_review_packet.md`.
- Transcript organizer contract v1 is in place: `asr_text` is preserved, `clean_text` is only lightly organized, `risk_flags` drive review packet inclusion, and ASR suggestions are not auto-applied.
- Batch transcription supports `-OutlinePriorStrength`.

## Current Real-Data Status

Real transcript human confirmation is intentionally deferred to the GPU / second computer workflow.

Do not assume real interviews have completed the human-confirmed coding chain unless `python cli.py status` on that machine proves it.

## Known Local-Only State

Local `data/`, `exports/`, `graphify-out/`, audio files, generated Excel files, and wiki runtime pages are not portable source files.

# GTCoder

GTCoder is a backend-first, human-led grounded theory coding workflow for interview materials.

It is designed for this staged pipeline:

1. Audio or text ingest
2. Transcript normalization into interviewer / respondent dialogue
3. Human-confirmed transcript
4. Open coding
5. Human open revision
6. Open diff
7. Axial coding
8. Human axial revision
9. Axial diff
10. Selective coding
11. Human selective revision
12. Selective diff
13. Wiki, style learning, doctor, and status

The project intentionally stays backend-first. It does not require a frontend to run the core workflow.

## Methodology Compatibility Map

The current engineering names remain `open`, `axial`, and `selective` for CLI and file compatibility. Methodologically, the project is converging toward this grounded-theory workflow:

```text
transcript_human -> open coding -> focused coding -> theoretical coding -> learning update
```

| Current engineering layer | Methodology position | Current responsibility |
| --- | --- | --- |
| `open` | open coding | Stay close to transcript material and describe actions, judgments, tensions, and experience units. |
| `axial` | focused coding + axial analysis compatibility layer | Carry focused/category candidates while retaining dimensions, related open codes, mechanism memos, boundaries, and relation notes. |
| `selective` | theoretical coding + selective analysis compatibility layer | Carry core category candidates, storyline candidates, process notes, candidate propositions, tensions, and evidence/recheck cues. |

Important transition rule: do not treat a mechanism proposition as a category/code name. For example, `anonymity lowers bystander intervention responsibility` belongs in a relationship statement, mechanism memo, or candidate proposition. A shorter category name such as `platform features` can be acceptable only when it includes dimensions, evidence, boundaries, and relationship notes.

See [docs/architecture/coding_layers.md](docs/architecture/coding_layers.md) for the target focused/theoretical schema draft, and [docs/architecture/coding_layer_examples.md](docs/architecture/coding_layer_examples.md) for examples and rubrics. These documents are compatibility guides, not runtime migrations.

## Current Design Principles

- Human-led, Codex-assisted
- Staged and gate-controlled
- Auto / human / diff artifacts preserved at every coding layer
- Lightweight markdown wiki instead of heavy review-agent infrastructure
- Portability first: generated state is local, source code is versioned

## What Is Versioned

This repository is meant to track:

- source code under `src/`
- tests under `tests/`
- bundled seed examples under `resources/seeds/`
- workflow standards under `knowledge_wiki/`
- top-level CLI and package metadata

This repository is **not** meant to track:

- local interview audio
- local transcript/index state
- generated workspaces
- graphify outputs
- machine-specific vendor/tool downloads

Those paths are ignored in `.gitignore`.

## Repository Layout

```text
.
|- cli.py
|- pyproject.toml
|- src/gtcoder/
|- tests/
|- resources/
|  \- seeds/
|- knowledge_wiki/
|  |- index.md
|  |- log.md
|  |- open_coding_standard_v2.md
|  |- axial_coding_standard_v2.md
|  |- selective_coding_standard_v2.md
|  \- transcript_role_inference_rules.md
\- data/
   |- inputs/      # local only, ignored
   |- indexes/     # local only, ignored
   \- workspace/   # local only, ignored
```

## Requirements

- Python 3.11 or newer
- `openpyxl` for Excel artifact IO
- Optional: `faster-whisper` for audio transcription

## Install

### Base install

```bash
pip install -e .
```

### Audio install

If you want to transcribe audio on the target machine:

```bash
pip install -e .[audio]
```

If you prefer using a local `faster-whisper` source checkout instead of an installed package, set:

```bash
set GTCODER_FASTER_WHISPER_REPO=D:\path\to\faster-whisper-repo
```

GTCoder now tries these in order:

1. installed `faster_whisper` package
2. `GTCODER_FASTER_WHISPER_REPO`
3. legacy local fallback used on the original machine

## Seeds

Bundled seed examples now live in:

```text
resources/seeds/
```

By default, the CLI reads from that directory.

If you want to override it on another machine:

```bash
set GTCODER_SEED_DIR=D:\path\to\custom\seeds
```

## Quick Start On a Fresh Machine

### 1. Initialize local state

```bash
python cli.py init
```

This creates local indexes, workspace directories, and the wiki scaffold under `data/` and `knowledge_wiki/`.

### 2. Attach an interview outline

```bash
python cli.py ingest-outline --interview-id study_001 --input path\to\outline.docx
```

This copies the outline into the interview workspace and generates:

- `<interview_id>_outline_structured.json`

### 3. Ingest transcript or audio

Text:

```bash
python cli.py ingest-transcript --interview-id study_001 --input path\to\raw.txt --input-type text
```

Audio:

```bash
python cli.py ingest-transcript ^
  --interview-id study_001 ^
  --input path\to\audio.m4a ^
  --input-type audio ^
  --asr-model-size tiny ^
  --asr-device cpu ^
  --asr-compute-type int8 ^
  --asr-language zh ^
  --outline-prior-strength weak
```

For long interview audio on CPU, `tiny/int8/cpu` is the practical starting point.

On a GPU machine, you can switch to a larger model and GPU device after confirming the local `faster-whisper` environment works.

`--outline-prior-strength` controls how strongly the interview outline can influence transcript ingest:

- `off`: no outline hints for ASR or transcript cleanup.
- `weak`: default; conservative ASR glossary plus outline-guided role metadata.
- `medium`: explicit opt-in for stronger outline prompting, mainly for controlled comparison.

### 4. Human confirm transcript

```bash
python cli.py confirm-transcript --interview-id study_001 --human-file path\to\study_001_dialogue_human.txt
```

### 5. Generate open coding

```bash
python cli.py generate-open --interview-id study_001
python cli.py prepare-open-review --interview-id study_001
```

### 6. Human confirm open coding and diff

```bash
python cli.py confirm-open --interview-id study_001 --human-file path\to\study_001_open_human.xlsx
python cli.py diff-open --interview-id study_001
python cli.py confirm-learning-review --stage open --artifact-id study_001 --human-file path\to\open_learning_review_human_study_001.xlsx
```

`diff-open` now creates both the normal diff and a learning-review draft. Fill `human_learning_decision` before promoting cases into stable few-shot anchors.

### 7. Continue to axial and selective

```bash
python cli.py generate-axial --round-id round1
python cli.py confirm-axial --round-id round1 --human-file path\to\axial_codes_human_round1.xlsx
python cli.py diff-axial --round-id round1
python cli.py confirm-learning-review --stage axial --artifact-id round1 --human-file path\to\axial_learning_review_human_round1.xlsx

python cli.py generate-selective --round-id round1
python cli.py prepare-selective-review --round-id round1
python cli.py confirm-selective --round-id round1 --human-file path\to\selective_codes_human_round1.xlsx
python cli.py diff-selective --round-id round1
python cli.py confirm-learning-review --stage selective --artifact-id round1 --human-file path\to\selective_learning_review_human_round1.xlsx
```

During the transition period, read `generate-axial` as generating focused/category candidates plus axial analysis notes, and read `generate-selective` as generating theoretical/storyline candidates rather than final theory.

## Command Reference

```bash
python cli.py init
python cli.py ingest-outline --interview-id <id> --input <outline>
python cli.py ingest-transcript --interview-id <id> --input <file> --input-type text|audio
python cli.py backfill-transcript-guidance [--interview-id <id>]
python cli.py confirm-transcript --interview-id <id> --human-file <txt>

python cli.py generate-open --interview-id <id>
python cli.py prepare-open-review --interview-id <id>
python cli.py confirm-open --interview-id <id> --human-file <xlsx>
python cli.py diff-open --interview-id <id>
python cli.py confirm-learning-review --stage open --artifact-id <id> --human-file <xlsx>

python cli.py generate-axial --round-id <round>
python cli.py confirm-axial --round-id <round> --human-file <xlsx>
python cli.py diff-axial --round-id <round>
python cli.py confirm-learning-review --stage axial --artifact-id <round> --human-file <xlsx>

python cli.py generate-selective --round-id <round>
python cli.py rebase-selective --round-id <round> --source-axial-round-id <round>
python cli.py prepare-selective-review --round-id <round>
python cli.py confirm-selective --round-id <round> --human-file <xlsx>
python cli.py diff-selective --round-id <round>
python cli.py confirm-learning-review --stage selective --artifact-id <round> --human-file <xlsx>

python cli.py status
python cli.py doctor
python cli.py refresh-wiki
python cli.py rebuild-wiki
python cli.py lint-wiki
python cli.py query-wiki --query "<term>"
python cli.py project-report
python cli.py add-boundary-case --title "..." --note "..." --source "..."
python cli.py add-counterexample --title "..." --note "..." --source "..."
```

## Learning Review and Comparative Wiki

The project now separates `diff` from durable learning. Each diff command writes a learning-review draft with `reason_quality`, `learning_recommendation`, `human_learning_decision`, and `human_learning_note`.

- Use `learnable` or `learnable_with_note` in `human_learning_decision` when a revision is safe to become a few-shot/style anchor.
- Leave uncertain rows blank, or mark them `hold_for_human_review` / `do_not_learn`, to keep them out of stable few-shot retrieval.
- `refresh-wiki` maintains lightweight comparative memo pages: `cross_interview_comparisons.md`, `category_evolution_memos.md`, `negative_cases.md`, `saturation_tracker.md`, and `researcher_decisions.md`.

The learning audit layer makes that learning path inspectable without changing current coding outputs:

- `diff-open`, `diff-axial`, and `diff-selective` also write `*_learning_review_packet_*.md`, a readable card view of recommended, candidate, and not-recommended learning items.
- `refresh-wiki` writes `knowledge_wiki/knowledge_change_preview.md`, showing which human-confirmed learning rows would enter the wiki and which unconfirmed rows are skipped.
- `generate-open`, `generate-axial`, and `generate-selective` write `*_knowledge_influence_*.md/json`, tracing the style rules, few-shot anchors, new candidate labels, and overfit warnings visible to that generation run.

These audit files are not a return of the old review-agent loop. They do not rewrite open, axial, or selective outputs. They only help a human decide what enters persistent knowledge and inspect how persistent knowledge may influence later generation.

## Outline-Guided Transcript Processing

The outline layer is assistive only.

- It is a soft prior, not a fixed questionnaire.
- Not every outline question needs to appear in the real interview.
- It should not pre-fill respondent answers.
- It is only used to improve:
  - ASR hinting
  - interviewer / respondent role scoring
  - manual review focus

Transcript ingest can also emit:

- `dialogue_auto_full.md`
- `dialogue_auto_segments.json`
- `transcript_review_packet.md`

These files are the transcript organizer contract. The organizer is not a transcript rewriter:

- It may split segments, infer speaker roles, add light punctuation, and flag risks.
- It must preserve `asr_text` as the raw ASR/source wording.
- It may put suspected corrections into `asr_suggestions`, but `applied` stays `false` until human confirmation.
- It must not summarize, expand, theorize, normalize oral speech into essay prose, or inject outline wording into respondent speech.

Each segment can include:

- `segment_id`
- `asr_text`
- `clean_text`
- `speaker_role`
- `role_confidence`
- `role_reason`
- `matched_outline_topic`
- `question_form_score`
- `answer_form_score`
- `outline_topic_score`
- `speaker_turn_score`
- `risk_flags`
- `needs_human_review`
- `review_reason`
- `asr_suggestions`

The review packet is a filtered view over `risk_flags`; `dialogue_auto_full.md` remains the complete machine-organized view for global context.

## Wiki Layer

The wiki is a lightweight markdown memory layer between raw sources and downstream coding decisions.

Important pages:

- `open_coding_standard_v2.md`
- `axial_coding_standard_v2.md`
- `selective_coding_standard_v2.md`
- `transcript_role_inference_rules.md`

Generated local pages such as style rules, storyline candidates, few-shot cases, boundary cases, and logs are intentionally treated as local state rather than portable source files.

## Study Scope vs Demo Scope

The project distinguishes:

- `study_included: true` for real research artifacts
- `study_included: false` for demo, benchmark, or diagnostic artifacts

This keeps `status`, `doctor`, and project reporting honest.

## Health Checks

Use these regularly:

```bash
python cli.py status
python cli.py doctor
python cli.py refresh-wiki
python cli.py project-report
```

## Portability Notes for Another Computer

Before moving to another machine:

- clone the repository
- install Python 3.11+
- install the package, optionally with `[audio]`
- run `python cli.py init`
- copy or provide your own local interview audio and outline files
- keep generated data local; do not treat `data/indexes/` or `data/workspace/` as source-controlled assets

If the target machine has a GPU, start by validating one short audio file first, then scale up to batch transcription.

For a step-by-step Windows GPU setup, see:

- [docs/windows-gpu-deployment.md](docs/windows-gpu-deployment.md)
- [docs/gpu-first-day-checklist.md](docs/gpu-first-day-checklist.md)
- [scripts/batch-transcribe.ps1](scripts/batch-transcribe.ps1)

Common batch transcription patterns on a GPU machine:

```powershell
# Preview only
powershell -ExecutionPolicy Bypass -File .\scripts\batch-transcribe.ps1 `
  -AudioDir "D:\interviews" `
  -OutlinePath "D:\path\to\outline.docx" `
  -OutlinePriorStrength "weak" `
  -DryRun

# Continue a second batch from study_021
powershell -ExecutionPolicy Bypass -File .\scripts\batch-transcribe.ps1 `
  -AudioDir "D:\interviews\batch-2" `
  -OutlinePath "D:\path\to\outline.docx" `
  -OutlinePriorStrength "weak" `
  -InterviewPrefix "study" `
  -StartIndex 21 `
  -SkipExisting `
  -ContinueOnError `
  -FailureLogPath ".\exports\batch-2-failures.json" `
  -SuccessLogPath ".\exports\batch-2-success.json"

# Only process a subset such as mp3 files
powershell -ExecutionPolicy Bypass -File .\scripts\batch-transcribe.ps1 `
  -AudioDir "D:\interviews" `
  -OutlinePath "D:\path\to\outline.docx" `
  -FilePattern "*.mp3"
```

## What Changed To Improve Portability

This cleaned repository version fixes several issues from the original local workspace:

- seed files are bundled in `resources/seeds/`
- ASR no longer depends only on a hardcoded `D:` drive path
- generated indexes and workspaces are now local-only
- machine-specific logs and study data are excluded from git
- README now documents a full fresh-machine setup flow

## Known Limits

- Human confirmation is still required before downstream coding is trusted.
- Audio batching is still CLI-driven; there is no frontend job dashboard.
- The project preserves a simplified human-led workflow and intentionally avoids a heavy review-agent loop.

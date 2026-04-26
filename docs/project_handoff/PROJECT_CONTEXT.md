# GTCoder Project Context

## What This Project Is

GTCoder is a backend-first, human-led grounded theory coding workflow for interview materials.

It supports this chain:

1. audio or text ingest
2. interview outline ingest as a soft prior
3. ASR transcription when the input is audio
4. two-speaker transcript normalization
5. human-confirmed transcript
6. open coding
7. human open revision
8. open diff and learning review
9. axial coding
10. human axial revision
11. axial diff and learning review
12. selective coding
13. human selective revision
14. selective diff and learning review
15. wiki / few-shot / comparative memo refresh

## Methodology Direction

The current CLI and file names still use `open`, `axial`, and `selective` for compatibility. The method direction is being clarified as:

```text
transcript_human -> open coding -> focused coding -> theoretical coding -> learning update
```

Compatibility mapping:

| Current engineering layer | Methodology position | Notes |
| --- | --- | --- |
| `open` | open coding | Stays close to material and answers "what is happening here?" |
| `axial` | focused coding + axial analysis compatibility layer | Temporarily carries focused/category candidates and relation analysis fields such as dimensions, mechanism memos, boundaries, and related open evidence. |
| `selective` | theoretical coding + selective analysis compatibility layer | Temporarily carries theoretical/storyline candidates, core category candidates, process notes, candidate propositions, tensions, and recheck cues. |

Do not immediately rename CLI commands or artifact names. First keep the compatibility layer explicit, then add focused/theoretical schema fields gradually.

Detailed target schema draft: `docs/architecture/coding_layers.md`.
Examples and rubrics: `docs/architecture/coding_layer_examples.md`.

## Method Boundaries

- The system is Codex-assisted, not fully automated.
- Human-confirmed artifacts are the trusted inputs for later stages.
- Auto outputs are drafts until confirmed.
- The interview outline is a soft prior, not a fixed questionnaire template.
- The wiki is a lightweight research memory layer, not an autonomous governance system.
- Do not add frontend work unless explicitly requested.
- Do not reintroduce complex review-agent systems at this stage.

## Architecture Layers

1. Raw material handling: `asr.py`, `outline.py`, `dialogue.py`
2. Index and state tracking: `storage.py`, `paths.py`, `state.py`
3. Coding runtime: `coding.py`, `style.py`
4. Diff and learning review: `coding.py`, `main.py`
5. Learning audit and knowledge wiki: `audit.py`, `wiki.py`, `wiki_utils.py`, `knowledge_wiki/`
6. Operations and validation: `doctor.py`, `reporting.py`, docs, scripts

## Current Generator Types

- Open coding generator: style-aware, few-shot supported, grounded in human-confirmed transcript.
- Axial coding generator: currently a focused/category-candidate generator with axial analysis fields, reads human-confirmed open codes.
- Selective coding generator: currently a theoretical/storyline-candidate generator with selective-analysis fields, reads human-confirmed axial/open materials.
- Transcript preprocessing generator: ASR + transcript organizer contract + role/risk metadata, always requiring human confirmation before coding. It writes both a complete machine view and a risk-filtered review packet.

## Established Decisions

- `transcript_human` is the only trusted input for open coding.
- `open_human` is the trusted input for the current `axial` compatibility layer, which should be read as focused coding plus axial analysis.
- `axial_human` is the trusted input for the current `selective` compatibility layer, which should be read as theoretical coding plus core/storyline candidate selection.
- `diff` is not automatically learning material.
- `learning_review` gates whether a diff case can become a stable few-shot/style anchor.
- Learning audit files make learning inspectable: `*_learning_review_packet_*.md`, `knowledge_change_preview.md`, and `*_knowledge_influence_*.md/json`.
- Demo/sample materials must not be counted as real study corpus coverage.
- Transcript LLM work is organizer work, not rewriter work: preserve `asr_text`, keep suspected corrections in `asr_suggestions`, and only let `transcript_human` become trusted material.
- Mechanism propositions should not be used as code/category names. Put them in `relationship_statement`, `mechanism_memo`, `candidate_proposition`, or existing memo fields until the schema grows dedicated names.

## Do Not Do

- Do not commit local `data/`, audio, Excel outputs, Graphify outputs, or machine-specific workspace artifacts.
- Do not let outline prompts rewrite or normalize respondent speech.
- Do not treat outline topic matching as speaker-role truth.
- Do not bypass human confirmation gates.
- Do not make the wiki learn from unreviewed diffs when learning review exists.
- Do not treat learning audit reports as a review mechanism for current outputs; they only govern persistent knowledge intake and later influence tracing.

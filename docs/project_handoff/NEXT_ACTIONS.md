# Next Actions

## On The GPU / Second Computer

Use `docs/operations/real_interview_runbook.md` as the primary step-by-step operational guide.

1. Clone or pull the GitHub repository.
2. Install Python 3.11+ and project dependencies.
3. Run:

```powershell
python cli.py init
python cli.py doctor
```

4. Validate one short audio file first:

```powershell
python cli.py ingest-outline --interview-id study_001 --input "D:\path\to\outline.docx"
python cli.py ingest-transcript `
  --interview-id study_001 `
  --input "D:\path\to\short-audio.m4a" `
  --input-type audio `
  --asr-model-size small `
  --asr-device cuda `
  --asr-compute-type float16 `
  --asr-language zh `
  --outline-prior-strength weak
```

5. Inspect:

- `*_asr_raw.txt`
- `*_dialogue_auto.txt`
- `*_dialogue_auto_full.md`
- `*_dialogue_auto_segments.json`
- `*_transcript_review_packet.md`

`*_dialogue_auto_full.md` is the complete machine-organized view. `*_transcript_review_packet.md` is the risk-filtered checklist. If they disagree, preserve the raw ASR/source wording and resolve only in the human transcript.

6. For A/B checks, rerun a short file once with:

```powershell
--outline-prior-strength off
```

7. Only after the single-file check is acceptable, run batch transcription:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\batch-transcribe.ps1 `
  -AudioDir "D:\interviews" `
  -OutlinePath "D:\path\to\outline.docx" `
  -OutlinePriorStrength "weak" `
  -InterviewPrefix "study" `
  -ModelSize "small" `
  -Device "cuda" `
  -ComputeType "float16" `
  -Language "zh" `
  -SkipExisting `
  -ContinueOnError `
  -FailureLogPath ".\exports\batch-failures.json" `
  -SuccessLogPath ".\exports\batch-success.json"
```

## After Transcription

1. Human-confirm transcripts.
2. Run open coding in small batches.
3. Human-revise open coding and write `change_note` where possible.
4. Run `diff-open`.
5. Review `open_learning_review_packet_*.md` first, then edit `open_learning_review_*.xlsx`.
6. Fill `human_learning_decision`.
7. Run `confirm-learning-review`.
8. Run `refresh-wiki` and inspect `knowledge_wiki/knowledge_change_preview.md`.
9. Inspect the next `*_knowledge_influence_*.md/json` after generation to confirm wiki/few-shot influence is not over-constraining new materials.

## Methodology Transition Work

1. Keep CLI/file names as `open`, `axial`, and `selective` for now.
2. Treat current `axial` output as focused-compatible at runtime: short category candidates in labels, mechanism explanation in memo fields.
3. Treat current `selective` output as theoretical-compatible at runtime: candidate language, temporary integration, relationship proposition notes, tensions, and recheck notes.
4. Use `docs/architecture/coding_layers.md` as the target schema draft.
5. Use `docs/architecture/coding_layer_examples.md` as the rubric and examples baseline.
6. Validate the new runtime semantics on real `transcript_human` artifacts before introducing dedicated `focused` / `theoretical` commands or schemas.
7. Add focused/theoretical schema fields gradually; do not do a one-shot migration.
8. When writing or reviewing outputs, keep mechanism propositions out of code/category names. Put them in mechanism, relationship, or candidate-proposition memo fields.

## Do Not Start Yet

- Do not start axial coding from unconfirmed open codes.
- Do not start selective coding from demo-only axial materials.
- Do not promote unreviewed learning-review rows into few-shot anchors.
- Do not treat learning audit reports as old-style output review; they are only for persistent knowledge intake and influence tracing.
- Do not rename all `axial/selective` commands before the compatibility mapping and schema transition are stable.

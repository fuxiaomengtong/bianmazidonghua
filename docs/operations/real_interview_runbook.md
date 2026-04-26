# Real Interview Runbook

Last updated: 2026-04-26

This runbook is for the GPU / second computer workflow where real interview
audio and human-confirmed research artifacts are processed locally. It is
intentionally operational, not methodological: it explains how to run the
existing commands safely without changing the coding pipeline.

## Scope

Use this runbook when we are working with:

- real interview audio or transcript inputs
- real outlines / interview guides
- local human-confirmed transcript and coding artifacts

Do not use GitHub as a storage location for raw interview audio, raw transcript
text, human-confirmed transcript text, or research outputs derived from real
participants.

## Privacy Boundary

Keep these local-only:

- raw audio files
- raw ASR text
- transcript review packets for real interviews
- `transcript_human`
- real open / axial / selective coding outputs
- local wiki runtime pages generated from real study materials

The repository should only contain code, docs, tests, templates, and
methodology artifacts that are safe to share.

## Machine Setup

1. Clone the repository on the GPU / second computer.
2. Install Python 3.11+ and project dependencies.
3. Run:

```powershell
python cli.py init
python cli.py doctor
```

4. If the machine will run CUDA ASR, verify GPU availability before a long run:

```powershell
nvidia-smi
```

## First Real Interview: Single-File Validation

Start with one short real interview before any batch run.

### Ingest outline

```powershell
python cli.py ingest-outline `
  --interview-id study_001 `
  --input "D:\path\to\outline.docx"
```

### Ingest transcript/audio with conservative outline prior

```powershell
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

### Inspect transcript-layer outputs

Review these local artifacts:

- `*_asr_raw.txt`
- `*_dialogue_auto.txt`
- `*_dialogue_auto_full.md`
- `*_dialogue_auto_segments.json`
- `*_transcript_review_packet.md`

Interpretation:

- `*_dialogue_auto_full.md` is the complete machine-organized transcript view.
- `*_transcript_review_packet.md` is the risk-filtered human review checklist.
- If the packet and the full view disagree, preserve raw wording and resolve the issue only in the human-confirmed transcript.

## Outline Prior A/B Check

Before running a large batch, compare `weak` and `off` on one short file.

### Off

```powershell
python cli.py ingest-transcript `
  --interview-id study_001_ab_off `
  --input "D:\path\to\short-audio.m4a" `
  --input-type audio `
  --asr-model-size small `
  --asr-device cuda `
  --asr-compute-type float16 `
  --asr-language zh `
  --outline-prior-strength off
```

### Weak

```powershell
python cli.py ingest-transcript `
  --interview-id study_001_ab_weak `
  --input "D:\path\to\short-audio.m4a" `
  --input-type audio `
  --asr-model-size small `
  --asr-device cuda `
  --asr-compute-type float16 `
  --asr-language zh `
  --outline-prior-strength weak
```

### Compare

Check:

- whether domain terms are recognized more accurately
- whether outline words are hallucinated into the transcript
- whether spoken questions become over-normalized
- whether role inference becomes easier or noisier
- whether `*_transcript_review_packet.md` actually reduces human review effort

Default recommendation remains `weak` unless the A/B check shows that `off`
preserves the transcript better for the current interview style.

## Human Confirmation Workflow

Only `transcript_human` should feed later coding stages.

Suggested local flow for one real interview:

1. Review `*_transcript_review_packet.md`.
2. Cross-check against `*_dialogue_auto_full.md`.
3. Produce the human-confirmed transcript.
4. Run open coding.
5. Human-revise open coding and record `change_note` where possible.
6. Run `diff-open`.
7. Review `open_learning_review_packet_*.md`.
8. Fill `human_learning_decision` in the learning review workbook.
9. Run `confirm-learning-review`.
10. Run `refresh-wiki`.
11. Inspect `knowledge_wiki/knowledge_change_preview.md`.
12. Inspect the next `*_knowledge_influence_*.md/json`.

## Batch Transcription

Only run batch mode after the single-file validation looks acceptable.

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

## Ground Rules During Real Runs

- Do not commit or push real interview artifacts.
- Do not treat learning audit as an old review mechanism.
- Do not let theoretical-layer tension or recheck notes auto-modify upstream human artifacts.
- Do not start axial/focused-compatible coding from unconfirmed open artifacts.
- Do not start selective/theoretical-compatible coding from demo-only upstream rounds.

## What Success Looks Like

For the first real interview, success means:

- transcript organization is usable
- human transcript confirmation is practical
- open coding stays close to respondent material
- focused-compatible axial labels stay short and non-propositional
- theoretical-compatible selective outputs stay candidate-oriented
- learning audit artifacts remain readable and human-gated

# GPU First-Day Checklist

Use this checklist on a new Windows GPU machine before starting large interview batches.

## 1. Confirm the GPU is visible

```powershell
nvidia-smi
```

Expected:

- the NVIDIA driver is visible
- the GPU appears in the output

If this fails, stop here and fix the driver/runtime first.

## 2. Create and activate a clean virtual environment

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

## 3. Install GTCoder with audio support

```powershell
pip install -e .
pip install -e .[audio]
```

## 4. Confirm `faster-whisper` imports

```powershell
python -c "from faster_whisper import WhisperModel; print('faster-whisper import OK')"
```

Expected:

```text
faster-whisper import OK
```

If this fails, fix the CUDA / cuDNN / package installation before doing anything else.

## 5. Initialize local project state

```powershell
python cli.py init
```

## 6. Attach the interview outline if you have one

```powershell
python cli.py ingest-outline --interview-id study_001 --input "D:\path\to\outline.docx"
```

This is optional but recommended. It only provides weak ASR and role-inference hints.

## 7. Run one short-file GPU transcription test

```powershell
python cli.py ingest-transcript `
  --interview-id study_001 `
  --input "D:\path\to\short-test-audio.m4a" `
  --input-type audio `
  --asr-model-size small `
  --asr-device cuda `
  --asr-compute-type float16 `
  --asr-language zh `
  --outline-prior-strength weak
```

Expected:

- the command finishes without import/runtime errors
- a transcript text file is generated
- a dialogue-normalized file is generated
- a complete `*_dialogue_auto_full.md` machine-organized view is generated
- an organizer payload `*_dialogue_auto_segments.json` is generated
- a risk-filtered `*_transcript_review_packet.md` is generated

## 8. Run project health checks

```powershell
python cli.py doctor
python cli.py status
```

You want to see:

- no missing ASR import/runtime problems
- the new interview appears in project state

## 9. Only then start a batch run

Use the helper script:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\batch-transcribe.ps1 `
  -AudioDir "D:\interviews" `
  -OutlinePath "D:\path\to\outline.docx" `
  -InterviewPrefix "study" `
  -ModelSize "small" `
  -Device "cuda" `
  -ComputeType "float16" `
  -Language "zh" `
  -OutlinePriorStrength "weak"
```

Useful optional flags:

- `-DryRun`: print planned commands without starting transcription
- `-SkipExisting`: skip interview IDs that already have `data\workspace\<interview_id>\<interview_id>_dialogue_auto.txt`
- `-ContinueOnError`: record failures and continue with the next file; the script still exits nonzero at the end if any file failed
- `-OutlinePriorStrength`: default `weak`; use `off` for no-outline A/B checks
- `-FailureLogPath`: write the failure list to a JSON file for later review
- `-SuccessLogPath`: write the successful interview list to a JSON file for later review
- `-FilePattern`: limit the batch to one extension or filename pattern
- `-StartIndex`: continue numbering from a later interview ID

## If something fails

- `nvidia-smi` fails: fix the NVIDIA driver/toolkit first
- `faster_whisper` import fails: fix Python deps or CUDA/cuDNN runtime
- one short audio file fails: do not start a batch run yet
- a batch fails mid-run: rerun the failed file alone with `ingest-transcript`

## Related docs

- [windows-gpu-deployment.md](windows-gpu-deployment.md)
- [../scripts/batch-transcribe.ps1](../scripts/batch-transcribe.ps1)

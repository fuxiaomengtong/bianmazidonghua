# GTCoder Windows GPU Deployment Guide

This guide is for running GTCoder on another Windows computer that has an NVIDIA GPU and is mainly intended for faster audio transcription with `faster-whisper`.

It assumes:

- the repository is cloned locally
- Python 3.11 or newer is available
- you want to keep generated data local
- you want to use the existing CLI instead of adding a separate batch runner

## 1. Clone the Repository

```powershell
git clone https://github.com/fuxiaomengtong/bianmazidonghua.git
cd bianmazidonghua
```

## 2. Create a Virtual Environment

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

## 3. Install GTCoder

Base install:

```powershell
pip install -e .
```

Audio install:

```powershell
pip install -e .[audio]
```

This installs the Python package and the optional `faster-whisper` dependency used by `ingest-transcript --input-type audio`.

## 4. Prepare NVIDIA Runtime

According to the official `faster-whisper` README, current GPU execution requires NVIDIA GPU libraries compatible with:

- CUDA 12
- cuBLAS for CUDA 12
- cuDNN 9 for CUDA 12

Primary sources:

- [faster-whisper README](https://github.com/SYSTRAN/faster-whisper)
- [NVIDIA CUDA downloads](https://developer.nvidia.com/cuda-downloads)

Important compatibility note from the official `faster-whisper` README:

- newer `ctranslate2` builds target CUDA 12 + cuDNN 9
- older CUDA 11 / cuDNN 8 setups may require pinning older `ctranslate2`

For this project, the simplest path on a fresh Windows GPU machine is:

1. install a recent NVIDIA driver
2. install CUDA 12 runtime/toolkit from NVIDIA
3. ensure the required CUDA and cuDNN DLLs are available on `PATH`

If you already have a working local `faster-whisper` source checkout, GTCoder can also use it through:

```powershell
$env:GTCODER_FASTER_WHISPER_REPO = "D:\path\to\faster-whisper-repo"
```

But the preferred setup on the new machine is usually the installed Python package:

```powershell
pip install -e .[audio]
```

## 5. Validate the Python Side First

Before running GTCoder, check whether `faster_whisper` imports correctly:

```powershell
python -c "from faster_whisper import WhisperModel; print('faster-whisper import OK')"
```

Expected result:

```text
faster-whisper import OK
```

If this import fails, fix the CUDA / cuDNN / `PATH` problem first before trying the project CLI.

## 6. Initialize Local Project State

```powershell
python cli.py init
```

This creates local indexes and workspace folders under `data/`. These are intentionally local and should not be committed back to git.

## 7. Optional: Attach an Interview Outline First

If you have a real interview outline, attach it before audio transcription so GTCoder can use it as a soft prior for:

- ASR hinting
- interviewer / respondent role scoring
- transcript review focus

```powershell
python cli.py ingest-outline --interview-id study_001 --input "D:\path\to\outline.docx"
```

This does **not** force the interview into a fixed questionnaire. It only provides weak guidance.

## 8. Validate with One Short Audio File First

Start with a single file before attempting any batch run.

Example GPU command:

```powershell
python cli.py ingest-transcript `
  --interview-id study_001 `
  --input "D:\path\to\study_001.m4a" `
  --input-type audio `
  --asr-model-size small `
  --asr-device cuda `
  --asr-compute-type float16 `
  --asr-language zh `
  --outline-prior-strength weak
```

Recommended validation order:

1. first confirm the command completes successfully
2. inspect the generated `*_asr_raw.txt`
3. inspect the generated `*_dialogue_auto.txt`
4. inspect the generated `*_dialogue_auto_full.md`
5. inspect the generated organizer payload `*_dialogue_auto_segments.json`
6. inspect the generated `*_transcript_review_packet.md`
7. run `python cli.py doctor`

If VRAM is limited, you can lower model size before changing anything else.

## 9. Suggested GPU Starting Configurations

These are operational starting points, not hard rules:

### Conservative first-pass GPU validation

```powershell
--asr-model-size small
--asr-device cuda
--asr-compute-type float16
--asr-language zh
--outline-prior-strength weak
```

### If VRAM is tight

```powershell
--asr-model-size small
--asr-device cuda
--asr-compute-type int8
--asr-language zh
--outline-prior-strength weak
```

### If the GPU is strong and the single-file check already passed

Try a larger model while keeping the rest unchanged.

The key rule is:

- change one variable at a time
- always validate on one short file before scaling up

## 10. Batch Transcription with PowerShell

GTCoder does not currently provide a dedicated batch-transcription subcommand, so the practical way to batch process audio is to loop over files in PowerShell and call the existing CLI once per file.

If you want a ready-to-run wrapper, use:

- [../scripts/batch-transcribe.ps1](../scripts/batch-transcribe.ps1)

Useful optional flags:

- `-DryRun` to print commands without executing them
- `-SkipExisting` to skip interview IDs that already have a generated dialogue file
- `-ContinueOnError` to record failures and keep processing the remaining files
- `-FailureLogPath` to save the failure list as JSON for later review
- `-SuccessLogPath` to save successful interview outputs as JSON for later review
- `-FilePattern` to limit which audio files are included in the batch
- `-StartIndex` and `-InterviewPrefix` to resume or separate batches cleanly

Example batch script for `.m4a` files:

```powershell
$audioDir = "D:\interviews"
$outline = "D:\path\to\outline.docx"
$files = Get-ChildItem $audioDir -Filter *.m4a | Sort-Object Name

$counter = 1
foreach ($file in $files) {
    $interviewId = ("study_{0:D3}" -f $counter)

    python cli.py ingest-outline --interview-id $interviewId --input $outline

    python cli.py ingest-transcript `
      --interview-id $interviewId `
      --input $file.FullName `
      --input-type audio `
      --asr-model-size small `
      --asr-device cuda `
      --asr-compute-type float16 `
      --asr-language zh

    $counter++
}
```

This creates one workspace per interview ID and preserves the current project workflow.

If you do **not** want to attach the same outline to every file, remove the `ingest-outline` line and attach outlines only where appropriate.

Preview a batch without running it:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\batch-transcribe.ps1 `
  -AudioDir "D:\interviews" `
  -OutlinePath "D:\path\to\outline.docx" `
  -OutlinePriorStrength "weak" `
  -DryRun
```

Continue through bad files but still fail the overall script at the end if any file failed:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\batch-transcribe.ps1 `
  -AudioDir "D:\interviews" `
  -OutlinePath "D:\path\to\outline.docx" `
  -OutlinePriorStrength "weak" `
  -ContinueOnError
```

Write failures to a log file for the next morning:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\batch-transcribe.ps1 `
  -AudioDir "D:\interviews" `
  -OutlinePath "D:\path\to\outline.docx" `
  -OutlinePriorStrength "weak" `
  -ContinueOnError `
  -FailureLogPath ".\exports\batch-failures.json"
```

Write both failure and success summaries for overnight runs:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\batch-transcribe.ps1 `
  -AudioDir "D:\interviews" `
  -OutlinePath "D:\path\to\outline.docx" `
  -OutlinePriorStrength "weak" `
  -SkipExisting `
  -ContinueOnError `
  -FailureLogPath ".\exports\batch-failures.json" `
  -SuccessLogPath ".\exports\batch-success.json"
```

Resume a later batch from a higher interview index:

```powershell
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
```

Run only one file type:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\batch-transcribe.ps1 `
  -AudioDir "D:\interviews" `
  -OutlinePath "D:\path\to\outline.docx" `
  -OutlinePriorStrength "weak" `
  -FilePattern "*.mp3"
```

## 11. After Transcription

Once a file has been transcribed:

1. review `*_dialogue_auto.txt`
2. review `*_dialogue_auto_full.md` for the complete machine-organized view
3. review `*_transcript_review_packet.md` for risk-flagged role/ASR checks
4. manually create and confirm the human transcript
5. continue the normal pipeline

Example:

```powershell
python cli.py confirm-transcript --interview-id study_001 --human-file "D:\path\to\study_001_dialogue_human.txt"
python cli.py generate-open --interview-id study_001
python cli.py prepare-open-review --interview-id study_001
```

## 12. Useful Checks

```powershell
python cli.py status
python cli.py doctor
python cli.py refresh-wiki
python cli.py project-report
```

Use these after a batch run to confirm:

- indexes are updated
- transcripts are visible to the project
- there are no missing critical metadata fields

For a condensed day-one validation flow, see:

- [gpu-first-day-checklist.md](gpu-first-day-checklist.md)

## 13. Troubleshooting

### `Could not import faster_whisper`

Likely causes:

- `pip install -e .[audio]` was not run
- the virtual environment is not activated
- the package import works but the NVIDIA runtime is not correctly installed

Check:

```powershell
python -c "from faster_whisper import WhisperModel; print('ok')"
```

### GPU not used

Check:

- you passed `--asr-device cuda`
- CUDA runtime is installed correctly
- the current environment can see the GPU

Useful check:

```powershell
nvidia-smi
```

### Single-file run works but batch run fails later

Usually this means:

- one file is malformed
- VRAM is too tight for the selected model
- the GPU configuration is too aggressive for long files

Reduce risk by:

- using `small` first
- keeping `float16` or `int8`
- validating the failed file alone

## 14. Portability Rules

On the new machine:

- keep `data/inputs/`, `data/indexes/`, and `data/workspace/` local
- do not commit interview audio into git
- do not treat generated state as portable source code
- use the repository only for code, standards, tests, and bundled seed examples

## 15. Current Limits

- there is still no dedicated batch-job dashboard
- human confirmation remains required before downstream coding is trusted
- outline guidance is assistive only and must not overwrite the real interview content

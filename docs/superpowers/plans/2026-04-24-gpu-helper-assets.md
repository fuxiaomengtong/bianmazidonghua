# GPU Helper Assets Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a reusable PowerShell batch transcription wrapper and a one-page first-day GPU validation checklist for fresh-machine setup.

**Architecture:** Keep all behavior as a thin wrapper around the existing CLI. Add one PowerShell script under `scripts/` for repeated `ingest-outline` and `ingest-transcript` calls, plus one concise operational checklist under `docs/`, then link both from the existing documentation.

**Tech Stack:** PowerShell, Markdown, existing Python CLI

---

### Task 1: Add the batch transcription wrapper

**Files:**
- Create: `scripts/batch-transcribe.ps1`

- [ ] **Step 1: Add a thin PowerShell wrapper around the existing CLI**

```powershell
param(
    [Parameter(Mandatory = $true)]
    [string]$AudioDir,

    [string]$OutlinePath = "",
    [string]$InterviewPrefix = "study",
    [string]$FilePattern = "*.m4a",
    [string]$PythonExe = "python",
    [string]$ModelSize = "small",
    [string]$Device = "cuda",
    [string]$ComputeType = "float16",
    [string]$Language = "zh",
    [int]$StartIndex = 1,
    [switch]$SkipOutline
)
```

- [ ] **Step 2: Make the script validate required inputs and locate the repo root**

```powershell
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path -LiteralPath $AudioDir)) {
    throw "Audio directory not found: $AudioDir"
}
if (-not $SkipOutline -and [string]::IsNullOrWhiteSpace($OutlinePath)) {
    throw "OutlinePath is required unless -SkipOutline is used."
}
```

- [ ] **Step 3: Loop over audio files in stable order and call the existing CLI**

```powershell
$files = Get-ChildItem -LiteralPath $AudioDir -Filter $FilePattern -File | Sort-Object Name
$counter = $StartIndex

foreach ($file in $files) {
    $interviewId = "{0}_{1:D3}" -f $InterviewPrefix, $counter

    if (-not $SkipOutline) {
        & $PythonExe "cli.py" "ingest-outline" "--interview-id" $interviewId "--input" $OutlinePath
    }

    & $PythonExe "cli.py" "ingest-transcript" `
        "--interview-id" $interviewId `
        "--input" $file.FullName `
        "--input-type" "audio" `
        "--asr-model-size" $ModelSize `
        "--asr-device" $Device `
        "--asr-compute-type" $ComputeType `
        "--asr-language" $Language

    $counter++
}
```

- [ ] **Step 4: Print completion guidance**

```powershell
Write-Host "Batch transcription finished."
Write-Host "Next checks:"
Write-Host "  python cli.py status"
Write-Host "  python cli.py doctor"
```

### Task 2: Add the one-page GPU first-day checklist

**Files:**
- Create: `docs/gpu-first-day-checklist.md`

- [ ] **Step 1: Write a concise checklist for first-day validation**

Include:

- `nvidia-smi`
- venv creation and activation
- `pip install -e .[audio]`
- `python -c "from faster_whisper import WhisperModel ..."`
- one short-file `ingest-transcript` GPU run
- `python cli.py doctor`
- `python cli.py status`

- [ ] **Step 2: Keep the checklist short and operational**

Use direct commands, expected outcomes, and a short “if this fails” section. Avoid duplicating the long deployment guide.

### Task 3: Link the new helper assets from existing docs

**Files:**
- Modify: `README.md`
- Modify: `docs/windows-gpu-deployment.md`

- [ ] **Step 1: Add links to the new checklist and script**

Add short references such as:

```markdown
- `scripts/batch-transcribe.ps1`
- `docs/gpu-first-day-checklist.md`
```

- [ ] **Step 2: Keep doc changes minimal**

Do not rewrite the large docs. Add one small section or bullets where a new user would naturally look.

### Task 4: Verify and finish

**Files:**
- Verify only

- [ ] **Step 1: Check for formatting issues**

Run:

```powershell
git diff --check
```

Expected: no patch formatting errors

- [ ] **Step 2: Verify the repo status**

Run:

```powershell
git status --short
```

Expected: only the new script, checklist, plan file, and doc updates appear before commit

- [ ] **Step 3: Commit**

```powershell
git add scripts/batch-transcribe.ps1 docs/gpu-first-day-checklist.md docs/windows-gpu-deployment.md README.md docs/superpowers/plans/2026-04-24-gpu-helper-assets.md
git commit -m "docs: add gpu checklist and batch transcription helper"
```

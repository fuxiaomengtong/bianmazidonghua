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
    [ValidateSet("off", "weak", "medium")]
    [string]$OutlinePriorStrength = "weak",
    [int]$StartIndex = 1,
    [switch]$SkipOutline,
    [switch]$SkipExisting,
    [switch]$DryRun,
    [switch]$ContinueOnError,
    [string]$FailureLogPath = "",
    [string]$SuccessLogPath = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path -LiteralPath $AudioDir)) {
    throw "Audio directory not found: $AudioDir"
}

if (-not $SkipOutline -and [string]::IsNullOrWhiteSpace($OutlinePath)) {
    throw "OutlinePath is required unless -SkipOutline is used."
}

if (-not $SkipOutline -and -not (Test-Path -LiteralPath $OutlinePath)) {
    throw "Outline file not found: $OutlinePath"
}

$files = Get-ChildItem -LiteralPath $AudioDir -Filter $FilePattern -File | Sort-Object Name
if (-not $files) {
    throw "No audio files matched pattern '$FilePattern' under $AudioDir"
}

$resolvedFailureLogPath = ""
if (-not [string]::IsNullOrWhiteSpace($FailureLogPath)) {
    $resolvedFailureLogPath = $FailureLogPath
    if (-not [System.IO.Path]::IsPathRooted($resolvedFailureLogPath)) {
        $resolvedFailureLogPath = Join-Path $repoRoot $resolvedFailureLogPath
    }
}

$resolvedSuccessLogPath = ""
if (-not [string]::IsNullOrWhiteSpace($SuccessLogPath)) {
    $resolvedSuccessLogPath = $SuccessLogPath
    if (-not [System.IO.Path]::IsPathRooted($resolvedSuccessLogPath)) {
        $resolvedSuccessLogPath = Join-Path $repoRoot $resolvedSuccessLogPath
    }
}

Push-Location $repoRoot
try {
    $counter = $StartIndex
    $failedItems = @()
    $successfulItems = @()
    foreach ($file in $files) {
        $interviewId = "{0}_{1:D3}" -f $InterviewPrefix, $counter
        $interviewDir = Join-Path $repoRoot ("data\workspace\" + $interviewId)
        $existingDialogue = Join-Path $interviewDir ($interviewId + "_dialogue_auto.txt")
        Write-Host ""
        Write-Host "=== [$interviewId] $($file.Name) ===" -ForegroundColor Cyan

        if ($SkipExisting -and (Test-Path -LiteralPath $existingDialogue)) {
            Write-Host "Skipping existing interview: $interviewId" -ForegroundColor Yellow
            Write-Host "  Found: $existingDialogue"
            $counter++
            continue
        }

        $outlineCommand = @(
            $PythonExe, "cli.py", "ingest-outline",
            "--interview-id", $interviewId,
            "--input", $OutlinePath
        )

        $transcriptCommand = @(
            $PythonExe, "cli.py", "ingest-transcript",
            "--interview-id", $interviewId,
            "--input", $file.FullName,
            "--input-type", "audio",
            "--asr-model-size", $ModelSize,
            "--asr-device", $Device,
            "--asr-compute-type", $ComputeType,
            "--asr-language", $Language,
            "--outline-prior-strength", $OutlinePriorStrength
        )

        if ($DryRun) {
            if (-not $SkipOutline) {
                Write-Host ("DRY RUN > " + ($outlineCommand -join " ")) -ForegroundColor DarkCyan
            }
            Write-Host ("DRY RUN > " + ($transcriptCommand -join " ")) -ForegroundColor DarkCyan
            $counter++
            continue
        }

        try {
            if (-not $SkipOutline) {
                & $PythonExe "cli.py" "ingest-outline" "--interview-id" $interviewId "--input" $OutlinePath
                if ($LASTEXITCODE -ne 0) {
                    throw "ingest-outline failed for $interviewId"
                }
            }

            & $PythonExe "cli.py" "ingest-transcript" `
                "--interview-id" $interviewId `
                "--input" $file.FullName `
                "--input-type" "audio" `
                "--asr-model-size" $ModelSize `
                "--asr-device" $Device `
                "--asr-compute-type" $ComputeType `
                "--asr-language" $Language `
                "--outline-prior-strength" $OutlinePriorStrength

            if ($LASTEXITCODE -ne 0) {
                throw "ingest-transcript failed for $interviewId"
            }
        }
        catch {
            if (-not $ContinueOnError) {
                throw
            }

            $failedItems += [pscustomobject]@{
                interview_id = $interviewId
                file = $file.FullName
                error = $_.Exception.Message
            }
            Write-Host "Continuing after failure: $interviewId" -ForegroundColor Yellow
            Write-Host ("  " + $_.Exception.Message)
            $counter++
            continue
        }

        $dialogueOutputPath = Join-Path $interviewDir ($interviewId + "_dialogue_auto.txt")
        $counter++
        $successfulItems += [pscustomobject]@{
            interview_id = $interviewId
            file = $file.FullName
            output_path = $dialogueOutputPath
        }
    }
}
finally {
    Pop-Location
}

Write-Host ""
if ($DryRun) {
    Write-Host "Batch dry run finished." -ForegroundColor Green
}
else {
    Write-Host "Batch transcription finished." -ForegroundColor Green
}

if ($failedItems.Count -gt 0) {
    Write-Host ""
    Write-Host "Failed items:" -ForegroundColor Yellow
    foreach ($failed in $failedItems) {
        Write-Host ("  - " + $failed.interview_id + " :: " + $failed.error)
        Write-Host ("    " + $failed.file)
    }

    if ($resolvedFailureLogPath) {
        $failureLogDir = Split-Path -Parent $resolvedFailureLogPath
        if ($failureLogDir) {
            New-Item -ItemType Directory -Force -Path $failureLogDir | Out-Null
        }
        ConvertTo-Json -InputObject @($failedItems) -Depth 4 | Set-Content -LiteralPath $resolvedFailureLogPath -Encoding UTF8
        Write-Host ("Failure log written to: " + $resolvedFailureLogPath) -ForegroundColor Yellow
    }
}

if ($resolvedSuccessLogPath -and -not $DryRun) {
    $successLogDir = Split-Path -Parent $resolvedSuccessLogPath
    if ($successLogDir) {
        New-Item -ItemType Directory -Force -Path $successLogDir | Out-Null
    }
    if ($successfulItems.Count -eq 0) {
        "[]" | Set-Content -LiteralPath $resolvedSuccessLogPath -Encoding UTF8
    }
    else {
        ConvertTo-Json -InputObject @($successfulItems) -Depth 4 | Set-Content -LiteralPath $resolvedSuccessLogPath -Encoding UTF8
    }
    Write-Host ("Success log written to: " + $resolvedSuccessLogPath) -ForegroundColor Green
}

Write-Host "Next checks:"
Write-Host "  python cli.py status"
Write-Host "  python cli.py doctor"

if ($failedItems.Count -gt 0) {
    exit 1
}

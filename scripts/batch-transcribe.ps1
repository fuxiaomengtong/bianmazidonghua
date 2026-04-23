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

Push-Location $repoRoot
try {
    $counter = $StartIndex
    foreach ($file in $files) {
        $interviewId = "{0}_{1:D3}" -f $InterviewPrefix, $counter
        Write-Host ""
        Write-Host "=== [$interviewId] $($file.Name) ===" -ForegroundColor Cyan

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
            "--asr-language" $Language

        if ($LASTEXITCODE -ne 0) {
            throw "ingest-transcript failed for $interviewId"
        }

        $counter++
    }
}
finally {
    Pop-Location
}

Write-Host ""
Write-Host "Batch transcription finished." -ForegroundColor Green
Write-Host "Next checks:"
Write-Host "  python cli.py status"
Write-Host "  python cli.py doctor"

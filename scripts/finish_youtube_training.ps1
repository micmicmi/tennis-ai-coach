param([Parameter(Mandatory=$true)][int]$TrainingPid)

$projectRoot = Split-Path -Parent $PSScriptRoot
$runDir = Join-Path $projectRoot 'outputs\youtube_local_rfdetr_round2'
$checkpoint = Join-Path $runDir 'checkpoint_best_total.pth'
$logPath = Join-Path $runDir 'comparison.log'
$statusPath = Join-Path $runDir 'comparison_status.txt'

Wait-Process -Id $TrainingPid -ErrorAction SilentlyContinue
if (-not (Test-Path -LiteralPath $checkpoint)) {
    'Training stopped without a final checkpoint; comparison was not started.' |
        Set-Content -LiteralPath $statusPath -Encoding UTF8
    exit 1
}
$env:HF_HUB_OFFLINE = '1'
$env:DO_NOT_TRACK = '1'
$python = Join-Path $projectRoot '.venv-rfdetr-train\Scripts\python.exe'
$compare = Join-Path $projectRoot 'scripts\compare_youtube_local.py'
& $python $compare *> $logPath
if ($LASTEXITCODE -eq 0) {
    'Comparison completed; see validation_comparison.json.' |
        Set-Content -LiteralPath $statusPath -Encoding UTF8
} else {
    "Comparison failed with exit code $LASTEXITCODE; see comparison.log." |
        Set-Content -LiteralPath $statusPath -Encoding UTF8
}

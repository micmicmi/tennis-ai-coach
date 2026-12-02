param([Parameter(Mandatory=$true)][int]$TrainingPid)

$projectRoot = Split-Path -Parent $PSScriptRoot
Wait-Process -Id $TrainingPid -ErrorAction SilentlyContinue
$env:HF_HUB_OFFLINE = '1'
$env:DO_NOT_TRACK = '1'
$python = Join-Path $projectRoot '.venv-rfdetr-train\Scripts\python.exe'
$evaluator = Join-Path $projectRoot 'scripts\evaluate_youtube_ablation_session05.py'
$log = Join-Path $projectRoot 'outputs\youtube_ablation_v1.evaluation.log'
$status = Join-Path $projectRoot 'outputs\youtube_ablation_v1.evaluation.status.txt'
& $python -u $evaluator *> $log
if ($LASTEXITCODE -eq 0) {
    'Session05 evaluation completed; see session05_evaluation/summary.json.' |
        Set-Content -LiteralPath $status -Encoding UTF8
} else {
    "Session05 evaluation failed with exit code $LASTEXITCODE; see evaluation log." |
        Set-Content -LiteralPath $status -Encoding UTF8
}

$ErrorActionPreference = 'Stop'

Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
& .\.venv\Scripts\nvc.exe mysql-worker --poll-seconds 15 --batch-size 10
exit $LASTEXITCODE

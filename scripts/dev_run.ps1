$ErrorActionPreference = 'Stop'

# Prefer virtualenv Python if present
$py = $null
if (Test-Path ".venv/Scripts/python.exe") { $py = ".venv/Scripts/python.exe" }
elseif (Test-Path "venv/Scripts/python.exe") { $py = "venv/Scripts/python.exe" }
else { $py = "python" }

$env:PYTHONPATH = "src"
& $py -m nhcc_bot.app @args

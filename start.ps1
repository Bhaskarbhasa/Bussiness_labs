$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    throw "Python environment not found. Follow the setup steps in README.md first."
}

function Start-ServiceWindow($title, $command) {
    Start-Process powershell -ArgumentList @("-NoExit", "-Command", "Set-Location '$root'; `$Host.UI.RawUI.WindowTitle='$title'; $command")
}

Start-ServiceWindow "Knowledge Brain :8000" "& '$python' -m uvicorn task1.app.main:app --host 127.0.0.1 --port 8000 --env-file '$root\.env'"
Start-ServiceWindow "Inbox Agent :8001" "Set-Location '$root\task2'; npm run dev"
Start-ServiceWindow "Scope Agent :8002" "& '$python' -m uvicorn task3.app.main:app --host 127.0.0.1 --port 8002 --env-file '$root\.env'"

Write-Host "Started local services. Open http://localhost:8000 after dependencies are installed."

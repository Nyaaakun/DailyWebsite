param([switch]$Rebuild, [int]$Port = 8000)

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$backend = Join-Path $root 'backend'
$frontend = Join-Path $root 'frontend'
$python = Join-Path $backend '.venv\Scripts\python.exe'

if (-not (Test-Path $python)) {
    Write-Host 'Creating Python venv...'
    python -m venv (Join-Path $backend '.venv')
    & $python -m pip install -q -r (Join-Path $backend 'requirements.txt')
}

if ($Rebuild -or -not (Test-Path (Join-Path $frontend 'dist\index.html'))) {
    Write-Host 'Building frontend...'
    Push-Location $frontend
    if (-not (Test-Path 'node_modules')) { npm install }
    npm run build
    Pop-Location
}

$ips = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } |
    Select-Object -ExpandProperty IPAddress
Write-Host "`nOpen on this PC:   http://localhost:$Port"
foreach ($ip in $ips) { Write-Host "Open on phone:     http://${ip}:$Port" }
Write-Host ''

Push-Location $backend
& $python -m uvicorn app.main:app --host 0.0.0.0 --port $Port
Pop-Location

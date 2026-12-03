$ErrorActionPreference = "Stop"
$AppRoot = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $AppRoot "backend\server.py"
$LogDir = Join-Path $env:LOCALAPPDATA "CarsonAI\logs"
$LogFile = Join-Path $LogDir "server.log"
$Url = "http://127.0.0.1:8000"
Add-Type -AssemblyName PresentationFramework
function Show-Problem([string]$Message) { [System.Windows.MessageBox]::Show($Message, "CarsonAI", "OK", "Warning") | Out-Null }
if (-not (Test-Path $Backend)) { Show-Problem "CarsonAI backend files are missing. Try reinstalling."; exit 1 }
$Python = Get-Command py -ErrorAction SilentlyContinue
if (-not $Python) { $Python = Get-Command python -ErrorAction SilentlyContinue }
if (-not $Python) {
    Show-Problem "Python 3.10 or newer is required. Install it from https://www.python.org/downloads/ and relaunch CarsonAI."
    Start-Process "https://www.python.org/downloads/"
    exit 1
}
try { Invoke-RestMethod "$Url/api/health" -TimeoutSec 2 | Out-Null; Start-Process $Url; exit 0 } catch { }
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$PythonArgs = if ($Python.Name -eq "py.exe") { @("-3", $Backend) } else { @($Backend) }
Start-Process -FilePath $Python.Source -ArgumentList $PythonArgs -WorkingDirectory $AppRoot -WindowStyle Hidden -RedirectStandardOutput $LogFile -RedirectStandardError ($LogFile + ".err")
$Ready = $false
for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Milliseconds 500
    try { Invoke-RestMethod "$Url/api/health" -TimeoutSec 2 | Out-Null; $Ready = $true; break } catch { }
}
if (-not $Ready) {
    Show-Problem ("CarsonAI's local server did not start. Check logs: " + $LogFile + ". Make sure Python 3.10+ is installed.")
    exit 1
}
try { Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 2 | Out-Null }
catch {
    Show-Problem "CarsonAI is running in Demo mode because Ollama is not responding. Install Ollama from https://ollama.com/download, then relaunch."
    Start-Process "https://ollama.com/download"
}
Start-Process $Url

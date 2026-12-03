$ErrorActionPreference = "Stop"
$AppRoot = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $AppRoot "backend\server.py"
$LogDir = Join-Path $env:LOCALAPPDATA "CarsonAI\logs"
$LogFile = Join-Path $LogDir "server.log"
$Url = "http://127.0.0.1:8000"

Add-Type -AssemblyName PresentationFramework
function Show-Problem([string]$Message) {
    [System.Windows.MessageBox]::Show($Message, "CarsonAI", "OK", "Warning") | Out-Null
}

function Test-PythonExecutable([string]$Executable) {
    if (-not (Test-Path -LiteralPath $Executable -PathType Leaf)) { return $false }
    try {
        $Probe = & $Executable -c "import sys, encodings; print('%d.%d' % sys.version_info[:2])" 2>$null
        if ($LASTEXITCODE -ne 0 -or -not $Probe) { return $false }
        $VersionText = ($Probe | Select-Object -Last 1).ToString().Trim()
        $Version = [version]$VersionText
        return ($Version -ge [version]"3.10")
    }
    catch {
        return $false
    }
}

if (-not (Test-Path -LiteralPath $Backend -PathType Leaf)) {
    Show-Problem "CarsonAI backend files are missing. Try reinstalling."
    exit 1
}

# Prefer python.exe from PATH. Do not blindly use "py -3": its default
# interpreter may be broken or may not be the Python installation we want.
$PythonExecutable = $null
$PythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
if ($PythonCommand -and $PythonCommand.CommandType -eq "Application") {
    if (Test-PythonExecutable $PythonCommand.Source) {
        $PythonExecutable = $PythonCommand.Source
    }
}

# If python.exe is unavailable or unusable, inspect interpreters registered
# with the Python Launcher and validate each executable directly.
if (-not $PythonExecutable) {
    $PyCommand = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($PyCommand -and $PyCommand.CommandType -eq "Application") {
        try {
            $RegisteredInterpreters = & $PyCommand.Source -0p 2>$null
            foreach ($Line in $RegisteredInterpreters) {
                if ($Line -match '^\s*-\S+\s+\*?\s+(.+?\.exe)\s*$') {
                    $Candidate = $Matches[1].Trim()
                    if (Test-PythonExecutable $Candidate) {
                        $PythonExecutable = $Candidate
                        break
                    }
                }
            }
        }
        catch { }
    }
}

if (-not $PythonExecutable) {
    Show-Problem "A working Python 3.10 or newer installation was not found. Install or repair Python, then relaunch CarsonAI."
    Start-Process "https://www.python.org/downloads/"
    exit 1
}

try {
    Invoke-RestMethod "$Url/api/health" -TimeoutSec 2 | Out-Null
    Start-Process $Url
    exit 0
}
catch { }

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$BackendArgument = '"' + $Backend + '"'
Start-Process -FilePath $PythonExecutable -ArgumentList $BackendArgument -WorkingDirectory $AppRoot -WindowStyle Hidden -RedirectStandardOutput $LogFile -RedirectStandardError ($LogFile + ".err")

$Ready = $false
for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Milliseconds 500
    try {
        Invoke-RestMethod "$Url/api/health" -TimeoutSec 2 | Out-Null
        $Ready = $true
        break
    }
    catch { }
}

if (-not $Ready) {
    Show-Problem ("CarsonAI's local server did not start. Check logs: " + $LogFile + ".")
    exit 1
}

try {
    Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 2 | Out-Null
}
catch {
    Show-Problem "CarsonAI is running in Demo mode because Ollama is not responding. Install Ollama from https://ollama.com/download, then relaunch."
    Start-Process "https://ollama.com/download"
}

Start-Process $Url

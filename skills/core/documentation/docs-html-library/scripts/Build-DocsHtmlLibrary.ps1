#Requires -Version 7
<#
.SYNOPSIS
    Render a Markdown doc folder into a browsable static HTML library.

.DESCRIPTION
    Mirrors -Source into -Destination: every .md becomes an .html page, every folder gets an
    index.html (its README, or a listing when it has none), and a sidebar tree with search ties it
    together. Opens straight from disk (file://), no server. The Markdown stays the source of truth;
    rerun this (or schedule it) after editing docs. Pages for deleted docs are removed on each run.

    The Python packages (requirements.txt) go in a venv outside the skill folder, so reinstalling
    the skill doesn't wipe them: -VenvPath, default %LOCALAPPDATA%\docs-html-library\.venv
    (~/.cache/docs-html-library/.venv off Windows). Created on the first run.

    Prints one line a scheduler can key off: "RUN SUMMARY: ... N issue(s) ...". Exits non-zero on failure.

.EXAMPLE
    ./Build-DocsHtmlLibrary.ps1 -Source D:\Docs\Notes -Destination D:\Docs\Notes-HTML -Open
.EXAMPLE
    ./Build-DocsHtmlLibrary.ps1 -Source ~/notes -Destination ~/notes-html -Title 'Team notes' -Clean
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Source,
    [Parameter(Mandatory)][string]$Destination,
    [string]$Title,
    [string]$VenvPath,
    [switch]$Clean,
    [switch]$Open
)
$ErrorActionPreference = 'Stop'

if (-not $VenvPath) {
    $base = $env:LOCALAPPDATA ? $env:LOCALAPPDATA : (Join-Path $HOME '.cache')
    $VenvPath = Join-Path $base 'docs-html-library/.venv'
}
$python = $IsWindows ? (Join-Path $VenvPath 'Scripts/python.exe') : (Join-Path $VenvPath 'bin/python')
if (-not (Test-Path $python)) {
    # On Windows, python3 is often the Microsoft Store stub; the py launcher or python is the real one.
    $names = $IsWindows ? @('py', 'python') : @('python3', 'python')
    $sysPython = (Get-Command $names -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
    if (-not $sysPython) { throw 'Python 3.10+ not found on PATH.' }
    Write-Verbose "Creating venv at $VenvPath"
    & $sysPython -m venv $VenvPath
    if ($LASTEXITCODE) { throw "venv creation failed ($LASTEXITCODE)" }
    & $python -m pip install --quiet --disable-pip-version-check -r (Join-Path $PSScriptRoot 'requirements.txt')
    if ($LASTEXITCODE) { throw "pip install failed ($LASTEXITCODE)" }
}

$env:PYTHONUTF8 = '1'   # this process only: non-ASCII doc paths must not crash a scheduled run
$pyArgs = @((Join-Path $PSScriptRoot 'build_library.py'), '--src', $Source, '--out', $Destination)
if ($Title) { $pyArgs += @('--title', $Title) }
if ($Clean) { $pyArgs += '--clean' }
& $python @pyArgs
if ($LASTEXITCODE) { throw "build_library.py failed ($LASTEXITCODE)" }

if ($Open) { Start-Process (Join-Path $Destination 'index.html') }

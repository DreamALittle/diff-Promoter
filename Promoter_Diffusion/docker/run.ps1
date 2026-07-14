param(
    [string]$Command,
    [string]$Image = "prodiff-ontology:latest",
    [switch]$Build,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Args
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$Dockerfile = Join-Path $ScriptDir "Dockerfile"

function Show-Usage {
    Write-Host "Usage:"
    Write-Host "  .\docker\run.ps1 -Build"
    Write-Host "  .\docker\run.ps1 [generate <enzyme_name> [num_samples]]"
    Write-Host "  .\docker\run.ps1 [class <class_id> [num_samples]]"
    Write-Host "  .\docker\run.ps1 [score [input_file]]"
    Write-Host ""
    Write-Host "Examples:"
    Write-Host "  .\docker\run.ps1 -Build"
    Write-Host "  .\docker\run.ps1 generate MIOX 20"
    Write-Host "  .\docker\run.ps1 class 2 10"
    Write-Host "  .\docker\run.ps1 score generated_MIOX_20.txt"
}

if ($Command -in @("help", "-h", "--help")) {
    Show-Usage
    exit 0
}

if ($Build) {
    docker build -f $Dockerfile -t $Image $ProjectRoot
    if (-not $Command) {
        exit 0
    }
}

$runArgs = @(
    "run",
    "--rm",
    "-it",
    "-v", "${ProjectRoot}:/app",
    "-w", "/app",
    $Image,
    "python",
    "main.py"
)

if ($Command) {
    $runArgs += $Command
    $runArgs += $Args
}

docker @runArgs

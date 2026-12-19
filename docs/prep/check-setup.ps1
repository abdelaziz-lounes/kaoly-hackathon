# Kaoly Hackathon - laptop readiness check (Windows PowerShell 5.1+)
# Run: powershell -ExecutionPolicy Bypass -File .\check-setup.ps1
# It only reads: it installs nothing and prints no secret.

$script:missing = 0

function Write-Line($status, $name, $detail) {
    $color = 'Green'
    if ($status -eq 'MISSING') { $color = 'Red'; $script:missing++ }
    elseif ($status -eq 'OPTIONAL') { $color = 'Yellow' }
    Write-Host ('{0,-9}' -f $status) -ForegroundColor $color -NoNewline
    Write-Host (' {0,-22} {1}' -f $name, $detail)
}

function Test-Tool($name, $command, $versionArgs, $fix, $required) {
    $cmd = Get-Command $command -ErrorAction SilentlyContinue
    if ($null -ne $cmd) {
        $version = ''
        try { $version = (& $command @versionArgs 2>$null | Select-Object -First 1) } catch {}
        Write-Line 'OK' $name "$version"
        return $true
    }
    if ($required) { Write-Line 'MISSING' $name "-> $fix" } else { Write-Line 'OPTIONAL' $name "not installed -> $fix" }
    return $false
}

Write-Host ''
Write-Host '== Tools ==' -ForegroundColor Cyan
Test-Tool 'Node.js' 'node' @('-v') 'https://nodejs.org (LTS)' $true | Out-Null
Test-Tool 'npm' 'npm' @('-v') 'comes with Node.js' $true | Out-Null
Test-Tool 'git' 'git' @('--version') 'https://git-scm.com' $true | Out-Null
$hasGh = Test-Tool 'GitHub CLI' 'gh' @('--version') 'winget install GitHub.cli' $true
Test-Tool 'Python' 'python' @('--version') 'winget install Python.Python.3.12' $true | Out-Null
Test-Tool 'uv (Python envs)' 'uv' @('--version') 'winget install astral-sh.uv' $false | Out-Null
Test-Tool 'Docker' 'docker' @('--version') 'only if you deploy a container' $false | Out-Null
Test-Tool 'VS Code' 'code' @('--version') 'winget install Microsoft.VisualStudioCode' $false | Out-Null
Test-Tool 'Claude Code' 'claude' @('--version') 'https://claude.com/claude-code' $false | Out-Null

Write-Host ''
Write-Host '== Accounts ==' -ForegroundColor Cyan
if ($hasGh) {
    gh auth status *> $null
    if ($LASTEXITCODE -eq 0) { Write-Line 'OK' 'GitHub login' 'gh auth status passed' }
    else { Write-Line 'MISSING' 'GitHub login' '-> gh auth login' }
}

$hasVercel = Test-Tool 'Vercel CLI' 'vercel' @('--version') 'npm i -g vercel' $false
if ($hasVercel) {
    $who = (vercel whoami 2>$null | Select-Object -Last 1)
    if ($LASTEXITCODE -eq 0 -and $who) { Write-Line 'OK' 'Vercel login' "$who" }
    else { Write-Line 'MISSING' 'Vercel login' '-> vercel login' }
}
$hasRailway = Test-Tool 'Railway CLI' 'railway' @('--version') 'npm i -g @railway/cli' $false
if ($hasRailway) {
    railway whoami *> $null
    if ($LASTEXITCODE -eq 0) { Write-Line 'OK' 'Railway login' 'railway whoami passed' }
    else { Write-Line 'MISSING' 'Railway login' '-> railway login' }
}
if (-not $hasVercel -and -not $hasRailway) {
    Write-Line 'MISSING' 'Hosting' '-> at least one host is required (localhost-only = disqualified): npm i -g vercel'
}

Write-Host ''
Write-Host '== AI keys in this shell (presence only, values never printed) ==' -ForegroundColor Cyan
$keyNames = @('ANTHROPIC_API_KEY', 'OPENAI_API_KEY', 'GOOGLE_API_KEY', 'MISTRAL_API_KEY')
$anyKey = $false
foreach ($k in $keyNames) {
    $v = [Environment]::GetEnvironmentVariable($k)
    if ($v) { Write-Line 'OK' $k 'set'; $anyKey = $true }
}
if (-not $anyKey) {
    Write-Line 'OPTIONAL' 'AI API key' 'none in the environment. Fine if it lives in the project .env: just have one ready, with credit and a spend limit.'
}

Write-Host ''
Write-Host '== Network ==' -ForegroundColor Cyan
foreach ($h in @('github.com', 'api.anthropic.com', 'vercel.com')) {
    try {
        $r = Invoke-WebRequest -Uri "https://$h" -Method Head -UseBasicParsing -TimeoutSec 8 -ErrorAction Stop
        Write-Line 'OK' $h "HTTP $($r.StatusCode)"
    } catch {
        if ($_.Exception.Response) { Write-Line 'OK' $h 'reachable' }
        else { Write-Line 'MISSING' $h "unreachable: $($_.Exception.Message)" }
    }
}

Write-Host ''
if ($script:missing -eq 0) { Write-Host 'All required items are OK.' -ForegroundColor Green }
else { Write-Host "$($script:missing) item(s) to fix (red lines above)." -ForegroundColor Red }

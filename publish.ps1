# Publish a freshly extracted, verified source package to the author's account.
# Creates a public repository only when explicitly run by the user.
$ErrorActionPreference = 'Stop'
function Check-Exit($step) { if ($LASTEXITCODE -ne 0) { throw "$step failed (exit $LASTEXITCODE)." } }
Push-Location $PSScriptRoot
try {
    if (!(Get-Command gh -ErrorAction SilentlyContinue)) { throw 'Install GitHub CLI (gh) and run gh auth login first.' }
    if (!(Get-Command git -ErrorAction SilentlyContinue)) { throw 'Install Git first.' }
    $account = (gh api user --jq '.login' | Out-String).Trim()
    Check-Exit 'GitHub authentication'
    if ($account -ne 'wind127') { throw "Expected GitHub account wind127, found $account." }
    if (Test-Path .git) { throw 'Use a fresh extracted package (not an existing Git repository).' }
    $files = @()
    foreach ($line in Get-Content SHA256SUMS.txt) {
        if ($line -notmatch '^([0-9a-f]{64})  (.+)$') { throw 'Invalid checksum list.' }
        $expected = $Matches[1]; $path = $Matches[2]
        if ($path -match '(^/|\.\.|:|\\)' -or !(Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing or unsafe file: $path" }
        $actual = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLower()
        if ($actual -ne $expected) { throw "Checksum mismatch: $path" }
        $files += $path
    }
    $files += 'SHA256SUMS.txt'
    Write-Host 'Publishing only checksum-listed files. Other local files will not be staged.'
    git init -b main
    Check-Exit 'git init'
    git add -- @files
    Check-Exit 'git add'
    git commit -m 'Initial public release v0.1.0'
    Check-Exit 'git commit'
    gh repo create wind127/thesis-review-logic --public --source=. --remote=origin --push --description 'Evidence-driven graduate thesis review skills and audit framework for Codex and other AI agents.'
    Check-Exit 'GitHub repository creation/push'
    gh repo view wind127/thesis-review-logic --web
    Check-Exit 'Open repository'
} finally { Pop-Location }

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
    throw 'Rust 1.88+ / Cargo was not found. Install a Rust toolchain, then rerun.'
}
py -3 tools/preflight.py
if ($LASTEXITCODE -ne 0) { throw 'Input preflight failed.' }
cargo test --offline --features reverse
if ($LASTEXITCODE -ne 0) { throw 'Rust engine tests failed.' }
New-Item -ItemType Directory -Force reports | Out-Null
cargo run --offline --release --bin audit -- data/inputs_unique.tsv reports/results.csv
$singleCode = $LASTEXITCODE
if (-not (Test-Path reports/results.csv)) { throw 'Single stroke audit could not start.' }
py -3 tools/summarize_audit.py reports/results.csv
if ($LASTEXITCODE -ne 0) { throw 'Single stroke report summarization failed.' }
cargo run --offline --release --bin audit_session -- data/postfix_official.tsv reports/session_results.csv
$sessionCode = $LASTEXITCODE
if (-not (Test-Path reports/session_results.csv)) { throw 'Session audit could not start.' }
cargo run --offline --release --bin audit_commands -- data/reserved_expected.tsv reports/command_results.csv
$commandCode = $LASTEXITCODE
if (-not (Test-Path reports/command_results.csv)) { throw 'Command audit could not start.' }
py -3 tools/acceptance_gate.py reports/results.csv reports/command_results.csv reports/session_results.csv
if ($LASTEXITCODE -ne 0 -or $singleCode -ne 0 -or $sessionCode -ne 0 -or $commandCode -ne 0) {
    throw 'Acceptance failed: inspect reports/results.csv, reports/session_results.csv and reports/acceptance_gates.csv.'
}
Write-Host 'All automated gates passed; manual browser and reverse-lookup review still needed.'

# Install only into a throwaway profile, then run the VS Code integration tests.
param([string]$CodeCommand,[switch]$LocalDetectors)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$version = (Get-Content -Raw -LiteralPath (Join-Path $root 'package.json') | ConvertFrom-Json).version
$base = Join-Path $env:TEMP ('paper-lens-v2-qa-' + [guid]::NewGuid().ToString('N'))
$profile = Join-Path $base 'profile'
$extensions = Join-Path $base 'extensions'
$logDir = Join-Path $root 'test-output'
New-Item -Path $profile, $extensions, $logDir -ItemType Directory -Force | Out-Null
$env:PAPER_LENS_TEST_LOG = Join-Path $base 'host.json'
$env:PAPER_LENS_EXAMPLE_IMAGE = $null
$env:PAPER_LENS_EXPECTED_OCR = $null
$env:PAPER_LENS_LOCAL_TEST = if($LocalDetectors){'1'}else{$null}
$cli = if($CodeCommand){(Resolve-Path -LiteralPath $CodeCommand).Path}else{(Get-Command 'code.cmd').Source}
$vsix = Join-Path $root "dist\paper-lens-$version.vsix"
& $cli --user-data-dir "$profile" --extensions-dir "$extensions" --install-extension "$vsix" --force
if($LASTEXITCODE -ne 0){throw "VSIX install failed."}
$installed = Get-ChildItem -LiteralPath $extensions -Directory | Where-Object {$_.Name -like "local-science-tools.paper-lens-$version*"} | Select-Object -First 1
if(-not $installed){throw "The expected package was not installed."}
$test = Join-Path $root 'test\host.cjs'
$argsList = @('--new-window','--disable-extensions','--disable-telemetry','--skip-welcome','--skip-release-notes',
    ('--user-data-dir="' + $profile + '"'),('--extensions-dir="' + $extensions + '"'),
    ('--extensionDevelopmentPath="' + $installed.FullName + '"'),('--extensionTestsPath="' + $test + '"'))
$proc=Start-Process -FilePath $cli -ArgumentList ($argsList + '--verbose') -PassThru -WindowStyle Hidden -RedirectStandardOutput (Join-Path $base 'code.log') -RedirectStandardError (Join-Path $base 'stderr.log')
Write-Output "Isolated host PID $($proc.Id)"
$limit = [DateTime]::UtcNow.AddMinutes($(if($LocalDetectors){10}else{2}))
while([DateTime]::UtcNow -lt $limit -and -not (Test-Path -LiteralPath $env:PAPER_LENS_TEST_LOG)){
    if($proc.HasExited){break}
    Start-Sleep -Milliseconds 400
}
if(-not (Test-Path -LiteralPath $env:PAPER_LENS_TEST_LOG)){
  Get-Content -LiteralPath (Join-Path $base 'code.log'), (Join-Path $base 'stderr.log') -Tail 8
  throw "Missing host result in $base"
}
$result = Get-Content -Raw -LiteralPath $env:PAPER_LENS_TEST_LOG | ConvertFrom-Json
$result | ConvertTo-Json -Depth 4
if(-not $result.passed -or $result.version -ne $version){throw "VS Code checks failed"}
Copy-Item -LiteralPath $env:PAPER_LENS_TEST_LOG -Destination (Join-Path $logDir 'host-v2.json')

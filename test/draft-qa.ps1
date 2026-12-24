# Supply the root of an extracted Windows VS Code installation with Code.exe and bin\code.cmd.
param([Parameter(Mandatory=$true)][string]$CodeRoot)
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$cli = (Resolve-Path -LiteralPath (Join-Path $CodeRoot 'bin\code.cmd')).Path
$app = (Resolve-Path -LiteralPath (Join-Path $CodeRoot 'Code.exe')).Path
$version = (Get-Content -Raw -LiteralPath (Join-Path $source 'package.json') | ConvertFrom-Json).version
$package = Join-Path $source "dist\paper-lens-$version.vsix"
$run = Join-Path $env:TEMP ('paper-lens-drafts-' + [guid]::NewGuid().ToString('N'))
$profile = Join-Path $run 'profile'
$extensions = Join-Path $run 'extensions'
New-Item -ItemType Directory -Path $run | Out-Null
New-Item -ItemType Directory -Path (Join-Path $profile 'User'), $extensions -Force | Out-Null
& $cli --user-data-dir $profile --extensions-dir $extensions --install-extension $package --force
if($LASTEXITCODE -ne 0){throw 'Could not install test package.'}
$installed = Get-ChildItem -LiteralPath $extensions -Directory | Where-Object {$_.Name -like "local-science-tools.paper-lens-$version*"}
if(@($installed).Count -ne 1){throw 'Expected a single installation of the staged build.'}
& node (Join-Path $PSScriptRoot 'draft-ui.cjs') $app $run $installed.FullName
if($LASTEXITCODE -ne 0){throw "The three-draft test did not finish. Its isolated logs are in $run."}

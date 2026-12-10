param()
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$build = Join-Path $root 'build'
New-Item -ItemType Directory -Force -Path $build | Out-Null
$xelatex = (Get-Command xelatex -ErrorAction SilentlyContinue).Source
if (-not $xelatex) { throw 'XeLaTeX not found. Install TeX Live/MiKTeX or select XeLaTeX in Overleaf.' }
Push-Location $root
try {
    foreach ($pass in 1, 2) {
        & $xelatex -interaction=nonstopmode -halt-on-error "-output-directory=$build" main.tex *> (Join-Path $build "run-$pass.txt")
        if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $build "run-$pass.txt") -Tail 30; throw "XeLaTeX failed on pass $pass." }
    }
    Copy-Item (Join-Path $build 'main.pdf') (Join-Path $root 'report.pdf') -Force
    Write-Output "PDF: $(Join-Path $root 'report.pdf')"
} finally { Pop-Location }

param()
$ErrorActionPreference = 'Stop'
$taskRoot = $PSScriptRoot
$taskBuild = Join-Path $taskRoot 'build-redesign'
New-Item -ItemType Directory -Force -Path $taskBuild | Out-Null
$taskCompiler = Get-Command xelatex -ErrorAction SilentlyContinue
if ($taskCompiler) { $taskCompilerPath = $taskCompiler.Source }
else {
    $taskCompilerPath = Join-Path $env:LOCALAPPDATA 'Programs\MiKTeX\miktex\bin\x64\xelatex.exe'
    if (-not (Test-Path -LiteralPath $taskCompilerPath)) { throw 'XeLaTeX not found. Install MiKTeX/TeX Live or select XeLaTeX in Overleaf.' }
}
Push-Location $taskRoot
try {
    for ($taskPass = 1; $taskPass -le 2; $taskPass++) {
        $ErrorActionPreference = 'Continue'
        & $taskCompilerPath -interaction=nonstopmode -halt-on-error "-output-directory=$taskBuild" main.tex *> (Join-Path $taskBuild "run-$taskPass.txt")
        $taskExitCode = $LASTEXITCODE
        $ErrorActionPreference = 'Stop'
        if ($taskExitCode -ne 0) {
            Get-Content -LiteralPath (Join-Path $taskBuild "run-$taskPass.txt") -Tail 35
            throw "XeLaTeX failed on pass $taskPass."
        }
    }
    $taskOutput = Join-Path $taskRoot 'seminar-preview.pdf'
    try { Copy-Item -LiteralPath (Join-Path $taskBuild 'main.pdf') -Destination $taskOutput -Force }
    catch [System.IO.IOException] {
        $taskOutput = Join-Path $taskRoot ('seminar-preview-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.pdf')
        Copy-Item -LiteralPath (Join-Path $taskBuild 'main.pdf') -Destination $taskOutput
    }
    Write-Output "PDF: $taskOutput"
} finally { Pop-Location }

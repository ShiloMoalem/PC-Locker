$ErrorActionPreference = "Stop"

$projectRoot = [System.IO.Path]::GetFullPath($PSScriptRoot)
Set-Location -LiteralPath $projectRoot
$projectPrefix = $projectRoot.TrimEnd('\') + '\'
$stageRoot = [System.IO.Path]::GetFullPath((Join-Path $projectRoot 'build\release-staging'))
$stageDist = Join-Path $stageRoot 'dist'
$stageWork = Join-Path $stageRoot 'work'
$distPath = [System.IO.Path]::GetFullPath((Join-Path $projectRoot 'dist'))
$backupPath = [System.IO.Path]::GetFullPath((Join-Path $projectRoot 'build\previous-release-dist'))

foreach ($path in @($stageRoot, $distPath, $backupPath)) {
    if (-not $path.StartsWith($projectPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to operate outside the project directory: $path"
    }
}

$pyInstaller = Get-Command pyinstaller -ErrorAction SilentlyContinue
$pythonLauncher = Get-Command py -ErrorAction SilentlyContinue
$python = Get-Command python -ErrorAction SilentlyContinue
$localBuildPython = Join-Path $projectRoot '.build-tools\venv\Scripts\python.exe'
$hasLocalBuildPython = Test-Path -LiteralPath $localBuildPython

if (-not $hasLocalBuildPython -and -not $pyInstaller -and -not $pythonLauncher -and -not $python) {
    throw 'PyInstaller/Python was not found. Install PyInstaller in the project environment, then run this script again.'
}

if (Test-Path -LiteralPath $stageRoot) {
    Remove-Item -LiteralPath $stageRoot -Recurse -Force
}
New-Item -ItemType Directory -Path $stageDist -Force | Out-Null

function Invoke-PyInstaller([string]$specFile) {
    $buildArgs = @(
        '--clean',
        '--noconfirm',
        '--distpath', $stageDist,
        '--workpath', $stageWork,
        $specFile
    )

    if ($hasLocalBuildPython) {
        & $localBuildPython -m PyInstaller @buildArgs
    }
    elseif ($pyInstaller) {
        & $pyInstaller.Source @buildArgs
    }
    elseif ($pythonLauncher) {
        & $pythonLauncher.Source -m PyInstaller @buildArgs
    }
    else {
        & $python.Source -m PyInstaller @buildArgs
    }

    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller failed while building $specFile (exit code $LASTEXITCODE). Existing dist files were kept."
    }
}

Invoke-PyInstaller 'PC-Locker.spec'
Invoke-PyInstaller 'PC-LockerService.spec'
Invoke-PyInstaller 'PC-LockerForceLock.spec'

$requiredOutputs = @(
    (Join-Path $stageDist 'PC-Locker\PC-Locker.exe'),
    (Join-Path $stageDist 'PC-LockerService.exe'),
    (Join-Path $stageDist 'PC-LockerForceLock.exe')
)
foreach ($output in $requiredOutputs) {
    if (-not (Test-Path -LiteralPath $output -PathType Leaf)) {
        throw "Expected build output is missing: $output. Existing dist files were kept."
    }
}

if (Test-Path -LiteralPath $backupPath) {
    Remove-Item -LiteralPath $backupPath -Recurse -Force
}

$hadPreviousDist = Test-Path -LiteralPath $distPath
if ($hadPreviousDist) {
    Move-Item -LiteralPath $distPath -Destination $backupPath
}

try {
    Move-Item -LiteralPath $stageDist -Destination $distPath
}
catch {
    if ($hadPreviousDist -and (Test-Path -LiteralPath $backupPath) -and -not (Test-Path -LiteralPath $distPath)) {
        Move-Item -LiteralPath $backupPath -Destination $distPath
    }
    throw
}

if (Test-Path -LiteralPath $backupPath) {
    Remove-Item -LiteralPath $backupPath -Recurse -Force
}

Write-Host 'Build complete. dist now contains only the latest EXE outputs.'

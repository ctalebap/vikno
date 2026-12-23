param(
    [string]$Python = 'python',
    [string]$PlatformIO = 'pio'
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$previousBuildDirectory = $env:PLATFORMIO_BUILD_DIR
Push-Location -LiteralPath $root
try {
    & $Python -B tools/metertray.py --help
    if ($LASTEXITCODE -ne 0) { throw 'Tray import check failed.' }
    & $Python -B tests/dashboard/test_dayplanner.py
    if ($LASTEXITCODE -ne 0) { throw 'Day planner checks failed.' }
    & $Python -B tests/dashboard/test_claudemeter.py
    if ($LASTEXITCODE -ne 0) { throw 'Claude usage checks failed.' }
    & $Python -B tests/dashboard/test_antigravitymeter.py
    if ($LASTEXITCODE -ne 0) { throw 'Antigravity usage checks failed.' }
    & $Python -B tools/gzip_webui.py
    if ($LASTEXITCODE -ne 0) { throw 'Web UI generation failed.' }
    & node tests/mode/test_webui.js
    if ($LASTEXITCODE -ne 0) { throw 'Web UI mode checks failed.' }
    & node tests/calendar/test_webui.js
    if ($LASTEXITCODE -ne 0) { throw 'Web UI calendar checks failed.' }
    & node tests/dashboard/test_webui.js
    if ($LASTEXITCODE -ne 0) { throw 'Dashboard preview checks failed.' }

    $env:PLATFORMIO_BUILD_DIR = Join-Path $root '.pio/build'
    & $PlatformIO run -e smalltv_dashboard
    if ($LASTEXITCODE -ne 0) { throw 'Dashboard firmware build failed.' }

    $image = Join-Path $env:PLATFORMIO_BUILD_DIR 'smalltv_dashboard/firmware.bin'
    $header = Get-Content -LiteralPath 'src/config.h' -Raw
    if ($header -notmatch '(?m)^#define\s+FW_VERSION\s+"([^"]+)"') {
        throw 'Could not determine the dashboard firmware version.'
    }
    $version = $Matches[1] + '-dashboard'
    $bytes = [IO.File]::ReadAllBytes($image)
    if ($bytes.Length -eq 0 -or $bytes[0] -ne 0xe9 -or
        -not [Text.Encoding]::ASCII.GetString($bytes).Contains($version + [char]0)) {
        throw 'The build did not produce the expected dashboard image.'
    }
    [ordered]@{
        version = $version
        sha256 = (Get-FileHash -LiteralPath $image -Algorithm SHA256).Hash
    } | ConvertTo-Json | Set-Content -LiteralPath "$image.json" -Encoding UTF8
    Write-Output "Ready for OTA: $image"
}
finally {
    $env:PLATFORMIO_BUILD_DIR = $previousBuildDirectory
    Pop-Location
}

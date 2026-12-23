[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9.-]*$')]
    [string]$Clock,
    [Parameter(Mandatory)]
    [string]$ExpectedHostname,
    [string]$TrayTask = 'Vikno tray',
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$image = Join-Path $root '.pio/build/smalltv_dashboard/firmware.bin'
$manifest = Get-Content -LiteralPath "$image.json" -Raw | ConvertFrom-Json
if ((Get-FileHash -LiteralPath $image -Algorithm SHA256).Hash -ne $manifest.sha256) {
    throw 'The image differs from the checked build. Run build-dashboard.ps1 again.'
}

$base = "http://$Clock"
function Read-ClockJson([string]$Path) {
    $json = & curl.exe --noproxy '*' --silent --show-error --fail --max-time 5 "$base$Path"
    if ($LASTEXITCODE -ne 0) { throw "Could not read $Path from $Clock." }
    ($json -join "`n") | ConvertFrom-Json
}

$config = Read-ClockJson '/api/config'
$before = Read-ClockJson '/api/status'
if ($config.hostname -ne $ExpectedHostname -or !$config.features.dashboard -or
    $before.version -notlike '*-dashboard') {
    throw 'The device does not match the expected SmallTV dashboard.'
}
$task = Get-ScheduledTask -TaskName $TrayTask
if (@($task).Count -ne 1) { throw 'The tray task name must identify one scheduled task.' }
$action = $task.Actions
# Either installed by install-tray.ps1, or run from this checkout.
if (@($action).Count -ne 1 -or
    !(($action.Arguments -match '^"app[/\\]metertray\.py"\s' -and
       (Test-Path -LiteralPath (Join-Path $action.WorkingDirectory 'vikno-tray.txt'))) -or
      ($action.Arguments -match '^"tools[/\\]metertray\.py"\s' -and $action.WorkingDirectory -eq $root)) -or
    $action.Arguments -notmatch ('(?:^|\s)--clock\s+"?' + [regex]::Escape($Clock) + '(?:"|\s|$)')) {
    throw 'The scheduled tray task must be the installed tray app, or run from this checkout, with the same clock address.'
}
if ($task.State -eq 'Disabled') { throw 'The scheduled tray task is disabled.' }
Write-Output "Verified build $($manifest.version), clock $ExpectedHostname, and tray task $TrayTask."
if ($CheckOnly) { return }

$uploadStarted = [Diagnostics.Stopwatch]::StartNew()
$reply = & curl.exe --noproxy '*' --silent --show-error --fail-with-body --connect-timeout 5 --max-time 80 --header 'Expect:' --header "Origin: $base" --form "firmware=@$image;type=application/octet-stream" "$base/update"
if ($LASTEXITCODE -ne 0 -or ($reply -join '').Trim() -ne 'OK') {
    throw 'The device did not acknowledge the OTA upload.'
}

$bootDeadline = [DateTime]::UtcNow.AddSeconds(55)
$booted = $false
do {
    Start-Sleep -Seconds 2
    try { $status = Read-ClockJson '/api/status' } catch { continue }
    if ($status.version -eq $manifest.version -and
        $status.uptime -lt ($before.uptime + $uploadStarted.Elapsed.TotalSeconds - 3)) {
        $booted = $true
        break
    }
} while ([DateTime]::UtcNow -lt $bootDeadline)
if (!$booted) { throw 'The upload was accepted, but the expected firmware did not confirm a reboot.' }

if ((Get-ScheduledTask -TaskName $TrayTask -TaskPath $task.TaskPath).State -eq 'Running') {
    Stop-ScheduledTask -InputObject $task
    $stopDeadline = [DateTime]::UtcNow.AddSeconds(15)
    while ((Get-ScheduledTask -TaskName $TrayTask -TaskPath $task.TaskPath).State -eq 'Running') {
        if ([DateTime]::UtcNow -ge $stopDeadline) { throw 'The old tray task did not stop.' }
        Start-Sleep -Seconds 1
    }
}
Start-ScheduledTask -InputObject $task

$trayDeadline = [DateTime]::UtcNow.AddSeconds(75)
do {
    Start-Sleep -Seconds 3
    try { $status = Read-ClockJson '/api/status' } catch { continue }
    if ($status.version -eq $manifest.version -and $status.plan -match '^[0-3]{180}[-wdrse]') {
        Write-Output "OTA verified at $($status.uptime)s uptime. The tray sent a wide planner update."
        return
    }
} while ([DateTime]::UtcNow -lt $trayDeadline)
throw 'The dashboard rebooted and the tray task was started, but a planner update did not arrive.'

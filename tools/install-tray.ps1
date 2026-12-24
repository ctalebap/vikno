<#
.SYNOPSIS
Installs the Vikno tray app for the current Windows user, or updates it.

.DESCRIPTION
Finds the clock, sets up a private Python environment in %USERPROFILE%\.vikno
and starts the tray app at every sign-in. No administrator rights needed.
Run it again to update. -Uninstall removes it and keeps your calendar list.

.EXAMPLE
.\install-tray.ps1

.EXAMPLE
.\install-tray.ps1 -Clock vikno.local -NoCodex -Yes
#>
[CmdletBinding()]
param(
    [string]$Clock,          # Name or address; found on the network when left out
    [switch]$NoClaude,       # Do not show Claude usage
    [switch]$NoCodex,        # Do not show Codex usage
    [switch]$Antigravity,    # Show Antigravity usage (experimental)
    [switch]$Yes,            # Answer yes to every question, but leave Antigravity out
    [ValidateSet('en', 'uk')]
    [string]$Language = $(if ((Get-UICulture).Name -like 'uk*') { 'uk' } else { 'en' }),   # Of this installer
    [switch]$Uninstall,
    [switch]$NoStart,        # Set up the files only, without starting at sign-in
    # Not under AppData: Python from the Microsoft Store redirects writes there.
    [string]$InstallDir = (Join-Path $HOME '.vikno')
)

$ErrorActionPreference = 'Stop'
# This file has a byte order mark, without which Windows PowerShell misreads the Ukrainian.
function T([string]$English, [string]$Ukrainian) { if ($Language -eq 'uk') { $Ukrainian } else { $English } }
trap { Write-Host "$($_.Exception.Message)" -ForegroundColor Red; exit 1 }
$taskName = 'Vikno tray'
$marker = Join-Path $InstallDir 'vikno-tray.txt'
$shortcut = Join-Path ([Environment]::GetFolderPath('Programs')) 'Vikno.lnk'
$ours = Test-Path -LiteralPath $marker

function Confirm-Choice([string]$Question) {
    if ($Yes) { return $true }
    # т and н are the Ukrainian yes and no.
    return (Read-Host "$Question $(T '[Y/n]' '[Т/н]')") -notmatch '^\s*[nн]'
}

function Invoke-Checked([string]$What, [string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$What$(T ' failed' ': не вдалося') ($LASTEXITCODE)." }
}

function Stop-Tray {
    $task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
    if (!$task) { return }
    Stop-ScheduledTask -InputObject $task
    for ($i = 0; $i -lt 15; $i++) {
        if ((Get-ScheduledTask -TaskName $taskName).State -ne 'Running') { return }
        Start-Sleep -Seconds 1
    }
    throw (T 'The running tray app did not stop. Choose Quit in its menu and try again.' 'Застосунок не зупинився. Виберіть «Вийти» в його меню і спробуйте ще раз.')
}

if ($Uninstall) {
    if (!$NoStart) {
        Stop-Tray
        Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue | Unregister-ScheduledTask -Confirm:$false
        Remove-Item -LiteralPath $shortcut -Force -ErrorAction SilentlyContinue
    }
    if ($ours) {
        Remove-Item -LiteralPath $InstallDir -Recurse -Force
        # The clock's location, kept by the tray app.
        if (!$NoStart) { Remove-Item -LiteralPath (Join-Path $HOME '.smalltv-clock.json') -Force -ErrorAction SilentlyContinue }
    }
    Write-Host "$(T "Vikno's tray app is removed. Your calendar list stays in" 'Застосунок Vikno видалено. Список календарів лишається у файлі') $HOME\.smalltv-calendars.txt"
    return
}

# Two senders would fight over the screen.
if (!$NoStart) {
    $other = Get-ScheduledTask | Where-Object {
        $_.TaskName -ne $taskName -and $_.State -ne 'Disabled' -and
        ($_.Actions | Where-Object { $_.Arguments -match 'metertray\.py|clawdmeter_daemon\.py|codexmeter\.py' })
    }
    if ($other) { throw "$(T 'Another scheduled task already sends data to a clock. Disable it first:' 'Інше заплановане завдання вже надсилає дані годиннику. Спершу вимкніть його:') $(@($other)[0].TaskName)" }
}
if ((Test-Path -LiteralPath $InstallDir) -and !$ours -and (Get-ChildItem -LiteralPath $InstallDir -Force)) {
    throw "$(T 'This folder already holds other files. Choose another one with -InstallDir:' 'У цій папці вже є інші файли. Виберіть іншу через -InstallDir:') $InstallDir"
}

# ---- Python ----
$python = $null
foreach ($candidate in @(, @('py', '-3')) + @(, @('python')) + @(, @('python3'))) {
    if (!(Get-Command $candidate[0] -ErrorAction SilentlyContinue)) { continue }
    $extra = @($candidate | Select-Object -Skip 1)
    try {
        $path = & $candidate[0] @extra -c 'import sys, venv; print(sys.executable if sys.version_info >= (3, 11) else str())'
    } catch { continue }
    if ($LASTEXITCODE -eq 0 -and $path) { $python = "$path".Trim(); break }
}
if (!$python) {
    throw "$(T 'Python 3.11 or newer is needed. Install it, open a new window and run this again:' 'Потрібен Python 3.11 або новіший. Встановіть його, відкрийте нове вікно і запустіть програму ще раз:') winget install Python.Python.3.13"
}

# ---- Files ----
Write-Host (T 'Setting up the tray app. This takes about a minute the first time...' 'Встановлення застосунку. Перший раз це триває близько хвилини...')
if (!$NoStart) { Stop-Tray }
$app = Join-Path $InstallDir 'app'
$venv = Join-Path $InstallDir 'venv'
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
Set-Content -LiteralPath $marker -Value 'Installed by install-tray.ps1. Remove with: install-tray.ps1 -Uninstall'
if (Test-Path -LiteralPath $app) { Remove-Item -LiteralPath $app -Recurse -Force }
New-Item -ItemType Directory -Path $app | Out-Null
foreach ($file in 'metertray.py', 'dayplanner.py', 'claudemeter.py', 'codexmeter.py', 'antigravitymeter.py', 'helpers.py', 'language.py', 'requirements-tray.txt') {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination $app -Recurse
}
$venvPython = Join-Path $venv 'Scripts\python.exe'
if (!(Test-Path -LiteralPath $venvPython)) { Invoke-Checked (T 'Creating the Python environment' 'Створення середовища Python') $python @('-m', 'venv', $venv) }
Invoke-Checked (T 'Installing the packages' 'Встановлення пакетів') $venvPython @('-m', 'pip', 'install', '--quiet', '--disable-pip-version-check',
    '-r', (Join-Path $app 'requirements-tray.txt'))
$tray = Join-Path $app 'metertray.py'

# ---- Clock ----
if (!$Clock) {
    Write-Host (T 'Looking for the clock...' 'Пошук годинника...')
    $found = @(& $venvPython $tray --find | Where-Object { $_ })
    if ($found.Count -eq 1) {
        $Clock = $found[0]
    } elseif ($found.Count -gt 1) {
        for ($i = 0; $i -lt $found.Count; $i++) { Write-Host "  $($i + 1). $($found[$i])" }
        $choice = 0
        if (![int]::TryParse((Read-Host (T 'Which clock? Type its number' 'Який годинник? Введіть його номер')), [ref]$choice) -or
            $choice -lt 1 -or $choice -gt $found.Count) { throw (T 'No clock chosen.' 'Годинник не вибрано.') }
        $Clock = $found[$choice - 1]
    } elseif (!$Yes) {
        $Clock = (Read-Host (T 'No clock found. Type the address shown on its screen' 'Годинник не знайдено. Введіть адресу з його екрана')).Trim()
    }
}
if ($Clock -notmatch '^[a-zA-Z0-9][a-zA-Z0-9.-]*$') {
    throw (T 'No clock address. Check that the clock is on the same network, or pass its address with -Clock.' 'Немає адреси годинника. Перевірте, чи він у тій самій мережі, або вкажіть адресу через -Clock.')
}
Write-Host "$(T 'Clock' 'Годинник'): $Clock"

# ---- Accounts ----
$arguments = "`"app\metertray.py`" --clock $Clock"
# npm keeps claude.exe off PATH.
$npmClaude = Join-Path $env:APPDATA 'npm\node_modules\@anthropic-ai\claude-code\bin'
$claudeFound = (Get-Command claude.exe -ErrorAction SilentlyContinue) -or
    (Test-Path -LiteralPath (Join-Path $npmClaude 'claude.exe')) -or
    (Test-Path -LiteralPath (Join-Path $HOME '.local\bin\claude.exe'))
if (!$NoClaude -and $claudeFound -and
    (Confirm-Choice (T 'Show Claude usage? This asks Claude Code on this computer.' 'Показувати використання Claude? Дані надає Claude Code на цьому комп’’ютері.'))) {
    $arguments += ' --claude'
    if (!(Get-Command claude.exe -ErrorAction SilentlyContinue) -and
        (Test-Path -LiteralPath (Join-Path $npmClaude 'claude.exe'))) {
        $arguments += " --claude-bin `"$npmClaude`""
    }
}
$codexFound = (Get-Command codex -ErrorAction SilentlyContinue) -or
    (Test-Path -LiteralPath (Join-Path $env:LOCALAPPDATA 'Programs\OpenAI\Codex\bin\codex.exe'))
if ($NoCodex -or !$codexFound -or
    !(Confirm-Choice (T 'Show Codex usage? This asks the Codex app on this computer.' 'Показувати використання Codex? Дані надає застосунок Codex на цьому комп’’ютері.'))) {
    $arguments += ' --no-codex'
}
$agyFound = (Get-Command agy -ErrorAction SilentlyContinue) -or
    (Test-Path -LiteralPath (Join-Path $HOME '.gemini\bin\agy.exe')) -or
    (Test-Path -LiteralPath (Join-Path $env:LOCALAPPDATA 'agy\bin\agy.exe'))
if ($Antigravity -or ($agyFound -and !$Yes -and
    (Read-Host (T 'Show Antigravity usage? Experimental: runs its agy tool every 10 minutes. [y/N]' 'Показувати використання Antigravity? Експериментально: кожні 10 хвилин запускає його інструмент agy. [т/Н]')) -match '^\s*[yт]')) {
    $arguments += ' --antigravity'
}

# ---- Start at sign-in ----
$pythonw = Join-Path $venv 'Scripts\pythonw.exe'
if ($NoStart) {
    Write-Host "Ready. Start it from $InstallDir with: `"$pythonw`" $arguments"
    return
}
$user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$task = @{
    TaskName  = $taskName
    Action    = New-ScheduledTaskAction -Execute $pythonw -Argument $arguments -WorkingDirectory $InstallDir
    Trigger   = New-ScheduledTaskTrigger -AtLogOn -User $user
    Principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
    Settings  = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
        -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
}
# An update keeps "Start with Windows" switched off if it was.
$existing = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
$startsWithWindows = !$existing -or $existing.Triggers[0].Enabled
$task.Trigger.Enabled = $startsWithWindows
Register-ScheduledTask @task -Force | Out-Null
Start-ScheduledTask -TaskName $taskName

# The Start menu entry runs the same task, so a second copy cannot start.
$link = (New-Object -ComObject WScript.Shell).CreateShortcut($shortcut)
$link.TargetPath = Join-Path $env:SystemRoot 'System32\schtasks.exe'
$link.Arguments = "/run /tn `"$taskName`""
$link.WindowStyle = 7   # minimized
$link.IconLocation = "$pythonw,0"
$link.Description = 'Start the Vikno tray app'
$link.Save()
Write-Host ''
Write-Host (T 'Done. The Vikno icon is in the notification area, next to the clock in the taskbar.' 'Готово. Значок Vikno — в області сповіщень, біля годинника на панелі завдань.')
Write-Host (T 'To add your calendar, right-click it and choose Edit calendars.' 'Щоб додати календар, клацніть значок правою кнопкою й виберіть «Редагувати календарі».')
if ($startsWithWindows) { Write-Host (T 'It starts when you sign in. To change that, use Start with Windows in the same menu.' 'Застосунок запускається під час входу в Windows. Змінити це можна в тому самому меню.') }

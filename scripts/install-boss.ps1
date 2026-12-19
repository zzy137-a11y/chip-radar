$ErrorActionPreference = 'Stop'
$base = Join-Path $env:LOCALAPPDATA 'ChipRadar'
$python = Join-Path $base 'venv\Scripts\python.exe'
$pythonw = Join-Path $base 'venv\Scripts\pythonw.exe'
if (!(Test-Path $python)) {
    python -m venv "$base\venv"
    if ($LASTEXITCODE) { throw 'venv failed' }
}
& $python -m pip install --disable-pip-version-check playwright==1.66.0
if ($LASTEXITCODE) { throw 'Playwright install failed' }
$git = (Get-Command git.exe).Source
$edge = Join-Path ${env:ProgramFiles(x86)} 'Microsoft\Edge\Application\msedge.exe'
if (!(Test-Path $edge)) { throw 'Edge missing' }
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut("$base\BOSS.lnk")
$link.TargetPath = $edge
$link.Arguments = '--user-data-dir="' + $base + '\Edge" --no-first-run https://www.zhipin.com/'
$link.Save()
$repo = Split-Path -Parent $PSScriptRoot
foreach ($folder in @('src','src\analysis','src\collectors','src\monitoring','scripts')) {
    $dest = Join-Path $base $folder
    New-Item -Path $dest -ItemType Directory -Force | Out-Null
    Get-ChildItem -LiteralPath (Join-Path $repo $folder) -Filter '*.py' -File |
        Copy-Item -Destination $dest -Force
}
Set-Content -LiteralPath "$base\git-path.txt" -Value $git -Encoding utf8
$name = 'ChipRadar-BOSS'
$startup = Join-Path ([Environment]::GetFolderPath('Startup')) "$name.lnk"
$argsLine = '"'+$base+'\boss_local.py"'
$manual=$shell.CreateShortcut("$base\Retry.lnk")
$manual.TargetPath=$pythonw
$manual.Arguments=$argsLine
$manual.WorkingDirectory=$base
$manual.Save()
try {
    $user=[Security.Principal.WindowsIdentity]::GetCurrent().Name
    $trigger=New-ScheduledTaskTrigger -AtLogOn -User $user
    $trigger.Delay='PT3M'
    $action=New-ScheduledTaskAction -Execute $pythonw -Argument $argsLine -WorkingDirectory $base
    $settings=New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 15) -StartWhenAvailable
    $principal=New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
    Register-ScheduledTask -TaskName $name -Action $action -Principal $principal -Settings $settings -Trigger $trigger -Force | Select-Object TaskName,State
    if (Test-Path $startup) {
        if ($shell.CreateShortcut($startup).TargetPath -eq $pythonw) { Remove-Item -LiteralPath $startup }
    }
} catch {
    if ($_.Exception.Message -notmatch 'denied|拒绝|80070005') { throw }
    $link=$shell.CreateShortcut($startup)
    $link.TargetPath=$pythonw
    $link.Arguments=$argsLine+' --delay'
    $link.WorkingDirectory=$base
    $link.Save()
    Write-Output "Current user startup shortcut: $startup"
}

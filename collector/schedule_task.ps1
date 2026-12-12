# MODEL FIND 패션쇼 자동 수집을 Windows 작업 스케줄러에 등록 / 확인 / 해제
#   등록:  powershell -ExecutionPolicy Bypass -File collector\schedule_task.ps1
#   해제:  powershell -ExecutionPolicy Bypass -File collector\schedule_task.ps1 -Remove
# 사이트(Flask)가 꺼져 있어도 따로 실행되고, PC가 꺼져 있어 놓친 실행은 켜진 뒤 바로 실행된다.
param([switch]$Remove, [int]$Hours = 6)

$TaskName = "MODEL FIND Fashion Show Collector"
$Project  = Split-Path -Parent $PSScriptRoot

if ($Remove) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
    Write-Output "해제됨: $TaskName"
    return
}

$Python = (& py -c "import sys; print(sys.executable)").Trim()
# pythonw: 6시간마다 검은 창이 뜨지 않게 (출력은 logs\collector.log에 남음)
$Pythonw = Join-Path (Split-Path $Python) "pythonw.exe"
if (Test-Path $Pythonw) { $Python = $Pythonw }
if (-not (Test-Path $Python)) { throw "Python을 찾지 못함" }

$Action   = New-ScheduledTaskAction -Execute $Python -Argument "-m collector.run" -WorkingDirectory $Project
$Trigger  = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(5) -RepetitionInterval (New-TimeSpan -Hours $Hours)
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew `
            -ExecutionTimeLimit (New-TimeSpan -Hours 1) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 10) `
            -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings `
    -Description "MODEL FIND: 공식 패션위크 일정 자동 수집 ($Hours 시간마다). 로그: logs\collector.log" -Force | Out-Null

$t = Get-ScheduledTask -TaskName $TaskName
$i = $t | Get-ScheduledTaskInfo
Write-Output "등록됨: $TaskName"
Write-Output "  실행: $Python -m collector.run  (폴더 $Project)"
Write-Output "  주기: $Hours 시간, 다음 실행: $($i.NextRunTime)"

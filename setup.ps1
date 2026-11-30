# 최초 1회 설치: 가상환경 + 패키지 + 작업 스케줄러 등록
# 주기를 바꾸려면 아래 값을 수정한 뒤 setup.bat 을 다시 실행하세요.
$Day      = 'Monday'   # Monday..Sunday
$Time     = '09:00'
$TaskName = 'ExpoSchedule_Weekly'

$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
Set-Location $Root

if (-not (Test-Path "$Root\.venv\Scripts\python.exe")) {
    Write-Host '가상환경 생성 중...'
    python -m venv "$Root\.venv"
}
Write-Host '패키지 설치 중...'
& "$Root\.venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r "$Root\requirements.txt"

$action   = New-ScheduledTaskAction -Execute "$Root\.venv\Scripts\pythonw.exe" -Argument '-m expo.main' -WorkingDirectory $Root
$trigger  = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $Day -At $Time
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
            -RunOnlyIfNetworkAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
    -Description '국내 박람회 일정 자동 갱신 (개인폴더\박람회일정)' -Force | Out-Null

Write-Host "작업 스케줄러 등록 완료: '$TaskName' (매주 $Day $Time, 꺼져 있었으면 켜진 뒤 실행)"
Write-Host '지금 한 번 실행합니다...'
& "$Root\.venv\Scripts\python.exe" -m expo.main

# Windows Task Scheduler orqali lokal kunlik eslatma va kechki tekshiruvni o'rnatish
param(
    [string]$RemindTime = "13:05",
    [string]$CheckTime = "21:50"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$BotScript = Join-Path $PSScriptRoot "discipline_bot.py"
$PythonCmd = (Get-Command python).Source

# Pythonw bo'lsa oyna chiqarmasdan orqa fonda ishlaydi
$PythonDir = Split-Path -Parent $PythonCmd
$PythonwPath = Join-Path $PythonDir "pythonw.exe"
if (Test-Path $PythonwPath) {
    $Runner = $PythonwPath
} else {
    $Runner = $PythonCmd
}

$Settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable

# 1. Kunlik eslatma (13:05 — GitHub Actions 13:00 da yubormagan bo'lsa yoki kompyuter kechroq yoqilsa ishlaydi)
$RemindAction = New-ScheduledTaskAction `
    -Execute $Runner `
    -Argument "`"$BotScript`" --remind --source local" `
    -WorkingDirectory $ProjectRoot
$RemindTrigger = New-ScheduledTaskTrigger -Daily -At $RemindTime

Register-ScheduledTask `
    -TaskName "AIML_Discipline_Remind" `
    -Action $RemindAction `
    -Trigger $RemindTrigger `
    -Settings $Settings `
    -Description "Kunlik AI/ML o'quv rejasi eslatmasi (Telegram)" `
    -Force | Out-Null

# 2. Kechki tekshiruv va avto-push (21:50 — GitHub 22:00 tekshiruvidan 10 daqiqa oldin lokal fayllarni tekshiradi)
$CheckAction = New-ScheduledTaskAction `
    -Execute $Runner `
    -Argument "`"$BotScript`" --check --source local --auto-push" `
    -WorkingDirectory $ProjectRoot
$CheckTrigger = New-ScheduledTaskTrigger -Daily -At $CheckTime

Register-ScheduledTask `
    -TaskName "AIML_Discipline_NightCheck" `
    -Action $CheckAction `
    -Trigger $CheckTrigger `
    -Settings $Settings `
    -Description "Kechki AI/ML dars nazorati va GitHub avto-push (Telegram)" `
    -Force | Out-Null

Write-Host "✅ Windows Task Scheduler vazifalari muvaffaqiyatli o'rnatildi!" -ForegroundColor Green
Write-Host "   1) AIML_Discipline_Remind     -> Har kuni soat $RemindTime da (kompyuter keyinroq yoqilsa ham ishlaydi)"
Write-Host "   2) AIML_Discipline_NightCheck -> Har kuni soat $CheckTime da (kodlarni tekshiradi va GitHub'ga yuklaydi)"

# 3. Interaktiv Telegram Bot Listener (tugmalar va /holat buyrug'i doim javob berishi uchun)
$ListenSettings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -MultipleInstances IgnoreNew

$ListenAction = New-ScheduledTaskAction `
    -Execute $Runner `
    -Argument "`"$BotScript`" --listen" `
    -WorkingDirectory $ProjectRoot
$ListenTrigger = New-ScheduledTaskTrigger `
    -Once `
    -At (Get-Date).Date `
    -RepetitionInterval (New-TimeSpan -Minutes 15)

Register-ScheduledTask `
    -TaskName "AIML_Discipline_BotListener" `
    -Action $ListenAction `
    -Trigger $ListenTrigger `
    -Settings $ListenSettings `
    -Description "Interaktiv AI/ML Telegram bot (Holatim va tugmalar uchun fon xizmati)" `
    -Force | Out-Null

Start-ScheduledTask -TaskName "AIML_Discipline_BotListener"

$StartupDir = [Environment]::GetFolderPath("Startup")
$VbsPath = Join-Path $StartupDir "AIML_Discipline_Listener.vbs"
$VbsContent = "Set WshShell = CreateObject(""WScript.Shell"")`r`nWshShell.CurrentDirectory = ""$ProjectRoot""`r`nWshShell.Run """"""$Runner"""" """"$BotScript"""" --listen"", 0, False`r`n"
Set-Content -Path $VbsPath -Value $VbsContent -Encoding ASCII
# 4. Har yakshanba soat 20:05 da haftalik LinkedIn Build in Public post + HD rasm yuborish
$LinkedinAction = New-ScheduledTaskAction `
    -Execute $Runner `
    -Argument "`"$BotScript`" --linkedin --source local" `
    -WorkingDirectory $ProjectRoot
$LinkedinTrigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At "20:05"

Register-ScheduledTask `
    -TaskName "AIML_Discipline_WeeklyLinkedIn" `
    -Action $LinkedinAction `
    -Trigger $LinkedinTrigger `
    -Settings $Settings `
    -Description "Haftalik LinkedIn Build in Public post va HD rasm yuborish" `
    -Force | Out-Null

Write-Host "   4) AIML_Discipline_WeeklyLinkedIn -> Har yakshanba soat 20:05 da (post matni + HD rasm)"

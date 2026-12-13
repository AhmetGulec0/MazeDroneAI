$root=Split-Path $PSScriptRoot -Parent
$desktop=[Environment]::GetFolderPath('Desktop')
$shell=New-Object -ComObject WScript.Shell
$link=$shell.CreateShortcut((Join-Path $desktop 'MazeDrone AI.lnk'))
$link.TargetPath='powershell.exe'
$link.Arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$root+'\scripts\start_dashboard.ps1"'
$link.WorkingDirectory=$root
$link.Description='MazeDrone AI yerel görev kontrol paneli'
$link.Save()
Write-Host 'MazeDrone AI masaüstü kısayolu oluşturuldu.'

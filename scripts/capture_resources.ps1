$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$stamp=(Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssfff')
$all=Get-CimInstance Win32_Process
$chosen=@($all|Where-Object Name -eq 'ollama.exe'|Select-Object -ExpandProperty ProcessId)
do {
    $children=@($all|Where-Object {$_.ParentProcessId -in $chosen -and $_.ProcessId -notin $chosen}|Select-Object -ExpandProperty ProcessId)
    $chosen+=$children
} while ($children.Count -gt 0)
$processes=@($all|Where-Object ProcessId -in $chosen|Select-Object Name,ProcessId,ParentProcessId,WorkingSetSize)
$memory=Get-CimInstance Win32_OperatingSystem|Select-Object TotalVisibleMemorySize,FreePhysicalMemory
$result=[ordered]@{timestamp=(Get-Date).ToString('o');source='REAL_RESOURCE_SNAPSHOT_NOT_PEAK';
    ollama_ps=(Invoke-RestMethod http://127.0.0.1:11434/api/ps);
    model_files=(Invoke-RestMethod http://127.0.0.1:11434/api/tags);
    ollama_process_tree=$processes;windows_memory_kib=$memory;
    wsl_meminfo=(wsl -d Ubuntu-24.04 -u mazedrone -- cat /proc/meminfo);
    note='Working sets include runtime and mapped/shared pages; Ollama VRAM allocation is model-specific metadata; system memory is not model-only RAM.'}
$folder=Join-Path $root 'results/phase3/resource-snapshots'
New-Item -ItemType Directory -Force -Path $folder|Out-Null
$path=Join-Path $folder "$stamp.json"
$result|ConvertTo-Json -Depth 10|Set-Content -LiteralPath $path
Write-Output $path

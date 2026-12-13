param([string]$Distro = 'Ubuntu-24.04')
$ErrorActionPreference = 'Continue'
$root = Split-Path $PSScriptRoot -Parent
New-Item -ItemType Directory -Force -Path "$root/results" | Out-Null
Start-Transcript -Path "$root/results/environment-windows.txt" -Force
try {
  Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber,TotalVisibleMemorySize,FreePhysicalMemory
  Get-CimInstance Win32_Processor | Select-Object Name,VirtualizationFirmwareEnabled
  Get-CimInstance Win32_ComputerSystem | Select-Object HypervisorPresent
  Get-PSDrive -PSProvider FileSystem | Select-Object Name,Used,Free
  wsl --version
  wsl --list --verbose
  nvidia-smi
  foreach ($tool in 'python','git','cmake','ollama') {
    $cmd = Get-Command $tool -ErrorAction SilentlyContinue
    if ($cmd) { & $cmd.Source --version } else { Write-Output "$tool : PATH üzerinde yok" }
  }
  $distros = (wsl --list --quiet) -replace "`0", ''
  if ($distros.Trim() -contains $Distro) {
    wsl -d $Distro -- bash -lc 'cat /etc/os-release; uname -r; free -h; df -h /; printf "DISPLAY=%s WAYLAND_DISPLAY=%s\n" "$DISPLAY" "$WAYLAND_DISPLAY"; ls -ld /mnt/wslg /dev/dxg; /usr/lib/wsl/lib/nvidia-smi; python3 --version; git --version; cmake --version; command -v gz; command -v ros2; test ! -d /opt/ros || ls /opt/ros; test ! -d "$HOME/MazeDroneAI/PX4-Autopilot" || git -C "$HOME/MazeDroneAI/PX4-Autopilot" describe --tags --always'
  } else { Write-Output "$Distro hazır değil; Linux/GPU/WSLg doğrulamaları bekliyor." }
} finally { Stop-Transcript }

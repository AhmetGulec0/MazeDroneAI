param([ValidateSet('easy','medium','hard')][string]$Maze='easy',
      [ValidateSet('navigate','flight-test','llm-failure-test')][string]$Mode='navigate',
      [ValidateSet('legacy','gemma','tinystories','classical')][string]$Model='legacy',
      [int]$Timeout=900)
$ErrorActionPreference='Stop'
$ollama = Join-Path $env:LOCALAPPDATA 'MazeDroneAI/ollama/0.40.21/ollama.exe'
try { $null=Invoke-RestMethod http://127.0.0.1:11434/api/version -TimeoutSec 3 }
catch {
  $env:OLLAMA_HOST='127.0.0.1:11434'
  Start-Process -FilePath $ollama -ArgumentList 'serve' -WindowStyle Hidden
  Start-Sleep -Seconds 3
}
wsl -d Ubuntu-24.04 -u mazedrone -- bash /mnt/c/ProjeX/MazeDroneAI/scripts/demo.sh $Maze $Mode gui $Model $Timeout
exit $LASTEXITCODE

param([switch]$NoBrowser,[switch]$Stop)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$url='http://127.0.0.1:8765'
$headers=@{'X-MazeDrone-Local'='1'}
function Read-Health { try { return Invoke-RestMethod "$url/api/health" -TimeoutSec 2 } catch { return $null } }
function Read-ProjectProxy {
  $stateFile=Join-Path $root 'logs/dashboard-proxy.json'
  if(!(Test-Path -LiteralPath $stateFile)){return $null}
  try {
    $state=Get-Content -LiteralPath $stateFile -Raw -Encoding utf8 | ConvertFrom-Json
    if($state.script -ne (Join-Path $root 'scripts/dashboard_windows_proxy.py') -or $state.instance -notmatch '^[0-9a-f]{32}$'){return $null}
    $process=Get-CimInstance Win32_Process -Filter ("ProcessId = "+[int]$state.pid)
    if($process -and $process.CommandLine.Contains([string]$state.script) -and $process.CommandLine.Contains([string]$state.instance)){return $state}
  }catch{}
  return $null
}
function Start-ProjectProxy {
  if(Read-ProjectProxy){return}
  if(Get-NetTCPConnection -State Listen -LocalPort 8765 -ErrorAction SilentlyContinue){throw 'Port 8765 başka bir iletici/uygulama tarafından tutuluyor; hiçbir yabancı süreç kapatılmadı.'}
  $instance=[Guid]::NewGuid().ToString('N')
  $proxyScript=Join-Path $root 'scripts/dashboard_windows_proxy.py'
  Start-Process -FilePath (Join-Path $root '.venv/Scripts/python.exe') -ArgumentList @($proxyScript,'--instance',$instance) -WindowStyle Hidden -RedirectStandardOutput "$root/logs/dashboard-proxy-$instance.log" -RedirectStandardError "$root/logs/dashboard-proxy-$instance-error.log"
  for($j=0;$j -lt 20;$j++){Start-Sleep -Milliseconds 100;if(Read-ProjectProxy){return}}
  throw 'Yerel Windows köprüsü başlamadı; dashboard-proxy logunu kontrol edin.'
}
$health=Read-Health
if($Stop){
  if(!$health){
    if(Read-ProjectProxy){throw 'Yerel köprü açık fakat backend erişilemiyor; uçuş durumu doğrulanmadan süreç kapatılmadı.'}
    Write-Host 'Dashboard API erişilemiyor; uçuş süreçlerine dokunulmadı.';exit 0
  }
  if($health.app -ne 'MazeDrone AI'){throw 'Port 8765 başka uygulamaya ait.'}
  if($health.busy){
    Invoke-RestMethod "$url/api/control/safe-stop" -Method Post -Headers $headers | Out-Null
    for($i=0;$i -lt 180;$i++){Start-Sleep -Milliseconds 500;$health=Read-Health;if(!$health.busy){break}}
    if($health.busy){throw 'Güvenli iniş henüz tamamlanmadı; süreçler kapatılmadı.'}
  }
  Invoke-RestMethod "$url/api/shutdown" -Method Post -Headers $headers | Out-Null
  $proxy=Read-ProjectProxy
  if($proxy){Stop-Process -Id ([int]$proxy.pid)}
  & wsl -d Ubuntu-24.04 -u mazedrone -- flock -w 10 /mnt/c/ProjeX/MazeDroneAI/logs/dashboard.lock true
  if($LASTEXITCODE -ne 0){throw 'Dashboard kapanış kilidi henüz bırakılmadı; yeniden başlatmadan önce logu kontrol edin.'}
  Write-Host 'İniş doğrulandı; proje simülasyonu ve dashboard kapatılıyor.';exit 0
}
if($health -and $health.app -ne 'MazeDrone AI'){throw 'Port 8765 başka uygulamaya ait.'}
try {$null=Invoke-RestMethod http://127.0.0.1:11434/api/version -TimeoutSec 2}
catch {
  $ollama=Join-Path $env:LOCALAPPDATA 'MazeDroneAI/ollama/0.40.21/ollama.exe'
  if(Test-Path -LiteralPath $ollama){
    $env:OLLAMA_HOST='127.0.0.1:11434'
    Start-Process -FilePath $ollama -ArgumentList 'serve' -WindowStyle Hidden
  }else{Write-Warning 'Yerel Ollama bulunamadı; Gemma hazır olmayabilir. TinyStories ayrı çalışabilir.'}
}
if(!$health){
  Start-ProjectProxy
  & wsl -d Ubuntu-24.04 -u mazedrone -- true
  if($LASTEXITCODE -ne 0){throw 'Ubuntu-24.04 / mazedrone WSL bağlantısı kurulamadı.'}
  if(!(Test-Path -LiteralPath "$root/dashboard/frontend/dist/index.html")){
    Push-Location "$root/dashboard/frontend"
    try { & npm.cmd run build;if($LASTEXITCODE -ne 0){throw 'Frontend derlenemedi.'} } finally {Pop-Location}
  }
  $stamp=Get-Date -Format 'yyyyMMddTHHmmssfff'
  $errorLog="$root/logs/dashboard-server-$stamp-error.log"
  Start-Process -FilePath 'wsl.exe' -ArgumentList @('-d','Ubuntu-24.04','-u','mazedrone','--','bash','/mnt/c/ProjeX/MazeDroneAI/scripts/start_dashboard.sh') -WindowStyle Hidden -RedirectStandardOutput "$root/logs/dashboard-server-$stamp.log" -RedirectStandardError $errorLog
  for($i=0;$i -lt 60;$i++){Start-Sleep -Milliseconds 500;$health=Read-Health;if($health){break}}
  if(!$health){throw "Dashboard başlamadı. $errorLog dosyasını inceleyin."}
}
Write-Host "MazeDrone AI hazır: $url"
if(!$NoBrowser){Start-Process $url}

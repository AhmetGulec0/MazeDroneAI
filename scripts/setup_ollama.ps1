$ErrorActionPreference = 'Stop'
$version = '0.40.21'
$dest = Join-Path $env:LOCALAPPDATA "MazeDroneAI/ollama/$version"
$exe = Join-Path $dest 'ollama.exe'
if (!(Test-Path -LiteralPath $exe)) {
  New-Item -ItemType Directory -Force -Path $dest | Out-Null
  $release = Invoke-RestMethod "https://api.github.com/repos/ollama/ollama/releases/tags/v$version"
  $asset = $release.assets | Where-Object name -eq 'ollama-windows-amd64.zip'
  if (!$asset.digest -or !$asset.digest.StartsWith('sha256:')) { throw 'Official SHA256 digest unavailable; download not trusted automatically.' }
  $archive = Join-Path $dest 'ollama.zip'
  curl.exe --fail --location --retry 2 --output $archive $asset.browser_download_url
  if ($LASTEXITCODE -ne 0) { throw 'Ollama download failed.' }
  $actual = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($actual -ne $asset.digest.Substring(7)) { throw 'Ollama SHA256 mismatch.' }
  Expand-Archive -LiteralPath $archive -DestinationPath $dest -Force
}
& $exe --version
Write-Output "Ollama hazır: $exe. Ayrı terminal: & '$exe' serve; ardından & '$exe' pull gemma3:4b"

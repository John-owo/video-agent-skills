param([string]$Device, [string]$SubPath, [string]$ListFile, [string]$Dest)
# Copy named files from an MTP folder to a local folder (phone side untouched).
New-Item -ItemType Directory -Force $Dest | Out-Null
$shell = New-Object -ComObject Shell.Application
$folder = ($shell.Namespace(17).Items() | Where-Object { $_.Name -eq $Device } | Select-Object -First 1).GetFolder
foreach ($part in ($SubPath -split '\\' | Where-Object { $_ })) {
  $folder = ($folder.Items() | Where-Object { $_.Name -eq $part } | Select-Object -First 1).GetFolder
}
$want = @{}; Get-Content $ListFile -Encoding UTF8 | Where-Object { $_ } | ForEach-Object { $want[$_.Trim()] = $true }
$dst = $shell.Namespace($Dest)
$items = @($folder.Items() | Where-Object { $want.ContainsKey($_.Name) })
$i = 0
foreach ($it in $items) {
  $i++
  $target = Join-Path $Dest $it.Name
  if (Test-Path $target) { continue }
  $size = [int64]$it.ExtendedProperty('System.Size')
  $dst.CopyHere($it, 4 + 16 + 1024)
  $t = 0
  while ($t -lt 1800) {
    Start-Sleep -Milliseconds 500; $t++
    if ((Test-Path $target) -and ((Get-Item $target).Length -ge $size)) { break }
  }
  if ($i % 20 -eq 0) { "copied $i / $($items.Count)" }
}
"done: $($items.Count) requested, $((Get-ChildItem $Dest -File).Count) files in $Dest"

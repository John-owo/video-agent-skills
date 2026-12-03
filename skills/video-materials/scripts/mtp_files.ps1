param([string]$Device, [string]$SubPath, [string]$OutCsv, [int]$Recurse = 0)
# Export file list (name, size, date) of an MTP folder to CSV. Read-only.
$shell = New-Object -ComObject Shell.Application
$dev = $shell.Namespace(17).Items() | Where-Object { $_.Name -eq $Device } | Select-Object -First 1
$folder = $dev.GetFolder
foreach ($part in ($SubPath -split '\\' | Where-Object { $_ })) {
  $folder = ($folder.Items() | Where-Object { $_.Name -eq $part } | Select-Object -First 1).GetFolder
}
$rows = New-Object System.Collections.Generic.List[object]
function Walk($f, $rel) {
  foreach ($it in $f.Items()) {
    if ($it.IsFolder) { if ($Recurse) { Walk $it.GetFolder "$rel$($it.Name)\" }; continue }
    $dt = $null
    foreach ($p in 'System.Photo.DateTaken','System.Media.DateEncoded','System.DateModified','System.DateCreated') {
      try { $v = $it.ExtendedProperty($p); if ($v) { $dt = [datetime]$v; $src = $p; break } } catch {}
    }
    $size = $null; try { $size = [int64]$it.ExtendedProperty('System.Size') } catch {}
    $rows.Add([pscustomobject]@{ Folder = "$SubPath\$rel".TrimEnd('\'); Name = $it.Name; Size = $size; Date = if ($dt) { $dt.ToString('yyyy-MM-dd HH:mm:ss') } else { '' }; DateSrc = $src })
  }
}
Walk $folder ''
$rows | Export-Csv -NoTypeInformation -Encoding UTF8 $OutCsv
"$SubPath -> $($rows.Count) files"

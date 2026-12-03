param([string]$Device = '', [string]$SubPath = '', [int]$Depth = 1)
# List folders/files on an MTP device via Shell.Application (read-only).
$shell = New-Object -ComObject Shell.Application
$pc = $shell.Namespace(17)
$dev = $pc.Items() | Where-Object { $_.Name -eq $Device } | Select-Object -First 1
if (-not $dev) { "device not found; available:"; $pc.Items() | ForEach-Object Name; exit 1 }
$folder = $dev.GetFolder
foreach ($part in ($SubPath -split '\\' | Where-Object { $_ })) {
  $next = $folder.Items() | Where-Object { $_.Name -eq $part } | Select-Object -First 1
  if (-not $next) { "not found: $part ; children:"; $folder.Items() | ForEach-Object Name; exit 1 }
  $folder = $next.GetFolder
}
function Walk($f, $prefix, $d) {
  foreach ($it in $f.Items()) {
    if ($it.IsFolder) {
      $n = @($it.GetFolder.Items()).Count
      "[D] $prefix$($it.Name)  ($n items)"
      if ($d -gt 1) { Walk $it.GetFolder "$prefix$($it.Name)\" ($d - 1) }
    }
  }
}
Walk $folder '' $Depth

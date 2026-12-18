param(
  [Parameter(Mandatory=$true)][string]$Out,
  [Parameter(Mandatory=$true)][string]$StopFile,
  [int]$IntervalMs = 1000
)
$ErrorActionPreference = "SilentlyContinue"
$dir = Split-Path -Parent $Out
if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
if (Test-Path $StopFile) { Remove-Item $StopFile -Force }
"t_s,gpu_3d,gpu_compute,gpu_copy,vram_ded_mb,ram_avail_mb" | Set-Content -Path $Out -Encoding ascii
$sw = [Diagnostics.Stopwatch]::StartNew()
$paths = @(
  '\GPU Engine(*)\Utilization Percentage',
  '\GPU Adapter Memory(*)\Dedicated Usage',
  '\Memory\Available MBytes'
)
while (-not (Test-Path $StopFile)) {
  $t = [math]::Round($sw.Elapsed.TotalSeconds, 1)
  $g3 = 0.0; $gc = 0.0; $gcp = 0.0; $vram = 0.0; $ram = 0.0
  $s = (Get-Counter -Counter $paths -ErrorAction SilentlyContinue).CounterSamples
  if ($s) {
    $eng = @($s | Where-Object { $_.Path -like '*GPU Engine*Utilization*' })
    $g3  = [math]::Round((($eng | Where-Object { $_.InstanceName -like '*engtype_3D*' }      | Measure-Object -Property CookedValue -Sum).Sum), 1)
    $gc  = [math]::Round((($eng | Where-Object { $_.InstanceName -like '*engtype_Compute*' } | Measure-Object -Property CookedValue -Sum).Sum), 1)
    $gcp = [math]::Round((($eng | Where-Object { $_.InstanceName -like '*engtype_Copy*' }    | Measure-Object -Property CookedValue -Sum).Sum), 1)
    $mem = @($s | Where-Object { $_.Path -like '*GPU Adapter Memory*Dedicated*' })
    $vram = [math]::Round((($mem | Measure-Object -Property CookedValue -Sum).Sum) / 1MB, 0)
    $ram  = [math]::Round((($s | Where-Object { $_.Path -like '*Memory*Available MBytes*' } | Select-Object -First 1).CookedValue), 0)
  }
  "$t,$g3,$gc,$gcp,$vram,$ram" | Add-Content -Path $Out -Encoding ascii
  Start-Sleep -Milliseconds $IntervalMs
}

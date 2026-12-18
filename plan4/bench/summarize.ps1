param(
  [string]$DataDir = "C:\plan4\bench\data"
)
# Summarise per-run GPU/RAM CSVs written by monitor.ps1.
# High-VRAM window = rows whose vram_ded_mb is within 5% of the run's peak;
# GPU compute stats are taken over that window with 5 s trimmed at each end.
$rows = @()
foreach ($f in Get-ChildItem $DataDir -Filter "*_gpu.csv" | Sort-Object Name) {
  $tag = $f.Name -replace "_gpu\.csv$", ""
  $csv = Import-Csv $f.FullName | ForEach-Object {
    [pscustomobject]@{ t=[double]$_.t_s; gc=[double]$_.gpu_compute; g3=[double]$_.gpu_3d; vr=[double]$_.vram_ded_mb; rm=[double]$_.ram_avail_mb }
  }
  if (-not $csv) { continue }
  $peak = ($csv.vr | Measure-Object -Maximum).Maximum
  $hi = $csv | Where-Object { $_.vr -ge $peak * 0.95 }
  $win = if ($hi.Count -ge 2) { $csv | Where-Object { $_.t -ge ($hi[0].t + 5) -and $_.t -le ($hi[-1].t - 5) } } else { $csv }
  if ($win.Count -eq 0) { $win = $hi }
  $gc = $win | ForEach-Object { $_.gc }
  $out = [pscustomobject]@{
    tag       = $tag
    rows      = $csv.Count
    dur_s     = ($csv | Measure-Object -Property t -Maximum).Maximum
    peak_vram = [math]::Round($peak)
    min_ram   = [math]::Round(($csv.rm | Measure-Object -Minimum).Minimum)
    high_from = [math]::Round($hi[0].t, 1)
    high_to   = [math]::Round($hi[-1].t, 1)
    n         = $win.Count
    gc_avg    = [math]::Round(($gc | Measure-Object -Average).Average, 1)
    gc_min    = [math]::Round(($gc | Measure-Object -Minimum).Minimum, 1)
    gc_max    = [math]::Round(($gc | Measure-Object -Maximum).Maximum, 1)
    idle_lt5  = @($gc | Where-Object { $_ -lt 5 }).Count
    low_lt50  = @($gc | Where-Object { $_ -lt 50 }).Count
  }
  $rows += $out
}
"tag,rows,dur_s,peak_vram,min_ram,high_from,high_to,n,gc_avg,gc_min,gc_max,idle_lt5,low_lt50"; $rows | ForEach-Object { "$($_.tag),$($_.rows),$($_.dur_s),$($_.peak_vram),$($_.min_ram),$($_.high_from),$($_.high_to),$($_.n),$($_.gc_avg),$($_.gc_min),$($_.gc_max),$($_.idle_lt5),$($_.low_lt50)" }

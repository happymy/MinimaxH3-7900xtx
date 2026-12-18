param(
  [Parameter(Mandatory=$true)][string]$ArgsLine,
  [string]$Tag = "comfyui"
)
$ErrorActionPreference = "Continue"
$conn = Get-NetTCPConnection -LocalPort 8188 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($conn) {
  & taskkill /PID $conn.OwningProcess /T /F 2>&1 | Out-Null
  Start-Sleep -Seconds 3
}
$pidFile = "C:\plan4\bench\logs\comfy.pid"
if (Test-Path $pidFile) {
  $old = (Get-Content $pidFile -ErrorAction SilentlyContinue | Select-Object -First 1)
  if ($old) { & taskkill /PID $old /T /F 2>&1 | Out-Null }
  Start-Sleep -Seconds 1
}
$py = "C:\plan4\plan4\ComfyUI\.venv\Scripts\python.exe"
$main = "C:\plan4\plan4\ComfyUI\main.py"
$log = "C:\plan4\bench\logs\$Tag.out.log"
$err = "C:\plan4\bench\logs\$Tag.err.log"
$core = @($main, "--port", "8188", "--output-directory", "C:\plan4\bench\output", "--preview-method", "none")
$extra = @()
if ($ArgsLine.Trim().Length -gt 0) { $extra = $ArgsLine.Trim() -split "\s+" }
$all = $core + $extra
$p = Start-Process -FilePath $py -ArgumentList $all -WorkingDirectory "C:\plan4\plan4\ComfyUI" -RedirectStandardOutput $log -RedirectStandardError $err -PassThru -WindowStyle Hidden
Set-Content -Path $pidFile -Value $p.Id -Encoding ascii
$ok = $false
for ($i = 0; $i -lt 90; $i++) {
  Start-Sleep -Seconds 2
  try {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:8188/system_stats" -TimeoutSec 3 -UseBasicParsing
    if ($r.StatusCode -eq 200) { $ok = $true; break }
  } catch {}
}
"START pid=$($p.Id) ready=$ok tag=$Tag args=$ArgsLine"
$probe = Select-String -Path $err -Pattern "sdpa-contiguous|SDPA contiguous|Enabled pinned|DynamicVRAM|loaded |Total VRAM" -ErrorAction SilentlyContinue | ForEach-Object { $_.Line.Trim() }
$probe | Select-Object -First 20

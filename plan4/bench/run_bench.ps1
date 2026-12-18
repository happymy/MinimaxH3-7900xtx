param(
  [Parameter(Mandatory=$true)][string]$Tag,
  [int]$Frames = 124,
  [int]$Steps = 8,
  [string]$Size = "864x480",
  [int]$Timeout = 5400,
  [string]$Seed = "",
  [string]$Workflow = ""
)
$ErrorActionPreference = "Continue"
$stop = "C:\plan4\bench\data\$Tag.stop"
$csv = "C:\plan4\bench\data\${Tag}_gpu.csv"
Remove-Item $stop -ErrorAction SilentlyContinue
Remove-Item $csv -ErrorAction SilentlyContinue
$mon = Start-Process -FilePath "powershell.exe" -ArgumentList "-NoProfile","-ExecutionPolicy","Bypass","-File","C:\plan4\bench\monitor.ps1","-Out",$csv,"-StopFile",$stop -PassThru -WindowStyle Hidden
Start-Sleep -Seconds 2
$pyArgs = @("C:\plan4\bench\run_case.py","--tag",$Tag,"--frames",$Frames,"--steps",$Steps,"--size",$Size,"--timeout",$Timeout,"--log","C:\plan4\bench\logs\$Tag.err.log")
if ($Seed.Trim().Length -gt 0) { $pyArgs += @("--seed",$Seed) }
if ($Workflow.Trim().Length -gt 0) { $pyArgs += @("--wf",$Workflow) }
& python @pyArgs 2>&1 | Tee-Object -FilePath "C:\plan4\bench\data\$Tag.out.txt" | Select-Object -Last 45
Set-Content -Path $stop -Value "1" -Encoding ascii
Start-Sleep -Seconds 2
try { Stop-Process -Id $mon.Id -Force -ErrorAction SilentlyContinue } catch {}
"log kept at C:\plan4\bench\logs\$Tag.err.log"
"RUN_DONE tag=$Tag"

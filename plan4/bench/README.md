# plan4/bench — ComfyUI 0.49.2 性能测试台

2026-12-18 升级 ComfyUI 0.49.2 后，用于找「全程不触发显存数据交换」的 480P/720P 最长档。
运行目录在 `C:\plan4\bench`（`data/` 数据、`logs/` 日志、`output/` 产物）；本目录是脚本、工作流与结果存档。

## 文件

| 文件 | 用途 |
|---|---|
| `monitor.ps1` | 定时采样 Windows 性能计数器：`GPU Engine(*)\Utilization Percentage`（按 3D/Compute/Copy 引擎求和）、`GPU Adapter Memory(*)\Dedicated Usage`（整卡，含桌面）、`Memory\Available MBytes` → CSV |
| `start_comfy.ps1` | `-ArgsLine "<额外启动参数>" -Tag <tag>`：杀掉 8188 监听进程，用 `ComfyUI\.venv\python.exe main.py --port 8188 --output-directory C:\plan4\bench\output --preview-method none <额外参数>` 后台启动，日志写 `logs\<tag>.out.log` / `.err.log`，轮询 `/system_stats` 直到就绪 |
| `run_bench.ps1` | `-Tag <tag> -Frames <n> -Steps <n> -Size <WxH> [-Workflow <json>] [-Timeout s]`：起 monitor → 调 `run_case.py` → 停 monitor；落到 `data\<tag>.json` / `data\<tag>_gpu.csv` / `data\<tag>.out.txt` |
| `run_case.py` | `run_bench` 的 python 部分：改基准工作流的尺寸/帧数/步数/seed，复用 `plan4\bat\multisegment\gen_sulphur_multisegment-4b.py` 的 `free_vram/submit/wait`，`--wf` 可换工作流，`--log` 指向本次 ComfyUI 日志并解析加载/卸载/进度行 |
| `summarize.ps1` | 汇总 `*_gpu.csv`：按「峰值 VRAM 的 95% 以上」定义高显存窗口（首尾各裁 5 s），统计 Compute 均值/最低/最高、`<5%` 空闲样本、`<50%` 低负载样本、峰值 VRAM、最低可用 RAM |
| `workflows/sulphur_t2v_8b_heretic_turbo_ctx107_22.json` | `sulphur_t2v_8b_heretic_turbo.json` 副本：`1c` LoRA 后插 `MiniMaxH3ContextWindows`（`context_length=107`、`context_overlap=22`、`fuse_method=pyramid`、`freenoise=true`、`sequential_steps=0`、`carry_frames=5`）；`BasicGuider`/`BasicScheduler` 的 model 接 `1d` |
| `workflows/sulphur_t2v_8b_heretic_turbo_ctx124_5.json` | 同上，`context_length=124`、`context_overlap=5`（3/4 窗快档，接缝画质待验收） |
| `results/` | 各 tag 的 `json` / `_gpu.csv` / `.out.txt` 副本 |

## 测试规则（必须遵守）

1. **判据先定**：「不交换」= 三条同时成立——`loaded completely … full load: True`、采样期无 `<50%` GPU 低谷（也无 `<5%` 空闲）、s/it 随帧数接近线性。仅 init `full load: True` 不算通过（E3 480P 362f 运行期仍交换）。
2. **1–2 步短测**：`-Steps 1|2` 即可判断 full/partial 与单步耗时；全程 = 固定开销 + 步数 × s/it 外推。不要为看边界跑满 8 步；只有要成片/画质验收才跑满。
3. **先拟合边界**：`usable` 与帧数线性——480P：`usable ≈ 23446 − 26.32 × frames`；720P：`usable ≈ 23386 − 59.47 × frames`；要求 `usable ≥ 11322.39`；帧数取 `17n+5` 网格。先算最大合法帧，再对边界与下一档做 1–2 步短测。
4. **一次只跑一个任务**：同一 8188 只能有一个 tag。启动前确认上一条 `run_case.py`/`monitor.ps1`/ComfyUI 都已退出；禁止把多个 `start_comfy.ps1`+`run_bench.ps1` 串成一条长后台命令（被中断后后续任务仍会提交，污染日志/监控）；多档短测逐条发，前一条 `RUN_DONE` 后再起下一条。
5. **日志/监控按 tag 独立**：`monitor.ps1` 只记录整卡指标，两个任务重叠会互相污染（见 F3 与 G2 的 `F3_gpu.csv` 混段）；不同时启动两个 ComfyUI。

## 已实测结果速查

基准：480P = 864×480，720P = 1280×736，turbo 8 步，生产 B 配置启动参数：
`--enable-dynamic-vram --disable-pinned-memory --fp16-intermediates --disable-smart-memory --cache-none --use-ck-attention --preview-method auto`
（`--preview-method auto` 的采样预览显示在自定义采样器 `SamplerCustomAdvanced` 节点上，不是 `SaveVideo`；bench 测试台的 `start_comfy.ps1` 固定加 `--preview-method none` 排除预览干扰，下表数据均在该条件下测得。）

| 分辨率 | 不交换边界 | 工作流 | 加载 | 耗时 | 越界下一档 |
|---|---|---|---|---|---|
| 864×480 | **447 帧（18.62 s）** | `ctx124_5`（4 窗） | full 11682.59 MB | **606.2 s 实测**（H3 8 步成片；2 步外推 597 s） | 464 帧 partial，offload 103.73 MB |
| 1280×736 | **192 帧（8.0 s）** | `ctx107_22`（2 窗） | full 11967.86 MB | 641.6 s 实测（70.19 s/it） | 226 帧 partial，offload 1602 MB |

480P 362 帧三档对比：无窗 E3 运行期交换（44 s `<50%`）、`ctx124/overlap39` 4 窗 588.6 s 无交换、`ctx124/overlap5` 3 窗外推 ~458 s。
H3 为 447 帧 8 步成片：VRAM 峰值 20417 MB、GPU 均值 95.4% / 最低 74.8%、`<50%` 0、成片 447 帧 / 18.625 s（`C:\plan4\bench\output\video\Sulphur_H3_00016_.mp4`，接缝拼图 `C:\plan4\bench\output\H3_seam_check\`）；`results/` 已收 H3 数据。
完整数据与结论见 `../0.49.2-性能测试-2026-12-18.md`。生产档（16 条：4 任务 × turbo 8 / 标准 20 步 × 2 预设）在 `../long/`，见 `../long/README.md`。

## 用法（PowerShell）

```powershell
# 启动（B 配置）
& C:\plan4\bench\start_comfy.ps1 -ArgsLine "--enable-dynamic-vram --disable-pinned-memory --fp16-intermediates --disable-smart-memory --cache-none --use-ck-attention" -Tag mytest

# 边界短测：480P 447 帧 2 步 + ContextWindows 124/5
& C:\plan4\bench\run_bench.ps1 -Tag mytest -Frames 447 -Steps 2 -Size 864x480 -Workflow C:\plan4\bench\workflows\sulphur_t2v_8b_heretic_turbo_ctx124_5.json

# 720P 192 帧 + ContextWindows 107/22
& C:\plan4\bench\run_bench.ps1 -Tag mytest2 -Frames 192 -Steps 2 -Size 1280x736 -Workflow C:\plan4\bench\workflows\sulphur_t2v_8b_heretic_turbo_ctx107_22.json

& C:\plan4\bench\summarize.ps1
```

注意：
- `-Size` 用 `WxH`（如 `864x480`、`1280x736`）。
- 重启 ComfyUI 后先看 `/system_stats` 的 `argv` 非空再提交（启动脚本已等 200）。
- 脚本里的 `C:\plan4\...` 路径是本机固定的；换路径需改 `monitor.ps1/run_case.py/start_comfy.ps1` 内的常量。
- GPU 利用率是整卡各进程之和：Compute 求和 >100% 是多个引擎实例叠加，不是错误；Dedicated Usage 含系统桌面占用。
- 同提示词 + 固定 seed 二次执行 `<1 s` 说明命中图缓存，该次测试作废；用 `--cache-none` 并空跑前先 `/free`。

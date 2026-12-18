# plan4/long — 长片档（带 ContextWindows，单独一套）

ComfyUI 0.49.2 + RX 7900 XTX 24GB 上「不触发显存交换」的 480P/720P 最长档。
本目录独立一套，不改 `API_workflows/`、`workflows/`、`bat/run_workflow.py` 等老版本。

## 工作流矩阵（16 条 API + 16 张 UI）

4 任务 × 2 步数档 × 2 预设；编码器统一 `8b_heretic`（与 447 帧边界实测同档）。

| 预设 | 分辨率 | 帧数 / 时长 | 窗口 | 加载（B 配置） | 6 步（外推，未实测） | turbo 8 步 | 标准 20 步（无 turbo，外推） |
|---|---|---:|---|---|---:|---:|---:|
| `480p447` | 864×480 | **447 / 18.62 s** | `ctx124/overlap5` 4 窗 | full 11682.59 MB | **~471 s（~7.9 min）** | **606.2 s 实测**（H3 8 步成片） | ~1352 s（~22.5 min，未实测） |
| `720p192` | 1280×736 | **192 / 8.0 s** | `ctx107/overlap22` 2 窗 | full 11967.86 MB | **~501 s（~8.4 min）** | 641.6 s 实测（G2） | ~1484 s（~24.7 min，未实测） |

- 任务：`t2v` / `i2v` / `flf2v` / `ref2v`（与 `plan4/API_workflows/` 同构；`i2v` 首帧、`flf2v` 首尾帧、`ref2v` 参考图经 LoadImage + `MiniMaxH3AddGuide` 接入）。
- 命名：`sulphur_<task>_8b_heretic[_turbo]_<preset>.json`；`_turbo` = 8 步（带 Turbo LoRA，节点 `1c`）；无 `_turbo` = 标准 20 步（无 LoRA）。
- 耗时模型（同 s/it 线性）：`固定开销 + 步数 × s/it`；480P 固定开销 94.1 s、62.88 s/it（H1 2 步 `219.84 − 2×62.88`）；720P 80.1 s、70.19 s/it（G2 8 步 `641.6 − 8×70.19`）。
- 由此：6 步 480P `94.1 + 6×62.88 ≈ 471 s`、720P `80.1 + 6×70.19 ≈ 501 s`；20 步 480P `94.1 + 20×62.88 ≈ 1352 s`、720P `80.1 + 20×70.19 ≈ 1484 s`。6 步与 20 步均为外推、未实测，20 步无实测成片。
- **6 步当前不可直接跑**：`run_long.py --steps` 只接受 `8`/`20`（`STEPS = {8: "turbo", 20: ""}`），要跑 6 步须加一档映射并生成对应工作流；turbo LoRA 按 8 步蒸馏，6 步画质未验证。
- 越界即 `loaded partially`（offload）：464 帧 480P 103.73 MB；226 帧 720P 1602 MB。
- 边界拟合：480P `usable ≈ 23446 − 26.32 × frames`；720P `usable ≈ 23386 − 59.47 × frames`（权重 11322.39 MB，帧数 `17n+5` 网格）。

## 启动参数（必须，B 配置）

ComfyUI 启动参数里**不要有 `--reserve-vram 6`**，并保留 `--use-ck-attention`：

```
--enable-dynamic-vram --disable-pinned-memory --fp16-intermediates --disable-smart-memory --cache-none --use-ck-attention --preview-method auto
```

- 缺 `--use-ck-attention` 会慢约 70%。
- 带 `--reserve-vram 6` 会少约 5.4 GB usable，长片直接 partial load。
- `--preview-method auto` 开启采样预览（latent2rgb 缩略图）：画面显示在**自定义采样器（`SamplerCustomAdvanced`）**节点上，不是 `SaveVideo`；0.49.2 默认 `none`，缺了它采样期无预览。bench 测试台故意用 `none` 排除干扰。
- 不移植旧 step0 卸载钩子（0.49.2 原版 `latent_preview.py` 无钩子，当前路线不交换，不需要）。

## 文件

| 文件 | 用途 |
|---|---|
| `API_workflows/sulphur_<task>_8b_heretic[_turbo]_<preset>.json` | 16 条 API 图（`480p447` = 864×480×447 + `ctx124/5`；`720p192` = 1280×736×192 + `ctx107/22`） |
| `workflows/` | 同名 16 张 UI 工作流（可拖进 Comfy Desktop 编辑预览，节点位置未手工整理） |
| `make_long.py` | 生成上面 16 条 API + 16 张 UI：只读复用 `plan4/API_workflows/` 基准图，插入 `MiniMaxH3ContextWindows`（节点 `1d`）；需要 ComfyUI 在线读 `/object_info` |
| `run_long.py` | 提交器：选预设/任务/步数 → 上传图片 → 覆盖提示词/seed → 提交 → 下载并保存 mp4 |
| `run_long.bat` | 通用入口（直接透传 `%*`） |
| `run_<task>_<turbo\|20step>_<480p447\|720p192>.bat` | 16 个专用入口（4 任务 × 2 步数档 × 2 预设），固定 preset/task/steps 并透传 `%*`（`--image` / `--last-image` / `--out` / `--seed` 等） |
| `make_bats.py` | 生成上面 16 个专用 bat（UTF-8 无 BOM + CRLF，可重复运行；不需要 ComfyUI 在线） |

## 用法

```powershell
# 480P 447 帧 T2V（默认 turbo 8 步，实测约 10 分钟）
python run_long.py 480p447 --prompt-file C:\plan4\bat\prompt.txt --out out_t2v.mp4

# I2V / REF2V 需要 --image
python run_long.py 480p447 --task i2v --image first.png
python run_long.py 720p192 --task ref2v --image ref.png

# FLF2V 需要首帧 --image + 尾帧 --last-image
python run_long.py 480p447 --task flf2v --image first.png --last-image last.png

# 标准 20 步（不带 turbo，无 LoRA）
python run_long.py 480p447 --task ref2v --image ref.png --steps 20 --out out_ref2v_20step.mp4

# 只跑预设的默认组合（T2V + turbo 8 步）
python run_long.py 720p192

# 专用 bat（双击或命令行；固定任务/步数/预设，追加参数透传给 run_long.py）
.\run_t2v_turbo_480p447.bat
.\run_flf2v_20step_720p192.bat --image first.png --last-image last.png --out out.mp4
```

- `--steps`：`8`（默认，Turbo LoRA）= 8 步；`20` = 标准 20 步（不带 turbo）。两者分别对应带/不带 `_turbo` 的工作流文件。**不支持 6 步**（外推 480P ~471 s / 720P ~501 s，未实测；要跑需加一档映射并生成工作流）。
- `--image` / `--last-image` 经 `gs.upload_image` 传到 ComfyUI `input/` 后写入 LoadImage；`i2v`/`ref2v` 缺 `--image`、`flf2v` 缺首尾帧会直接报错退出。
- 提示词仍由 `--prompt-file` 指定（默认 `C:\plan4\bat\prompt.txt`，文件必须存在且非空）。
- `--seed` 省略时随机；`--out` 省略时输出到当前目录 `sulphur_long_<task>_<preset>_<steps>step_<seed>.mp4`。
- `--workflow <json>` 可覆盖默认选中的 API 工作流。
- 实机同步位置：`C:\plan4\long\`（与仓库同结构，含 16 个专用 bat 与 `make_bats.py`）。`run_long.py` 依赖 `C:\plan4\bat\multisegment\gen_sulphur_multisegment-4b.py` 的 API 复用函数。
- 提交前确认 ComfyUI 已按上面的启动参数启动（`/system_stats` 的 `argv` 非空且含 `--use-ck-attention`、`--preview-method auto`、无 `--reserve-vram`）。

## 判据与已知限制

- 「不交换」= `loaded completely … full load: True` + 采样期 GPU 无 `<50%` 低谷/`<5%` 空闲 + s/it 与帧数线性；仅 init `full load` 不够。
- **已验证**：`t2v / turbo / 480p447` 8 步成片 H3（`C:\plan4\bench\output\video\Sulphur_H3_00016_.mp4`，864×480 / 447 帧 / 18.625 s，full 11682.59 MB，606.2 s，VRAM 峰值 20417 MB，采样期无低谷）；`720p192` 边界由 G2（t2v turbo 8 步）实测 641.6 s，尚未出成片。接缝画质待人工看片：447 帧档用 `overlap=5` 仅 2 个 latent 帧重叠，拼图在 `C:\plan4\bench\output\H3_seam_check\`（3 张）；若可见接缝退保守 `ctx124/overlap39` 并重测（480P 362 帧保守档 588.6 s）。
- **冒烟**：`flf2v / 无 turbo（20 步模板）/ 480p447` 1 步跑通：日志 `loaded completely; 11531.85 MB usable, 11322.39 MB loaded, full load: True`（`C:\plan4\bench\logs\H3.err.log` 末尾）、ComfyUI `Prompt executed in 165.87 seconds`（客户端 170.4 s），输出 447 帧 / 18.625 s（`Sulphur_H3_00017_.mp4`）。验证非 turbo + 首尾帧 + 447 帧模板可提交并 full load 出片；1 步不用于推算 20 步耗时（`56.31 s/it` 含首次 Model Initialization），20 步耗时仍按上表外推。
- **未逐一实跑**：其余任务（i2v/flf2v/ref2v）与 20 步非 turbo 档为同构副本，除 flf2v 非 turbo 1 步冒烟外仅做了结构校验（尺寸/帧数/步数/节点连线/UI 链接）；20 步耗时是外推值，首次实跑前按 1–2 步短测复核。
- 完整实验数据见 `../0.49.2-性能测试-2026-12-18.md`；测试台见 `../bench/README.md`。

# Sulphur 3 省显存部署总结（plan4）

> **2026-12-18 更新（ComfyUI 0.49.2）**：环境已升级到 0.49.2；启动参数改为 §3 的 B 配置（去掉 `--reserve-vram 6`，显式带 `--enable-dynamic-vram --disable-pinned-memory`，并带 `--preview-method auto` 开启采样预览——画面显示在自定义采样器 `SamplerCustomAdvanced` 节点上，不是 `SaveVideo`）；480P/720P 不交换边界实测 **447 帧（18.62 s，8 步成片 H3 实测 606.2 s）/ 192 帧（8.0 s，641.6 s）**（Turbo 8 步 + ContextWindows；耗时预测 6/8/20 步 = 480P 471 / 606.2 / 1352 s、720P 501 / 641.6 / 1484 s，仅 8 步实测，6 步 `--steps` 不支持）；旧 step0 钩子不移植。详见 `0.49.2-性能测试-2026-12-18.md` 与 §10，生产档 `long\`（16 条：4 任务 t2v/i2v/flf2v/ref2v × turbo 8 步 / 标准 20 步 × 2 预设）。后文 §3/§9 的 0.46.3 环境与 226/90 帧上限是 2026-11-29 历史记录。

## 1. 目标

在独立的 `C:\plan4` 环境部署 **SulphurAI/Sulphur-3**，尽量压低 24 GB 卡（7900XTX）的显存占用，
沿用 plan1 的 20 步链形态，但采样参数按 S3 官方改为 `euler` + `shift 12/3`（见 §9.5）。

## 2. 定位：plan4 是 plan1 的去审查增强版，与 plan1/plan3 不是替代关系

**plan4 = plan1（原生 H3 20 步线）换成 Sulphur 3（H3 的 uncensored full fine-tune）**，
采样范式与 plan1 同类（标准 20 步），只是去掉内容过滤。三条线并存、各有用途：

| 线 | 模型 | 定位 |
|---|---|---|
| plan1 | 原生 MiniMax H3（20 步） | 基准线、对照线 |
| plan3 | HyperFlow H3 Flash（6 步蒸馏） | **快档**：短片最快（480P 5 s ≈ 97 s） |
| plan4 | Sulphur 3（20 步 / Turbo 8 步） | **plan1 的去审查增强**：无内容过滤，长片余量大 |

不要混用三者的模型清单、schedule、工作流——它们不是同一条线的升级，是三条并行线。

## 2b. 关键判断：为什么不是 plan3 那套

| 事实 | 依据 |
|---|---|
| Sulphur 3 是 MiniMax H3 的 full fine-tune，标准非 Turbo | `SulphurAI/Sulphur-3` model card：「run it like any regular MiniMax H3 model」 |
| plan3 的 4 条 H3 工作流锁死 `HyperFlowSigmas=6 / euler / CFG 1` | `plan3\HyperFlow-H3-Flash-GGUF-部署总结.md` §4.4 |
| 套 HyperFlow schedule 到 Sulphur 上是「不报错，白跑 5 分钟」 | 同上，「改了不报错，只是白跑」 |
| plan1 的 20 步链与 Sulphur 逐项吻合 | `plan\bat\multisegment\gen_h3_multisegment.py` L59-77 |

结论：**模型与工作流走 plan1 形态，环境用 plan3 内核**。HyperFlow 快档继续留在 plan3，两者互补。

## 3. 环境（`C:\plan4\plan4`）

来自 `D:\localAI\plan3\Comfy-Desktop\ComfyUI-Installs\ComfyUI` 的独立副本，
`manifest.json` 基线 `v0.42.1-env1`：

| 项 | 值 |
|---|---|
| Python | 3.13.12（`.venv`） |
| torch | 2.12.0+rocm7.14.0 |
| torchvision / torchaudio | 0.27.0 / 2.11.0+rocm7.14.0 |
| 内核基线 | manifest 声明 v0.42.1（`63be2f9b`），2026-11-26 实机 `comfyui_version.py` = 0.46.3；**2026-12-18 升级为 0.49.2**（见 §10） |
| comfy-kitchen / comfy-aimdo | 0.2.41 / 0.6.0（0.46.3 时；manifest 基线 0.2.39 / 0.5.6）；**0.49.2 起 0.2.44 / 0.6.2** |
| 模型根目录 | `C:\plan4\plan4\ComfyUI\models`（原生，不用 Desktop 的 Shared yaml） |

**用 Comfy Desktop 启动器启动**（不是命令行直跑 `main.py`），在 Desktop 的启动参数框填推荐参数。

**2026-12-18 起（ComfyUI 0.49.2）B 配置**：
```
--enable-dynamic-vram --disable-pinned-memory --fp16-intermediates --disable-smart-memory --cache-none --use-ck-attention --preview-method auto
```
（`--preview-method auto` 开启采样预览（latent2rgb 缩略图，显示在自定义采样器 `SamplerCustomAdvanced` 节点上，不是 `SaveVideo`；不占权重显存）；0.49.2 默认 `none` 会无预览。**不要 `--reserve-vram 6`**。）
0.49.2 实测：去掉 `--reserve-vram 6` 让 usable 14,738.50 → 20,182.50 MB；`--disable-pinned-memory` 保留（pinned 无收益且 RAM 更紧）；关 CK 慢约 70%。见 `0.49.2-性能测试-2026-12-18.md`。

**历史（2026-11-26，0.46.3 内核）**：启动参数为
```
--enable-manager --use-ck-attention --preview-method auto \
--disable-smart-memory --cache-none --fp16-intermediates
```
- 当时**不加** `--enable-dynamic-vram`：ROCm 7.14+ 已默认开启（plan3 §3 实测）。
- 当时**不加** `--fast-disk` / `--reserve-vram` / `--disable-pinned-memory`：plan3 实测后两条会把 usable 从 15,299 MB 压到 9,634 MB；0.49.2 起改为显式带 `--enable-dynamic-vram --disable-pinned-memory`。

Desktop 实际用 `ComfyUI\.venv\Scripts\python.exe` 跑内核（启动日志已确认）。
`ComfyUI-GGUF` 依赖的 `gguf` 包原先缺失，已装进该 `.venv`：**gguf 0.19.0**
（清华镜像 403，改用阿里云镜像 `https://mirrors.aliyun.com/pypi/simple/`）。

- `--preview-method auto` 落到 latent2rgb 缩略图，对 latent 做小矩阵乘，不占权重显存。

## 4. 模型清单（全部落在 `models\` 对应子目录）

| 用途 | 文件 | 字节数 | 来源 | 状态 |
|---|---|---:|---|---|
| DiT | `diffusion_models/Sulphur-3-Q4_K_M.gguf` | 11,564,180,576 | `Abiray/Sulphur-3-GGUF`（hf-mirror） | 已就位 |
| TE | `text_encoders/qwen3-vl-4b-heretic-Q4_K_M.gguf` | 2,497,281,696 | plan1 复制 | 已就位 |
| 投影矩阵 | `clip_projections/mmh3-4b-ClipProj-v3.1.safetensors` | 26,256,128 | plan1 复制 | 已就位 |
| 视频 VAE | `vae/minimax_h3_video_vae_int8_convrot.safetensors` | 2,811,065,184 | `Comfy-Org/MiniMax-H3`（hf-mirror） | 已就位 |
| 音频 VAE | `vae/minimax_h3_audio_vae_fp32.safetensors` | 605,254,808 | plan1 复制 | 已就位 |
| 8B TE | `text_encoders/qwen3vl_8b_int8_convrot.safetensors` | 9,350,798,360 | plan3 复制 | 已就位 |
| 8B heretic TE | `text_encoders/qwen3-vl-8b-heretic-1.3.0_int8_convrot.safetensors` | 10,979,853,342 | plan3 复制 | 已就位 |
| 8B 投影 | `clip_projections/mmh3-8b-ClipProj-v3.1.safetensors` | 41,990,896 | plan1 复制 | 已就位 |

4B TE 走 `CLIPLoaderGGUF` 单文件加载，24 条工作流均未引用 mmproj；2026-11-29 已删除视觉塔
`qwen3-vl-4b-heretic.mmproj-f16.gguf`（省 836 MB）。

**为什么不去 32B**：Sulphur 官方推荐 Qwen3-VL-32B（Q4 GGUF 14.6 GB / NVFP4 15.7 GB / INT8 27.1 GB），
24 GB 卡同时装 32B TE + 11.6 GB DiT 不可能。ClipProj 的 4B/8B 投影是本机唯一可行路径；
ClipProj v3.1 基准（297 次语音 + 405 次图像渲染）中 4B 与 8B 归一化后「分不开」。

## 5. 自定义节点

| 节点 | 来源 | 用途 |
|---|---|---|
| `ComfyUI-GGUF` | plan3（city96 原版，`6ea2651`） | `UnetLoaderGGUF`，读 Abiray 的 city96 格式 GGUF |
| `ComfyUI-ClipProj` | plan3（从旧环境复制，`c01ba8f` v0.1.4） | `ClipProjLoader`，4B TE + 矩阵投影到 32B 条件空间 |
| `ComfyUI-ForceUnloadBeforeDecode` | plan1 复制 | 采样后 / 解码前两段清场 |

**4B GGUF 必须拆成两段加载**：`ClipProjLoader` 用的是原生 `folder_paths`，看不到 `.gguf`
（API 实测 `clip_name` 列表为空）。脚本已改成 `CLIPLoaderGGUF`（读 4B GGUF）→ `ClipProjApply`（套 4B 矩阵）。

**已修的节点 bug**：4B 编码器走 `Qwen3_4B` 类（`llama.py`），没有 `preprocess_embed`；
`clipproj_nodes.py:202` 的 `install_video_blocks` 原先直接取该属性，T2V 首测报
`AttributeError: 'Qwen3_4B' object has no attribute 'preprocess_embed'`。
已改为 `getattr(tr, "preprocess_embed", None)`，缺失时跳过视频块 patch。
`shortcut: 4B 纯 T2V 不产生 image embed；I2V/R2V 需换 8B (boogu) 编码器`。

## 6. 脚本改动（`bat\gen_sulphur_multisegment-4b.py`）

从 `plan\bat\multisegment\gen_h3_multisegment.py` 复制，只改 3 处，其余逻辑（分段、
首帧续接、seed、`/free`）原样保留：

| 位置 | 原值 | 新值 |
|---|---|---|
| `GGUF_UNET` | `minimax_h3_fl2va_pruned-Q4_K_M.gguf` | `Sulphur-3-Q4_K_M.gguf` |
| `VIDEO_VAE` | `minimax_h3_video_vae_fp16.safetensors` | `minimax_h3_video_vae_int8_convrot.safetensors` |
| 节点 2 | `CCTechClipProjLoader`（3 输入） | `CLIPLoaderGGUF` + `ClipProjApply`（两段，见 §5） |

采样参数原为 `simple` / 20 步 / `res_multistep` / cfg 1.0；**现按 S3 官方修正为
`simple` / 20 步 / `euler` / `MiniMaxH3SigmaShift(12, 3)` / cfg 1.0**（见 §9.5）。
下表只列首测时的常量改动，S3 参数补丁由 `tools\apply_s3_params.py` 统一施加。
帧数 `max(5, round(秒×24))` 后对齐 `17k+5`，20 s → 481 帧（静默吸附，不报错）。

## 7. 省显存账

| 阶段 | 占用 | 依据 |
|---|---|---|
| 编码 | 4B TE ~3.6 GB + 矩阵 25 MB | plan1 §11.4 T1 实测 |
| 采样 | DiT Q4_K_M ~11.1 GB + 激活 | plan1 §11.10.7：`11186.65 MB loaded` |
| 解码 | 视频 VAE int8 2.81 GB + 音频 605 MB | 官方文件大小；`ForceUnloadBeforeDecode` 在解码前卸 DiT |

plan1 在 11.42 GB DiT 上跑通 480P/124 帧/20 步（370.6 s），Sulphur Q4_K_M 只多 0.18 GB，
可把 plan1 的显存与耗时实测当基线。

## 8. 未验证 / 风险

1. **step0 卸载已测（见 §9）**：显存确实释放，但 124 帧档净亏 15.2 s；只在接近显存墙的长片才值。
2. **Sulphur + Turbo LoRA 的二次蒸馏损失**未测。官方支持，但 Sulphur 团队自述
   「retraining a finished, CFG-distilled model was significantly harder」。
3. **20 s = 481 帧**在官方训练范围（124–362）之外；plan1 历史值 2391 s 是旧栈数据。
4. **720P × 10 s 与 ≥294 帧**未实测（720P × 5 s、480P × 5/10 s 已有实测，见 §9.6）；
   §9.4 表除 124/243 帧外仍是外推，甜点预测见 §9.7。
5. **12 张 UI 工作流**由 `make_workflows.py` 生成；仅 `sulphur_t2v_8b_heretic.json`
   经用户拖进 Desktop 实跑通过（2026-11-26），其余 11 张未逐张实点。

---

## 9. 首测、step0 A/B 与工作流资产（2026-11-26）

### 9.1 首测

| 项 | 值 |
|---|---|
| 配置 | 864×480 / 124 帧 / 20 步 / `simple` / `res_multistep` / cfg 1.0 / seed `3538674239439636468` |
| 耗时 | **315.3 s**（plan1 同参数 370.6 s，快 15%） |
| 产物 | `h3_multisegment_3538674239439636468.mp4`，用户目视确认正常 |
| 环境 | Comfy Desktop 0.46.3，argv 已确认 5 条启动参数全在 |

> 上表是**旧参数**下的结果（`res_multistep`、无 SigmaShift）。现资产已改 `euler` + shift 12/3，
> 315.3 s 不能直接当作新配置的耗时。

首测前修了三处：`CLIPLoaderGGUF` + `ClipProjApply`（4B GGUF 绕路）、
`install_video_blocks` 的 `getattr` 兜底（4B 无 `preprocess_embed`）、ffmpeg 9.0.2 → 9.1。

### 9.2 step0 卸 DiT 的 A/B

钩子来自 plan3 的无预览版 `step0_free.py`（只 hook `unload_all_models` + `soft_empty_cache`）。
这一组 A/B 同样是**旧参数**（`res_multistep`、无 SigmaShift）下的对照。

| 组 | 钩子 | 同 seed 耗时 | 现象 |
|---|---|---:|---|
| A | 无 | 315.3 s | 基线 |
| B | 装 | 330.5 s | 日志 `step0-free: unloaded models before step 1`，显存确实释放，慢 15.2 s（4.8%） |

**结论**：plan4 的 DiT 能卸载后搬回（city96 加载器不传 `disable_dynamic`，走默认 dynamic），
所以不像 plan3 那样卡死；但 124 帧档 headroom 本就够，卸载净亏 15 s。
它的价值只在接近显存墙的长片——不卸会掉进每步重搬权重的慢车道（×3 起步）。
钩子已于 2026-11-29 revert（无钩子状态），`step0_free.py --install` 可装回。

### 9.3 工作流与脚本资产

| 目录 | 内容 |
|---|---|
| `API_workflows/` | 24 条 `/prompt` inner graph：4 任务 × 6 档（含 Turbo 8 步） |
| `workflows/` | 同名 12 张 UI 图，可拖进 Desktop |
| `tools/make_workflows.py` | 读 `/object_info` 生成上述 24 个 JSON（需 ComfyUI 在线） |
| `tools/migrate_8b.py` | 从 plan1 移植 8 个 8B 脚本的一次性工具 |
| `tools/apply_s3_params.py` | 套 S3 官方采样参数（SigmaShift + Euler），幂等 |
| `bat/prompt_s3.json` | S3 官方结构化 JSON 提示词（推荐） |
| `bat/run_workflow.py` | 通用提交器，读任一 API 图，支持 12 种组合 |
| `bat/gen_sulphur_multisegment-4b.py` | 多段生成（首测脚本，4B 档） |
| `bat/gen_h3_{multisegment,ref2va,scenes,scenes_ref}-8b*.py` | 8 个 8B / 8B-heretic 脚本 |
| `bat/gen_extract_frames.py` / `gen_h3_qc_frames.py` / `free_vram.py` | 从 plan1 复制，ffmpeg 路径已修 9.1 |

4 条任务与原生节点：t2v 纯提示词；i2v 挂 `LoadImage → first_frame`；
flf2v 挂首尾两帧；ref2v 挂 `MiniMaxH3AddGuide(frame_idx=0, vae, image)`。
三档编码器：4B 用 `CLIPLoaderGGUF`（GGUF），8B / 8B-heretic 用 `CLIPLoader`（int8 safetensors, boogu），
都接 `ClipProjApply`。8B 选 plan3 的 int8_convrot 版而非 plan1 的 fp8 版——后者 staged 16,721 MB 超显存。
ref2va 脚本的两个 DiT 常量都指向主权重：官方 `s3_ref2va` 标注 not trained。

### 9.4 时长与耗时外推（480P 124/243 帧与 720P 124 帧为实测，其余外推）

依据：plan4 的新参数实测（480P 5 s = 320 s、10 s = 723 s，8B heretic + euler/shift/JSON）、
帧数指数 c≈1.21（由两点反推，低于 plan1 旧栈的 1.484）、
像素指数 b≈1.144（下界）、plan3 §7.8 的显存墙实测（plan4 DiT 比 HyperFlow 大 2.2 GB，墙只会更早）。

| 分辨率 | 帧数 | 视频时长 | 预计墙钟 | 判断 |
|---|---:|---:|---:|---|
| 864×480 | 124 | 5.17 s | **320 s（新参数实测）** | 稳 |
| 864×480 | 209 | 8.70 s | ~600 s | 推算稳 |
| 864×480 | 243 | 10.13 s | **723 s（新参数实测）** | 稳 |
| 864×480 | 294 | 12.25 s | ~1000–1200 s | 上限候选 |
| 864×480 | 345 | 14.38 s | ~23 min | 大概率跨墙 |
| 1280×720 | 124 | 5.17 s | **900 s（新参数实测）** | 稳 |
| 1280×720 | 158 | 6.58 s | ~1100 s | 边界 |
| 1280×720 | 243 | 10.13 s | ~1900 s+ | 跨墙，别试 |

跨墙判据是 s/it 与 `Model Initializing` 耗时（×3 起步），不是 `vram_free`（plan3 那档还剩 8.84 GB）。
要 20 s 走脚本的 4×5 s 分段（约 21 min），别单段 481 帧。

### 9.5 S3 官方工作流与提示词核对（2026-11-26）

核实 `SulphurAI/Sulphur-3` 仓库文件树与 `S3_ComfyUI.zip`：

- `S3_ComfyUI.zip` 只有 3 个文件：`__init__.py`、`corrector.py`、`example_workflow.json`，
  **是 corrector 的节点与示例图，不是主模型的生成工作流**。README 明确
  「run s3 as a regular MiniMax H3 model. That's all you need」。
- 仓库没有独立的 prompt skill 文件；但 `example_workflow.json` 的 note 写明 S3 pipeline
  用**结构化 JSON captions**（由 S3 的 prompt enhancer 生成），schema 为
  `subjects / objects / environment / camera / temporal / audio_context / salient_details`。
- 采样参数：CFG 1（guidance-distilled，negative prompt 在 CFG 1 下被忽略）、
  **Euler**、simple schedule、**shift_video 12 / shift_audio 3**。

此前 plan4 用的是 plan1 的 `res_multistep` 且无 SigmaShift 节点——不报错，但不是官方推荐路径。
已按官方修正：所有脚本与 24 条工作流插入 `MiniMaxH3SigmaShift(12, 3)`，sampler 改 `euler`；
`bat\prompt_s3.json` 按官方 schema 重写当前提示词（保留原 `prompt.txt` 供对照）。

`tools\apply_s3_params.py` 是幂等补丁；改动只在 plan4 资产内，未动 plan1/plan3。

**社区核实（2026-11-26 联网）**：S3 的提示词写法与 H3 确实不同：

| | Sulphur 3 (S3) | MiniMax H3 |
|---|---|---|
| 格式 | **JSON 结构化 caption** | 三段式文本字段 |
| 字段 | `subjects / objects / environment / camera / temporal / audio_context / salient_details` | `integrated_multimodal_description / overall_soundscape / non_diegetic_music` |
| 依据 | 官方 `example_workflow.json` + RunComfy 的 Sulphur 3 工作流 | MiniMax 官方基础模式指南、`h3-prompt-writing` skill |
| 专属 skill | **无**（仓库只有 corrector 节点 + 示例图） | `h3-prompt-writing` 已装 |

RunComfy 实操细节：`temporal` 写画面动作的顺序，`audio_context` 写对应声音，
`subjects` / `camera` / `environment` 分开写，别混成一段。

**Dynamic Prompts 坑**：ComfyUI 前端的 Dynamic Prompts 会把 JSON 的 `{}` 当成提示词语法**剥掉**——
在 UI 里直接粘贴 JSON 会损坏提示词；要原样保留必须走 API 提交，把 JSON 作为 text 字符串传给节点。
plan4 的 `run_workflow.py` / `gen_sulphur_multisegment-4b.py` 都是 `POST /prompt`，路径正确；
但若用 UI 工作流手贴 JSON，花括号会被吃掉。

社区没有公开的 S3 prompt enhancer 工具——官方 note 的「written by its prompt enhancer」
指训练时的内部工具。`bat\prompt_s3.json` 是按 schema 手写，非官方生成器产出。

**Corrector 暂不装**：`s3_corrector.safetensors` = 7,988,398,520 B（7.44 GiB），
官方 note 说 fp32 常驻约 8 GB（bf16 会改变输出）。24 GB 卡上 DiT 11.6 + 8B TE 9~11
+ 双 VAE 5.8 + corrector 8 会爆。官方也明确它是可选项，且对其他 H3 模型也有效。

**实机补充（2026-11-26）**：用户把 `workflows/sulphur_t2v_8b_heretic.json` 拖进 Desktop
实跑通过——这是 12 张 UI 工作流里第一张被实际点通的，证明生成的 UI 结构（含 SigmaShift 节点、
euler widget、links）可被 0.46.3 正确加载。其余 11 张尚未逐张实点。

### 9.6 plan4 vs plan1：同为 step 0 卸 DiT 的实测对比（2026-11-26）

用户新实测（均走 step 0 卸 DiT + 长提示词，20 步）：

| 配置 | plan1 | plan4 | 倍率 |
|---|---|---|---|
| 480P × 5 s（124 帧） | 435.7 s（8B heretic，预览开含 step0 卸 DiT，2026-10-23 新栈） | **320 s**（新参数 euler+shift+JSON，step0 卸 DiT）/ 330.5 s（旧参数） | 1.36x / 1.32x |
| 480P × 10 s（243 帧） | 40–45 min = 2400–2700 s（plan1 §10.6「最终基准」，旧栈、4B TE 时代） | **723 s**（8B heretic + euler/shift + S3 JSON） | **3.3–3.7x** |
| 720P × 5 s（124 帧） | 无 20 步严格实测；1280×736 / 8 步 / CK = 498 s（plan1 §10.6） | **900 s**（8B heretic） | 不可比 |

**plan1 卸载 DiT 的完整手测基线**（全部在 `plan\ComfyUI_MiniMaxH3_AMD_7900XTX_Plan.md`；
`plan\README.md` 只记机制经验「反复加载耗时 ≪ 爆显存代价」，从无时间数字——
git 全历史 `-S"435.7"` / `-S"370.6"` 在 README 上零命中）：

| 来源 | 配置 | 耗时 | 显存 / 卸载细节 |
|---|---|---|---|
| §10.4 5s 两轮 | 480P / 124 帧 / 20 步 | 573.67 s（26.60 s/it 恒定 + 解码 46.7 s） | 解码前卸 DiT 11,185.54 MB；采样前卸 TE 3,613.93 MB；加载时 usable 20,106 MB |
| §10.4 10s | 480P / 243 帧 | > 21 min 未完成 | usable 17,087 MB（比 5s 少 3 GB）→ 2× 激活吃光 headroom，换页 |
| §11.10.7 A | 480P / 124 帧 / 8B heretic / 新栈 | 435.7 s | 预览开含 step0 卸 DiT；DiT 11,186.65 MB loaded（可用 14,739 MB）；卸后驻留显著下降 |
| §11.10.7 B | 同上，预览关（失去 step0 卸载） | 370.6 s | A−B = 65.1 s = 4×16.3 s 预览解码开销 |
| §1 L32 20s | 480P / 481 帧 / light VAE | 2391.3 s（fp16 版 2459 s） | **step0 卸载后驻留 ≈19 G**（24 G 卡余 ~5 G），不再崩溃 |
| §10.6 最终基准 | 480P / 10 s / 20 步 / 长提示词 | 40–45 min | 优化到极致后（含卸载节点） |

plan1 自己的结论也是：**解码前卸 DiT 非常有效，采样前卸 TE 几乎无效**；
step0 卸载的价值在长片防爆显存，不在短片提速（A 跑反而比 B 慢 65.1 s）。

**口径**：plan1 的 step 0 卸载是预览解码的副作用（预览开 A 组），plan4 是
`step0_free.py` 的显式 hook——触发方式不同，但都在采样前释放 DiT。
上表倍率**不是同配置 A/B**：plan1 的 10 s 数据来自旧栈 + 4B TE；plan4 是新栈 0.46.3
+ 8B heretic int8 + `euler` + shift 12/3 + S3 结构化 JSON。差距混合了栈、编码器、
采样器、提示词四项变化，不能单独归因到某一项。

**可用的结论**：plan4 在 480P × 10 s 这一档把 plan1 的 40–45 分钟压到 723 s，
且这一档 plan1 曾判为「能跑但极限」（显存逼近红线）；plan4 的 720P × 5 s = 900 s
也低于 plan1 1344×768 / 124 帧的「>1260 s 未完成」下界（分辨率不完全相同，仅作参考）。

**用户观察（2026-11-26）**：plan1 与 plan4 的失败模式一致——只要 `Model Initializing`
没有把显存顶到系统开始换页/卡死，任务最终都能完成；但耗时随帧数呈几何增长
（帧数指数 c≈1.484，跨墙后 s/it 再 ×3 以上）。480P × 5 s 新参数实测 **320 s**
（同提示词、同工作流），比旧参数 330.5 s 略快，比 plan1 的 435.7 s 快 1.36x。

未测：720P × 10 s，以及 20 s 单段在 plan4 新参数下的耗时。

### 9.7 时长甜点预测（2026-11-26，外推）

依据三个实测点反推：帧数幂律 **c≈1.21**（480P 5 s=320 s → 10 s=723 s）、
像素指数 **b≈1.30**（同 5 s，480P 320 s → 720P 900 s）。plan3 的墙：
480P 345 帧边界 / 413 帧跨线、720P 243 帧跨线；plan4 DiT 比 HyperFlow 大 2.2 GB，墙只会更早。

| 分辨率 | 甜点时长 | 帧数（`17k+5`） | 预计耗时 | 依据 |
|---|---:|---:|---:|---|
| 864×480 | **8–10 s** | 209–243 | 600–723 s | 10 s 已实测；5→10 s 只慢 2.26x，边际 cost 仍可接受 |
| 1280×720 | **5 s** | 124 | 900 s（实测） | 10 s 大概率跨墙，别试 |

效率视角：480P 5 s = 64 s/视频秒、10 s = 72 s/视频秒；720P 5 s = 180 s/视频秒。
要 20 s 成片走 **4×5 s 分段 ≈ 1280 s**，比单段 20 s 外推的 ~1660 s 更省且更不易撞墙。

甜点定义 = 还没掉进「每步重搬权重」的慢车道、且每秒视频的边际成本未明显恶化的那一档。
甜点之上若要更长，用 plan3 §7.9 的 `MiniMaxH3ContextWindows` 切窗（激活按窗口计），需单独实测。

未实测：480P 8/12/15 s、720P 6.6 s 以上；甜点值是基于 3 个点的外推，不是实测结论。

### 9.8 Turbo LoRA 8 步实测（2026-11-29，耗时已测，显存峰值待补）

官方唯一推荐的加速方案已部署并跑通（详见 `bat\run_turbo_tests.md`）：
`minimax_h3_turbo_v4_step600_ema_comfy.safetensors`（779,858,240 B）装在 `models\loras\`，
标准 `LoraLoaderModelOnly` 接在 `MiniMaxH3SigmaShift` 之后，strength 1.0，步数 8。
seed `3538674239439636468`、长提示词、step0 钩子当时已装（现已 revert）：

| 配置 | 20 步基线 | 8 步 Turbo | 倍率 |
|---|---:|---:|---:|
| 480P × 5 s（124 帧） | 320 s | **180.2 s** | 1.78x |
| 480P × 10 s（243 帧） | 723 s | **330.3 s** | 2.19x |
| 720P × 5 s（124 帧） | 900 s | **410.6 s** | 2.19x |

⚠️ **上表 180.2 / 330.3 / 410.6 s 是用错 LoRA 的伪数据**：当时 `adaln` patch 全部失败
（见 `TurboLoRA-适配问题诊断.md`），只是"8 步 + 部分 LoRA"的结果，不代表真实收益。

**有效数据（换 pruned-adaln-port LoRA 后，用户实测，step0 关闭）**：

| 分辨率 | 帧数 | 耗时 | 上限 |
|---|---:|---:|---|
| 864×480 | 124 | **155 s** | — |
| 864×480 | 226 | **385 s** | 再长爆显存 |
| 1280×736 (720P) | 90 | **270 s** | 再长爆显存 |

对 20 步基线 480P×124=320 s 是 2.06x。720P 用 1280×736（H3 网格 32 倍数实用档）。
显存峰值仍未采集。step0 卸载已改为 **flag 文件开关**（钩子常驻 + `step0-flag.txt`），
当前 **flag=0（关）**；双击 `step0_free.bat` 开、`--off` 关，改文件下一个任务生效不用重启。
**用户明确**：step0 卸载是防爆显存卡死，不是提速——短片 +15 s 的对照不能否定长片价值。

> **2026-12-18 更新（0.49.2）**：上表 226/90 帧「再长爆」是 0.46.3 旧口径（无 ContextWindows、带 `--reserve-vram 6`）；0.49.2 + B 配置 + ContextWindows 下不交换边界为 480P **447 帧（18.62 s，8 步成片实测 606.2 s）**、720P **192 帧（8.0 s，641.6 s）**；旧 step0 钩子不移植。见 §10。

### 9.9 时长上限：以 plan1 同类推，不用 plan3（2026-11-29 更正）

plan3 是 HyperFlow 6 步蒸馏 + factorized DiT + `disable_dynamic=True`，
墙的位置不适用于 plan4 的标准 H3 DiT。改用 plan1 同类证据：

- plan1 §1 L32：480P 20 s（481 帧）在 step0 卸载下跑完 **2391 s**，驻留 19 G / 24 G 卡余 5 G，不再崩溃。
- plan1 §10.6：480P 10 s 加启动参数后从"爆显存"降级为"能跑但极限"。
- plan4 同类但 VAE 用 int8（省 2.4 G）+ 8 步，比 plan1 更宽裕。

Turbo 8 步线性模型：480P ≈ 24 s + 1.26×帧数；720P ≈ 24 s + 3.12×帧数。

| 分辨率 | 帧数 | 视频时长 | 预计耗时（Turbo 8 步） | 依据 |
|---|---:|---:|---:|---|
| 864×480 | 124 | 5.17 s | 180 s | 实测 |
| 864×480 | 243 | 10.13 s | 330 s | 实测 |
| 864×480 | 362 | 15.08 s | ~500 s | plan1 同类外推 |
| 864×480 | 481 | 20.04 s | ~620 s | plan1 20 s 跑完，8 步加速 |
| 1280×720 | 124 | 5.17 s | 411 s | 实测 |
| 1280×720 | 243 | 10.13 s | ~750 s | 同类外推 |
| 1280×720 | 362 | 15.08 s | ~1050 s | 外推，风险高 |

8 步帧数指数 c≈0.9（plan1 20 步是 1.484），固定开销占比大导致短片"亚线性"；
15 s 以上激活增长会重新主导，外推指数会回升。§9.7 的甜点值以本节为准。

> **2026-12-18 更新**：本节是 0.46.3 旧内核（无 ContextWindows、`--reserve-vram 6`）的外推，已被 0.49.2 实测取代；现行边界与耗时见 §10。

## 10. 2026-12-18 更新：ComfyUI 0.49.2 不交换边界

环境升级：ComfyUI 0.46.3 → **0.49.2**，comfy-kitchen 0.2.41 → **0.2.44**，comfy-aimdo 0.6.0 → **0.6.2**（torch 2.12.0+rocm7.14.0 不变）。`latent_preview.py` 升级为原版（旧 step0 钩子被覆盖，**不移植**；备份 `latent_preview.py.step0free.bak`）。`custom_nodes/comfyui-sdpa-contiguous` 已移除（CK 路径不生效）。

**B 配置启动参数**（见 `启动参数速查.md` §3）：
```
--enable-dynamic-vram --disable-pinned-memory --fp16-intermediates --disable-smart-memory --cache-none --use-ck-attention --preview-method auto
```
`--preview-method auto` 让采样预览显示在自定义采样器（`SamplerCustomAdvanced`）节点上（latent2rgb 缩略图，不是 `SaveVideo`；0.49.2 默认 `none` 无预览）。

**不交换判据（三条同时）**：`loaded completely … full load: True`；采样期 GPU 无 `<50%` 低谷、无 `<5%` 空闲；s/it 随帧数接近线性。仅 init `full load` 不算（E3 480P 362 帧 init full 但运行期交换 44 s）。

| 目标 | 帧数 / 时长 | 工作流 | 加载 usable | 耗时（turbo 8 步） | 下一档（越界） |
|---|---:|---|---:|---:|---|
| 480P 最长 | **447 / 18.62 s** | `ctx124/overlap5` 4 窗 | full 11682.59 MB | **606.2 s 实测**（H3 8 步成片；2 步外推 597 s） | 464 帧 partial，offload 103.73 MB；接缝画质待人工看片 |
| 720P 最长 | **192 / 8.0 s** | `ctx107/overlap22` 2 窗 | full 11967.86 MB | 641.6 s 实测 | 226 帧 partial，offload 1602 MB |

- 拟合（权重 11322.39 MB，帧数 `17n+5`）：480P `usable ≈ 23446 − 26.32 × frames`；720P `usable ≈ 23386 − 59.47 × frames`。
- 480P 362 帧三档：无窗 E3 运行期交换（44 s `<50%`，582.4 s）；`ctx124/ov39` 4 窗 588.64 s 无交换；`ctx124/ov5` 3 窗 2 步 47.31 s/it → 8 步外推 ~458 s（省 21%，接缝画质待人工验收）。
- 生产档与提交器：`long/`（16 条 API + 16 张 UI：t2v/i2v/flf2v/ref2v × turbo 8 步 / 标准 20 步无 turbo × 480p447 / 720p192，`make_long.py` 生成）、`long/run_long.py --task ... --steps ...`，用法与未实测项见 `long/README.md`；耗时预测（同 s/it 外推，仅 8 步实测）：6 步 480P ~471 s / 720P ~501 s、20 步 ~1352 s / ~1484 s，6 步 `--steps` 不支持（仅 8/20）。
- 完整数据、GPU 采样与备份回滚：`0.49.2-性能测试-2026-12-18.md`。

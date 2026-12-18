# plan4 — Sulphur 3 省显存部署（独立环境）

> **定位**：plan4 是 **plan1（原生 H3 20 步线）的去审查增强版**——用 Sulphur 3（H3 的
> uncensored full fine-tune）替换原版 DiT，采样范式与 plan1 同类（标准 20 步）。
> **plan4 与 plan1、plan3 不是替代关系，三条线并存、各有用途**：
>
> | 线 | 模型 | 定位 |
> |---|---|---|
> | plan1 | 原生 MiniMax H3（20 步） | 基准线、对照线 |
> | plan3 | HyperFlow H3 Flash（6 步蒸馏） | **快档**：短片最快（480P 5 s ≈ 97 s） |
> | plan4 | Sulphur 3（20 步 / Turbo 8 步） | **plan1 的去审查增强**：无内容过滤，长片余量大 |
>
> 不要混用三者的模型清单、schedule、工作流——它们不是同一条线的升级，是三条并行线。

> 分支 `plan4`，环境根目录 `C:\plan4`。本目录是仓库侧文档与脚本副本；
> 实机环境在 `C:\plan4\plan4`（Comfy Desktop 内核副本），模型按 ComfyUI 原生
> `models\` 目录摆放。
>
> `plan\`、`plan2\`、`plan3\` 均不改动、不移、不删。plan3 的 Comfy Desktop 已由
> 用户移到 `D:\localAI\plan3\Comfy-Desktop`，本环境是它的独立副本，两者互不影响。

---

## 1. 顶层构成

| 文件 / 目录 | 内容 |
|---|---|
| `Sulphur3-省显存部署总结.md` | **主文档**。环境、选型、模型清单、节点、启动参数、省显存决策、实测与未验证项 |
| `Sulphur3-提示词写法与H3区别.md` | **提示词专文**。S3 JSON schema vs H3 三段式、官方完整样本、Dynamic Prompts 花括号坑、社区现状 |
| `实测总清单-长度耗时显存墙.md` | **实测总清单**：全部文档 + git 历史里的长度/耗时/显存墙数据，按 [实]/[录]/[推] 标注 |
| `API_workflows\` | **24 条 API payload**：4 任务 × 6 档（4B / 8B / 8B-heretic × 20 步 / Turbo 8 步） |
| `workflows\` | **24 张 UI 工作流**：同名 JSON，可拖进 Desktop 界面编辑 |
| `tools\make_workflows.py` | 从 API graph 生成上述 48 个 JSON（需 ComfyUI 在线读 `/object_info`） |
| `tools\make_bats.py` | 从 bat 目录的 py 生成 14 个同名 .bat 启动器（幂等） |
| `tools\migrate_8b.py` | 从 plan1 移植 8B / 8B-heretic 脚本族的一次性工具 |
| `tools\apply_s3_params.py` | 套用 S3 官方采样参数（SigmaShift + Euler），幂等且防自引用 |
| `bat\gen_sulphur_multisegment-4b.py` | 多段生成（t2v / 首帧续接），20 步首测脚本 |
| `bat\gen_sulphur_multisegment-4b-turbo.py` | Turbo LoRA 8 步脚本（`LoraLoaderModelOnly` 节点 1c） |
| `bat\run_turbo_tests.md` | Turbo 实测记录（2026-11-29 旧内核 + 2026-12-18 0.49.2 更新注记：显存/GPU 已采、step0 已定论不移植） |
| `bat\gen_h3_{multisegment,ref2va,scenes,scenes_ref}-8b*.py` | plan1 的 8 个 8B / 8B-heretic 脚本，模型常量已换 Sulphur |
| `bat\run_workflow.py` | 通用提交器，读任意 `API_workflows` 图，支持 24 种组合 |
| `bat\*.bat` | 15 个启动器：双击=默认参数，命令行可带参数（`%*` 转发）；用 `%~dp0` 相对路径，可随目录搬迁 |
| `bat\clear_history.py` / `.bat` | 清空 ComfyUI `/history`（`--size` 只看条数），标准 `POST {"clear":true}` |
| `bat\run_sulphur.bat` | 旧启动器（4 段 × 5 s / 864×480 / 20 步），保留 |
| `bat\prompt.txt` | 原 H3 三段式提示词（integrated_multimodal_description 等） |
| `bat\prompt_s3.json` | **S3 官方结构化 JSON 提示词**（推荐，见 §5） |
| `bat\gen_extract_frames.py` | 抽帧工具（ffmpeg 路径已修为 9.1） |
| `bat\gen_h3_qc_frames.py` | 帧质检工具（ffmpeg 路径已修为 9.1） |
| `bat\free_vram.py` | `/free` 显存释放工具 |
| `bat\step0_free.py` / `.bat` | step0 卸 DiT **flag 开关**：钩子 `--install` 装一次（重启一次），之后双击=开 / `--off`=关 / `--status`=查，改文件即生效不用重启。**0.49.2 当前未安装（`hook: not installed`，flag=0）且不移植**；锚点仍在、`--install` 可重装但 0.49.2 未实测，见 §6 |
| `long\` | **长片档（0.49.2 起，单独一套）**：4 任务（t2v/i2v/flf2v/ref2v）× turbo 8 步 / 标准 20 步 × 480P 447 帧 / 720P 192 帧共 16 条 API + 16 张 UI 工作流，`make_long.py` 生成器，`run_long.py` / `.bat` 通用提交器，`make_bats.py` 生成 16 个专用 `run_<task>_<turbo\|20step>_<preset>.bat`；耗时预测（同 s/it 外推，仅 8 步实测）：480P 6/8/20 步 = 471 / 606.2 / 1352 s，720P = 501 / 641.6 / 1484 s，6 步 `--steps` 不支持；见 `long\README.md` |

**4 条任务与原生节点**：

| 任务 | 关键节点 | 输入 |
|---|---|---|
| t2v | `MiniMaxH3ImageToVideo` | 纯提示词 |
| i2v | + `LoadImage → first_frame` | 首帧图 |
| flf2v | + `LoadImage ×2 → first_frame / last_frame` | 首尾帧 |
| ref2v | + `MiniMaxH3AddGuide(frame_idx=0, vae, image)` | 参考图 |

四条任务 × 三档编码器 × 两档步数（20 步 / Turbo 8 步）：4B 走 `CLIPLoaderGGUF`（GGUF，最省显存），
8B / 8B-heretic 走 `CLIPLoader`（safetensors，`boogu`）→ `ClipProjApply`。
Turbo 档插入 `LoraLoaderModelOnly`（节点 1c，strength 1.0，步数 8）。
全部共用 `UnetLoaderGGUF` → `MiniMaxH3SigmaShift(12, 3)` → 双 VAE →
`simple` / **`euler`** / cfg 1.0 —— 这是 S3 官方参数（见 §5），不是 plan1 的 `res_multistep`。

**8B 编码器选了 plan3 的 int8_convrot 版**，不是 plan1 的 fp8 版：

| 档 | 文件 | 磁盘 | staged 显存 |
|---|---|---:|---:|
| 8B stock | `qwen3vl_8b_int8_convrot.safetensors` | 9.35 GB | ~9.35 GB |
| 8B heretic | `qwen3-vl-8b-heretic-1.3.0_int8_convrot.safetensors` | 10.98 GB | ~8.47 GB（plan3 §7.7 实测） |

plan1 的 fp8 heretic 实测 staged **16,721 MB**，超出可用显存；int8 版是 plan3 跑通后的选择。

Sulphur 没有 ref2va 专用权重（官方 `s3_ref2va` 标注 not trained），ref2va 脚本的两个 DiT 常量都指向主权重。

## 2. 一句话结论

Sulphur 3 是**标准非 Turbo 的 H3 fine-tune**，20 步采样范式与 plan1 一致，
与 plan3 的 HyperFlow 6 步蒸馏线不兼容。因此模型与工作流走 plan1 形态，
环境用 plan3 的较新内核（**2026-12-18 已升级到 0.49.2** / torch 2.12+ROCm 7.14），
**不混 HyperFlow 的节点与 schedule**；采样参数按 S3 官方修正为 euler + shift 12/3。
加速走 Turbo LoRA 8 步（官方唯一推荐）；长片用 0.49.2 实测边界（B 配置 + ContextWindows：
480P 447 帧 / 720P 192 帧，见 `long\README.md` 与 `0.49.2-性能测试-2026-12-18.md`），不用旧内核的 226/90 墙。

## 3. 省显存三件事

1. **DiT**：`Sulphur-3-Q4_K_M.gguf`（11.6 GB）。不用 Q5（14.1 GB）；Q3_K_M（8.9 GB）是撞墙退路。
2. **文本编码器**：4B heretic Q4_K_M（2.5 GB）+ 4B ClipProj 矩阵（25 MB），
   比 8B int8（8.47 GB staged）省约 5 GB；8B 档作为质量路线并存。
3. **视频 VAE**：int8_convrot（2.81 GB），比 fp16（5.2 GB）省 2.4 GB。音频 VAE 必需 fp32（605 MB）。

## 4. 当前状态（2026-11-29）

- [x] git 分支 `plan4`，最新提交 `d2dac12`；工作区干净，`ahead 1` 未 push
- [x] 环境副本 `C:\plan4\plan4`（来自 `D:\localAI\plan3\Comfy-Desktop\ComfyUI-Installs\ComfyUI`）
- [x] 节点：`ComfyUI-GGUF`、`ComfyUI-ClipProj`、`ComfyUI-ForceUnloadBeforeDecode`
- [x] 模型：4B TE（GGUF 单文件，无 mmproj）+ 4B 矩阵；8B / 8B-heretic int8 TE + 8B 矩阵；
      Sulphur Q4_K_M（11,564,180,576 B）；视频 VAE int8（2,811,065,184 B）；音频 VAE fp32
- [x] `gguf` 包已装进 `.venv`（0.19.0，阿里云镜像；ComfyUI-GGUF 节点依赖）
- [x] Desktop 启动参数：**每次重启后必须验证 argv**——2026-11-29 出过 UI 填了不写盘、
      argv 全空导致 20 s 跑 4+ 小时的事故；有效参数见仓库根 `启动参数速查.md` §3
- [x] 首测通过：864×480 / 124 帧 / 20 步 / seed `3538674239439636468` = **315.3 s**，产物正常
- [x] 首测发现并修复：`ClipProjLoader` 看不到 GGUF → `CLIPLoaderGGUF` + `ClipProjApply`；
      4B `Qwen3_4B` 缺 `preprocess_embed` → `install_video_blocks` 加 `getattr` 跳过；ffmpeg 9.0.2 → 9.1
- [x] 24 条 API + 24 张 UI 工作流已生成并同步到 `C:\plan4`
- [x] bat 按功能分 9 目录（multisegment / ref2va / scenes / scenes_ref / extract_frames /
      qc_frames / free_vram / clear_history / step0_free），TE 档位用脚本名后缀区分；
      4B / 8B / 8B-heretic 三档齐全（含 4B ref2va）
- [x] 各功能目录默认提示词改用 `prompt_s3.json`（S3 结构化 JSON，源出 plan1 对应功能模板）；
      ref2va / scenes_ref 的 `img/` 已同步参考图 `1_女孩.png`、`2_男孩.png`
- [x] 用户实测 `workflows/sulphur_t2v_8b_heretic.json` 拖进 Desktop **可跑**（2026-11-26）
- [x] 20 步实测：**480P × 5 s = 320 s、10 s = 723 s；720P × 5 s = 900 s**（主文档 §9.6）
- [x] **20 s（481 帧）实测 = 2053 s ≈ 34 min**（参数完整时，与 plan1 2391 s 同量级）；
      参数丢失（无 `--use-ck-attention`）时 4+ 小时跑不完——见 `启动参数速查.md`
- [x] step0 卸载 A/B：同 seed 315.3 s → 330.5 s（+4.8%），显存确实释放；**短片净亏，价值在防爆卡死**
- [x] Turbo LoRA 8 步已部署并实跑：**480P×5s=180.2 s / 10s=330.3 s、720P×5s=410.6 s**
      （显存峰值未采集，见 `bat\run_turbo_tests.md`）
- [x] Turbo LoRA 换成 pruned-adaln-port 版（修 adaln rank 不兼容）；8 步新实测（step0 关）：
      **480P×124=155 s、226=385 s（再长爆）；720P×90=270 s（再长爆）**
- [x] step0 改成 **flag 文件开关**：钩子常驻 + `user\step0-flag.txt`（1/0），改文件下一个任务生效、
      不用重启；双击 `step0_free.bat`=开、`--off`=关、`--status`=查。当前 **flag=0（关）**
- [x] 8188 端口已释放，供后台任务使用
- [x] **2026-12-18 ComfyUI 0.49.2 复测**：480P 不交换边界 **447 帧（18.62 s，8 步成片 H3 实测 606.2 s）**、720P **192 帧（8.0 s，实测 641.6 s）**；
      启动参数用 B 配置（去 `--reserve-vram 6`、保留 `--use-ck-attention`、`--disable-pinned-memory`、`--preview-method auto`），
      `usable` 全量加载后由 ContextWindows 消除运行期交换；旧 step0 钩子不移植；H3 成片已出（接缝画质待人工看片）。
      测试报告 `0.49.2-性能测试-2026-12-18.md`，生产档 `long\`（16 条：4 任务 × turbo 8 / 标准 20 步 × 2 预设；flf2v 非 turbo 480p447 1 步冒烟 `full load: True` / `Prompt executed 165.87 s` / 447 帧通过，20 步耗时 ~1352 / ~1484 s 为外推未实测）

## 5. S3 官方参数与提示词（2026-11-26 核实）

官方 `S3_ComfyUI.zip/example_workflow.json` 的说明：

| 项 | S3 官方 | 此前 plan4（错） | 现资产 |
|---|---|---|---|
| sampler | **euler** | res_multistep / er_sde | euler ✓ |
| shift | **video 12 / audio 3** | 无 SigmaShift | `MiniMaxH3SigmaShift(12,3)` ✓ |
| schedule | simple | simple | simple ✓ |
| CFG | 1（guidance-distilled，negative prompt 被忽略） | 1 | 1 ✓ |
| 提示词 | **结构化 JSON captions** | H3 三段式 | `prompt_s3.json` ✓ |
| 加速 | Turbo LoRA 6–8 步（官方唯一推荐） | 20 步无加速 | `gen_sulphur_multisegment-4b-turbo.py` ✓ |

已修正所有脚本与 24 条工作流（含 Turbo 8 步档）；`tools\apply_s3_params.py` 是幂等补丁且修复了 SigmaShift 自引用问题。

**格式差异（社区核实 2026-11-26）**：S3 用 JSON 结构化 caption（`subjects / camera / temporal / audio_context` 等），
H3 用三段式（`integrated_multimodal_description` 等）；社区没有 Sulphur 专属 skill。
⚠️ **Dynamic Prompts 会剥掉 JSON 花括号**——UI 里手贴会损坏提示词，必须走 API 提交
（`run_workflow.py` / `gen_sulphur_multisegment-4b.py` / `gen_sulphur_multisegment-4b-turbo.py` 走 `POST /prompt`，正确）。详见提示词专文。

**Corrector 暂不装**：`s3_corrector.safetensors` 7.44 GB，fp32 常驻约 8 GB；
24 GB 卡上 DiT 11.6 + 8B TE 9~11 + 双 VAE 5.8 + corrector 8 会爆。官方也明确它是可选项。

## 6. 重要边界

- **预览**：`--preview-method auto` 是 latent2rgb 缩略图，不占权重显存；采样预览画面显示在**自定义采样器（`SamplerCustomAdvanced`）节点**上，不是 `SaveVideo` 节点；0.49.2 默认 `none`，启动参数必须带 `--preview-method auto` 才有预览；
  plan1 的 `preview_watch` 补丁未移植（不需要，新版自带预览）。
  step0 卸载钩子在 0.49.2 升级时被原版覆盖，**不移植**（0.49.2 原版 `latent_preview.py` 已无钩子）；
  当前「不交换」路线（去 `--reserve-vram 6` + ContextWindows）不靠卸载防爆。旧 flag 机制只在旧内核有效，
  **现状（2026-12-18 核实）**：`step0_free.py --status` = `hook: not installed | flag: 0 (OFF)`；当前 `latent_preview.py`、`latent_preview.py.0.49.2.bak`、`latent_preview.py.step0free.bak` 三份哈希一致（均无钩子，`.step0free.bak` 是 11/29 已 revert 的版本，不能用来装回钩子）。`--install` 的锚点 `preview_bytes = None` 仍在（1 处），执行会先把当前原版备份为 `.step0free.bak` 再插钩子，可重装但未在 0.49.2 实测；`ComfyUI-ForceUnloadBeforeDecode` 节点（解码前 `unload_all_models`）仍可用，属于另一机制。详见 `0.49.2-性能测试-2026-12-18.md` §2.7。
- **0.49.2 不交换边界（ContextWindows 档，B 配置启动参数）**：
  480P **447 帧（18.62 s，turbo 8 步成片 H3 实测 606.2 s）**；720P **192 帧（8.0 s，实测 641.6 s）**；
  下一档 464 帧 / 226 帧即 `loaded partially`（offload 103.7 / 1602 MB）。生产档见 `long\README.md`（4 任务 × turbo 8 步 / 标准 20 步 × 2 预设 = 16 条）。
  判据：`full load: True` + 采样期无 `<50%` GPU 低谷 + s/it 随帧数线性（仅 init full load 不够）。
- **帧数**：`17k+5` 网格，20 s → 481 帧（20.04 s）。官方训练范围 124–362 帧，
  481 帧属分布外。plan1 同类证据：step0 卸载下 480P 20 s 跑完 2391 s，驻留 19 G / 余 5 G。
- **采样**：20 步 / `simple` / `euler` / `MiniMaxH3SigmaShift(video 12, audio 3)` / cfg 1.0；
  Turbo 档 8 步 + `LoraLoaderModelOnly`。
- **时长**：0.49.2 + B 配置下（2026-12-18）480P Turbo 8 步：124 帧 ~170 s、226 帧 ~315 s、362 帧 ~458-589 s、**447 帧 606.2 s（H3 成片实测）**；
  720P：90 帧 ~273 s、**192 帧 641.6 s**。`weight` 仍是 11.3 GB，超边界需降权重占用（更低比特量化）或接受 offload。
  （旧内核 2026-11-29 数字：480P 10 s 330 s、20 s 预测 ~620 s；720P 5 s 411 s、10 s 预测 ~750 s，见主文档 §9.7 / §9.8）
- **许可**：MiniMax H3 Community License（含区域与用途限制），商用前自行核对。

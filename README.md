# MinimaxH3-7900xtx

**Win11 + 32GB RAM + AMD RX 7900 XTX (24GB, gfx1100)：本地跑 MiniMax H3 视频生成（T2V / I2V / FLF2V / 参考图生视频）的部署与实测记录。**

> **现状（2026-11-12 起重写；2026-12-18 补 plan4）**：H3 主线已从「旧 portable 环境」换成
> **Comfy Desktop 新环境**。现行文档：**`plan3/`** = HyperFlow H3 Flash（14B 蒸馏加速版，GGUF）+ Qwen3-VL-8B + ClipProj 的快档；
> **`plan4/`** = Sulphur 3 独立环境（`C:\plan4`，ComfyUI 0.49.2）。
> `plan4/long/`（分支 **`plan4-long`**）是**试验性质**的长片档：4 任务 t2v/i2v/flf2v/ref2v × Turbo 8 步 / 标准 20 步 × 480P 447 帧 / 720P 192 帧，共 16 条 API + 16 张 UI；
> 只有部分档位实跑验证，不作为稳定主线；生产 / 复现仍照 `plan3/` 的快档。
> `plan/`、`plan2/` 是旧 portable 环境的资产，**已废弃**，只留作历史对照。
>
> 当前分支 `plan4-long` 与 `plan4` 的差异见下方「当前分支 `plan4-long`（试验性长片档）与 `plan4` 的差异」；
> 分支关系为 fast-forward（`plan4` 是 `plan4-long` 的祖先），旧 `plan4` 工作流与脚本仍保留并兼容。
>
> ### ✅ 强烈建议：换机 / 重装 / 复现，一律照 `plan3/` 的部署方式
>
> 本文与 `plan3/HyperFlow-H3-Flash-GGUF-部署总结.md` 描述的是同一套、且**已实测跑通**的方案
> （UI 工作流三次连测 + API 工作流 11 条实跑）。旧 portable 那套原生 H3 20 步方案不要再用：
> 同为 5 s 片，旧方案 480P ≈ 570 s，新方案 720P ≈ 280 s。照 `plan3/` 走，别混搭旧参数。
>
> ### ✅ API 工作流已完成 infinite-creation 适配
>
> `plan3/API_workflows/` 的 11 条 `/prompt` payload（4 条 H3 + 6 条 qwen-image + 1 条 TTS）已落进
> [SwotAtmk/infinite-creation](https://github.com/SwotAtmk/infinite-creation) 的
> `src/infinite-creation/workflows/`，`workflow-specs.js` / `workflow-runner.js` 同步改完，`npm test` 253 项通过。
> 转换规则、节点编号与改动清单见 `plan3/README.md` §8。

| 目录 | 内容 | 状态 |
|---|---|---|
| **`plan3/`** | **现行主线**。新环境（ComfyUI 0.45.2 / ROCm 7.14）的 H3 全部资产：部署总结、工作流工具、11 条 API 工作流、UI 工作流镜像（`molbal_workflows/`）、bat 脚本族、提示词规则 | ✅ 现行（快档，已实测） |
| **`plan4/`** | Sulphur 3 独立环境 `C:\plan4`（ComfyUI 0.49.2 / ROCm 7.14）：原 plan4 工作流/脚本（短档，24 条）+ 试验性长片档 `long/`（16 条 API + 16 张 UI：4 任务 × 2 步数档 × 2 预设）、`0.49.2-性能测试-2026-12-18.md`、测试台 `bench/` | 🧪 **试验**（长片档 / 去审查，仅部分实跑） |
| `plan2/` | Qwen-Image 2.1 生图线（与 H3 无关，同机另一条线） | 旧环境，已废弃 |
| `plan/` | 旧 portable 环境（0.39.x，原生 H3 20 步）全部资产；根目录旧版 README 已归档到 `plan/归档/README-portable-0.39-旧版.md` | 旧环境，已废弃 |
| `src/` | infinite-creation 等下游接入配置（`config.json` 的 workflow key 未变，换的是 specs 里的 sourceFile） | 已随新工作流对齐 |

### 当前分支 `plan4-long`（试验性长片档）与 `plan4` 的差异

当前分支就是 `plan4-long`，**试验性质**：在 `plan4` 既有环境与脚本之上试 0.49.2 长片档，不保证稳定，也不替代 `plan3` 主线。

- **分支历史**：`plan4-long` = `plan4`（`0b71b48`）+ 12 个提交，纯 fast-forward；`plan4` 无独有提交。旧 `plan4/API_workflows/`（24 条）与 `plan4/workflows/` 未改，短档仍可用。
- **新增目录 `plan4/long/`**：16 条 API + 16 张 UI 长片工作流（4 任务 `t2v`/`i2v`/`flf2v`/`ref2v` × Turbo 8 步 / 标准 20 步 × `480p447` / `720p192`），带 `MiniMaxH3ContextWindows`；`make_long.py`、`run_long.py`、16 个专用 bat + `make_bats.py`、`README.md`；已同步实机 `C:\plan4\long\`。
- **新增 `plan4/bench/`**：0.49.2 性能测试台（`monitor.ps1`、`start_comfy.ps1`、`run_bench.ps1`、`run_case.py`、`summarize.ps1`）与 `results/` 实测数据（A1–H3 等）；报告 `plan4/0.49.2-性能测试-2026-12-18.md`。
- **启动参数差异（B 配置）**：去 `--reserve-vram 6`；`--enable-dynamic-vram`、`--disable-pinned-memory`、`--fp16-intermediates`、`--disable-smart-memory`、`--cache-none`、`--use-ck-attention`，并带 `--preview-method auto`（采样预览显示在自定义采样器 `SamplerCustomAdvanced` 节点上，不是 `SaveVideo`）；bench 测试台固定 `--preview-method none` 排除干扰。
- **step0**：0.49.2 原版已无旧钩子，**不装、不移植**；当前不交换路线靠去 `--reserve-vram 6` + ContextWindows，不依赖卸载。
- **验证范围（试验）**：已实测 480P 447 帧 turbo 8 步成片 606.2 s（H3）、720P 192 帧 641.6 s（G2，未见成片记录）；20 步耗时 ~1352 / ~1484 s 为外推未实测，6 步不支持；`flf2v` 非 turbo 480p447 仅 1 步冒烟通过；接缝画质待人工看片。越界 464 / 226 帧即 `loaded partially`。

---

## 一、新基线（实测，勿再按旧数字）

| 项 | 旧 portable（`plan/`） | **新 Comfy Desktop（`plan3/`）** |
|---|---|---|
| 模型 | MiniMax H3 14B，20 步 | **HyperFlow H3 Flash 14B GGUF Q4_K_M，6 步** |
| 文本编码器 | Qwen3-VL-4B/8B + ClipProj（单节点 CCTech loader） | **Qwen3-VL-8B Heretic + `mmh3-8b-ClipProj-v3.1-mlp`（两段式 `Load CLIP` + `ClipProj Apply`）**。可选 fp8（显存占 16.33 GiB）或 **`*_int8` 套的 int8_convrot（10,470 MB，省 6.2 GB）** |
| 成片 | 480P（864×480）/ 5 s ≈ 9.5 min | **1344×768 / 124 帧 / 5.17 s，带音轨，≈ 278–294 s** |
| 采样 | 20 步 | **6 步，38 s/it ≈ 230 s**（4 快 / 8 细） |
| 显存 | 靠顺序卸载 | **真峰值是编码器**：fp8 14.54 GB / int8 8.47 GB；DiT 只 8,937 MB，采样段稳定剩 13 GB |
| 前置纪律 | 关闭其它占显存程序 | **每次点 Queue 前先 `/free`**（上一轮残留 14.5 GB）；换 int8 编码器后不再必须关后台程序 |

**结论：同卡同内存下，画面上到 720P、单条耗时降到旧基线的 1/2。** 详细证据链见
`plan3/HyperFlow-H3-Flash-GGUF-部署总结.md`。

显存档位（token 公式 `(length/4)×(width/32)×(height/32)`，本卡上限约 33.5k token）：

| 分辨率 | 帧数 | 秒 | token | 实测 |
|---|---|---|---|---|
| 1344×768 | 124 | 5.2 | 31,248 | ≈ 294 s，不爆 |
| 832×480 | 345 | 14.4 | 33,540 | 324 s，不爆 |
| 832×480 | 362 | 15.1 | 35,100 | **爆显存，慢 3–4 倍**，不要试 |

> **2026-11-17 更正**：上面这张表（含「33.5k token 上限」）是**旧的载入模型**下的结论——
> 那时权重会整体上卡，跨线就退化成分页。本机现在是 dynamic VRAM + `--cache-none` + GGUF 流式 DiT，
> 实测像素 ×2.2 只多占 0.78 GB、帧数 ×1.7 只多占 0.6 GB，**token 数已不决定显存**。
> 新的长度推演见 `plan3/HyperFlow-H3-Flash-GGUF-部署总结.md` §7.8。

要更长就分段生成再拼（`plan3/bat/*_8b_heretic` 或 `*_8b_heretic_int8`）。

---

## 二、快速开始（每天用的流程）

```powershell
$py = "C:\Comfy-Desktop\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe"

# 1. 启动 Comfy Desktop，启动参数（installations.json -> launchArgs）：
#    --enable-manager --use-ck-attention --preview-method auto
#    --disable-smart-memory --cache-none --fp16-intermediates
#    （--fast-disk 本机按磁盘类型自动为 True，--enable-dynamic-vram 已是默认）

# 2. 用 int8 编码器那套时这步可跳过；用 fp8 那套（编码器占 14.54 GB）必须关掉
#    所有占显存的程序（浏览器硬件加速 / 其它 ComfyUI / 游戏）

# 3. 每次点 Queue 之前卸一次，等到 total - 1.5 GB 才返回（连续生成必做）
& $py "D:\localAI\ComfyUI-last\plan3\t2v\step0_free.py"

# 4. 点 Queue，或在工作流列表里选 hyperflow_<family>_clipproj_8b.json
```

`step0_free.py` 打印 `ok : 23.5x GB free` 才可以点 Queue；打印 `FAILED` 说明还有进程占着显存。

**四条工作流**（UI，`ComfyUI\user\default\workflows\`）：

| 文件 | DiT | 额外输入 |
|---|---|---|
| `hyperflow_t2v_clipproj_8b.json` | `fl2va` | — |
| `hyperflow_i2v_clipproj_8b.json` | `fl2va` | 首帧 |
| `hyperflow_flf2v_clipproj_8b.json` | `fl2va` | 首帧 + 末帧 |
| `hyperflow_ref2v_clipproj_8b.json` | `ref2va` | 参考图 ×1–9 |

同一批图的 **int8 副本**（编码器换 `qwen3-vl-8b-heretic-1.3.0_int8_convrot`，省 6.2 GB）已另存为
`hyperflow_<family>_clipproj_8b_int8.json`，界面里同样直接可见；脚本侧对应 `plan3/bat/*_8b_heretic_int8/`。
两套并存、互不影响，原文件没改。

**API 工作流**（`/prompt` 直连，`plan3/API_workflows/`，共 11 条，**全部实跑通过**）：
4 条 H3 与 UI 图同名（`hyperflow_<family>_clipproj_8b.json`），6 条 qwen-image 带 `_api` 后缀，
1 条 TTS（`qwen3_tts_voice_design_ui.json`）。提交前同样要先跑 `step0_free.py`；
这批 payload 已在 infinite-creation 侧完成适配（见上）。

---

## 三、三条不能动的硬约束

1. **采样参数**：`HyperFlowSigmas` 只取 4/6/8，`euler`，CFG 1（`BasicGuider`，无负向提示词）。
   改了不报错，只是白跑几分钟。
2. **每次提交前 `/free`**：图内挂卸载节点不够（缺 `gc.collect()` 和 `e.reset()`），必须走 `/free`。
   同一提示词 + 固定 seed 第二次会命中图缓存（`Prompt executed in < 1 s`），那次实验作废。
3. **提示词**按 `plan3/bat/提示词模板/MiniMax-H3-提示词书写规则.md` 写：三字段缺一不可（没内容写 `N/A`），
   风格句放 `[Shot 1]` 后第一句，**不要写禁令** —— CFG 锁死 1，`no anime` 里的词照样进条件向量。

---

## 四、换机 / 重装

照 `plan3/HyperFlow-H3-Flash-GGUF-部署总结.md`：

- §5 安装清单（3 个自定义节点、`gguf` pip 包、6 个模型文件的落点）
- §6 工作流改了什么（`plan3/tools/make_workflow.py` 生成 4 个 UI 图；API payload 走 `plan3/README.md` §8 的离线转换）
- §10 复现步骤（含四项静态自检）
- 硬编码路径清单见 `plan3/README.md` §5

---

## 五、历史（已废弃，仅在需要对照旧结论时看）

- `plan/`：旧 portable 环境（ComfyUI 0.39.x、torch 2.13+ROCm10.1）的原生 H3 20 步方案，
  含 448 个文件的资产地图、4B/8B 对比报告、CK 回归调查报告、15 个 bat 脚本族、预览内核补丁。
- `plan2/`：Qwen-Image 2.1 GGUF 生图线，与 H3 无关，未随本次切换。

# 变更记录

## 2026-12-18 — plan4：ComfyUI 升级 0.49.2 后性能测试与 step0 处理

### 新增
- ~~`AGENTS.md`：项目规则（全局 `~/.config/opencode/AGENTS.md` 同步 + 项目专属：定位、硬约束、plan4 测试规则与已实测基线）~~ → 已删除：规则统一由全局 `~/.config/opencode/AGENTS.md` 承担，仓库不再保留项目规则文件。
- 全局 `AGENTS.md` 新增「测试与实测（省时间硬规则）」：先定判据、先估后测/1–2 步短测、一次一个重资源任务、先查机制、数据可归因、收尾记录。
- `plan4/long/`：长片档单独一套（0.49.2 不交换 480P 447 帧 / 720P 192 帧；初版 T2V×turbo 2 条，随后补齐为 16 条 API + 16 张 UI，见下条；已同步到 `C:\plan4\long\`）。老 `API_workflows/`、`workflows/`、`bat/run_workflow.py` 未改。
- `plan4/0.49.2-性能测试-2026-12-18.md`：0.49.2 升级后实测（A1/D1/B1/C1/G1/E1–E6/F1/F3/G2/H1/H2/H3），含启动参数、GPU/RAM 采样、`usable` 拟合与 480P 447 帧 / 720P 192 帧不交换边界、step0 不移植结论、备份与回滚路径；H3 8 步成片验收已补（§2.6：实测 606.2 s、VRAM 峰值 20417 MB、采样期无 `<50%` 低谷/`<5%` 空闲、成片 `Sulphur_H3_00016_.mp4` 447 帧 / 18.625 s；接缝拼图 3 张待人工看片）。
- `plan4/bench/`：可复现测试台（`monitor.ps1`、`start_comfy.ps1`、`run_bench.ps1`、`run_case.py`、`summarize.ps1`、`README.md`、`workflows/`、`results/`）；`results/` 补 F3/G2/H1/H2/H3 数据，`workflows/` 补 `ctx124_5` 副本。
- `plan4/README.md`：登记 `long\` 目录；更新 0.49.2 不交换边界、时长（447 帧 606.2 s 实测）与 step0 不移植结论。

### 文档同步（2026-12-18 晚，H3 完成后）
- `启动参数速查.md`：plan4 改为 §3 B 配置（无 `--reserve-vram 6`、保留 `--use-ck-attention --disable-pinned-memory`），旧 0.46.3 记录标历史；447 帧改实测 606.2 s。
- `实测总清单-长度耗时显存墙.md`：顶部与 §3.4 加 0.49.2 不交换边界段（447 / 192 帧、H3 成片实测、`usable` 拟合），旧 plan4 226/90 墙标历史；耗时/显存/帧数汇总补 606.2 s、20417 MB、447/192。
- 根 `README.md`：现行为 plan3 快档 + plan4 长片档（0.49.2，480P 447 帧 / 720P 192 帧）。
- `plan4/Sulphur3-省显存部署总结.md`：顶部/§3/§9 加 0.46.3 历史标注；§10 补 0.49.2 不交换边界与生产档，447 帧改 606.2 s 实测。
- `plan4/bat/run_turbo_tests.md`：顶部加 0.49.2 更新注记，§5/§6 标明 step0 不移植、显存/GPU 已采；已同步到 `C:\plan4\bat\run_turbo_tests.md`。
- `plan4/long/README.md`、`plan4/bench/README.md`、`plan4/README.md`：H3 实测数据、成片路径与接缝待看片状态对齐；`plan4/long/README.md` 已同步到 `C:\plan4\long\README.md`。
- 项目 `AGENTS.md` 已实测基线补 H3 实测（606.2 s / 447 帧成片 / 接缝待人工验收），随后按用户要求删除仓库根 `AGENTS.md`（规则只由全局 `~/.config/opencode/AGENTS.md` 承担）。
- `plan4/long/` 补齐：由 T2V×turbo 2 条扩为 **16 条 API + 16 张 UI**（4 任务 t2v/i2v/flf2v/ref2v × 2 档 turbo 8 步 / 标准 20 步无 LoRA × 2 预设 480p447 / 720p192，编码器统一 8b_heretic）；新增 `make_long.py`（只读复用 `plan4/API_workflows/` + `tools/make_workflows.api_to_ui`，插入 `MiniMaxH3ContextWindows` 节点 `1d`）；`run_long.py` 增 `--task` / `--steps {8,20}` / `--image` / `--last-image`，默认输出名改 `sulphur_long_<task>_<preset>_<steps>step_<seed>.mp4`；`run_long.bat` 注释同步；老 `plan4/API_workflows/`、`plan4/workflows/` 未动；已同步 `C:\plan4\long\`（36 文件哈希一致）；flf2v 非 turbo 480p447 1 步冒烟通过（日志 `full load: True`、usable 11531.85 MB，`Prompt executed in 165.87 s` / 客户端 170.4 s，447 帧 / 18.625 s，`Sulphur_H3_00017_.mp4`；1 步 56.31 s/it 含 Model Initialization，不用于外推）。
- `plan4/long/` bat 补齐：新增 `make_bats.py`（无需 ComfyUI，可重复运行），生成 16 个专用入口 `run_<task>_<turbo|20step>_<480p447|720p192>.bat`（固定 preset/task/steps、透传 `%*`，UTF-8 无 BOM + CRLF）；通用 `run_long.bat` 保留；已同步到 `C:\plan4\long\`。
- step0 现状核实：0.49.2 下 `step0_free.py --status` = `hook: not installed | flag: 0 (OFF)`；当前 `latent_preview.py`、`.0.49.2.bak`、`.step0free.bak` 哈希一致（均无钩子，`.step0free.bak` 是 11/29 已 revert 版）；`--install` 锚点 `preview_bytes = None` 仍在（1 处）可重装但 0.49.2 未实测；`ComfyUI-ForceUnloadBeforeDecode` 节点仍可用。已修正 `plan4/README.md`、报告 §2.7、`启动参数速查.md` 中“备份可回滚/可装回”的旧表述。
- 文档对齐（long 补齐后）：根 `README.md`、`plan4/README.md`、`plan4/Sulphur3-省显存部署总结.md`、`plan4/0.49.2-性能测试-2026-12-18.md`（§2.8 生产档矩阵与 §4 未验证/冒烟）、`启动参数速查.md`、`实测总清单-长度耗时显存墙.md`、`plan4/bat/run_turbo_tests.md`、`plan4/bench/README.md`、`plan4/long/README.md` 统一为 4 任务 × turbo 8 步 / 标准 20 步 × 2 预设 = 16 条，20 步耗时 ~1352 / ~1484 s 标为外推未实测；`C:\plan4\long\` 与 `C:\plan4\bat\run_turbo_tests.md` 同步。
- 6/8/20 步耗时预测写入 `plan4/0.49.2-性能测试-2026-12-18.md` §2.8（新增预测表：固定开销 480P 94.1 s / 720P 80.1 s，s/it 62.88 / 70.19；6 步外推 471 / 501 s、8 步实测 606.2 / 641.6 s、20 步外推 1352 / 1484 s；6 步 `run_long.py --steps` 不支持且 turbo 按 8 步蒸馏、画质未验）及 §4，并同步 `plan4/long/README.md`、`plan4/README.md`、`plan4/Sulphur3-省显存部署总结.md`、`启动参数速查.md`、`实测总清单-长度耗时显存墙.md`；`C:\plan4\long\README.md` 已同步。

### 变更（仅本机 ComfyUI 环境，不在本仓库）
- `C:\plan4\plan4\ComfyUI\latent_preview.py` 升级为 0.49.2 原版（旧 step0 补丁被覆盖）；备份 `latent_preview.py.0.49.2.bak`、`latent_preview.py.step0free.bak`；`user\step0-flag.txt` 由 1 改为 0。
- 测试期间安装的 `custom_nodes\comfyui-sdpa-contiguous` 已移除（开了 `--use-ck-attention` 时走 `comfy_kitchen.int8_attention`，插件不生效；关 CK 改用 SDPA 会慢 70%）。
- 推荐启动参数：在 plan4 原参数基础上只删 `--reserve-vram 6`（usable 从 14738.50 → 20182.50 MB，长片不再 partial load）。pinned 无收益，保持 `--disable-pinned-memory`。

### 预览参数对齐（2026-12-18）
- 现象：0.49.2 采样期无预览，工作流窗口拉大也无效。原因：`--preview-method` 默认 `none`（无预览），生产 B 配置未带；采样预览来自 `SamplerCustomAdvanced` 的采样回调，显示在**自定义采样器节点**上，不是 `SaveVideo`（`SaveVideo` 只是完工产物预览）。
- 生产 B 配置统一补 `--preview-method auto`：
  `--enable-dynamic-vram --disable-pinned-memory --fp16-intermediates --disable-smart-memory --cache-none --use-ck-attention --preview-method auto`
  （latent2rgb 缩略图，不占权重显存）；bench 测试台仍固定 `--preview-method none` 排除实测干扰。
- 文档同步：`启动参数速查.md`（§0 表、§3 现行参数、§4 参数说明）、`plan4/long/README.md`、`plan4/Sulphur3-省显存部署总结.md`（顶部、§3、§10）、`plan4/README.md`（§4 实测、§6 边界）、`plan4/0.49.2-性能测试-2026-12-18.md` §2.8、`实测总清单-长度耗时显存墙.md` §3.4、`plan4/bench/README.md`；`C:\plan4\long\README.md` 已同步。
- 本机 `C:\Users\GAME\AppData\Roaming\Comfy Desktop\installations.json` 的 plan4 `launchArgs` 已追加 `--preview-method auto`，进程命令行已确认生效（下文“launchArgs 未改”为当日更早状态）。

### 主分支 README 更新（试验性长片档）
- `master` 快进到 `plan4-long`（`ef798b7`，纯 fast-forward）；
- 根 `README.md` 标明当前分支 `plan4-long` / `plan4/long/` 为**试验性质**（仅部分实跑，不作稳定主线，`plan3/` 恢复为现行主线）；新增「当前分支 `plan4-long` 与 `plan4` 的差异」：分支关系（plan4 为祖先）、新增 `plan4/long/` 与 `plan4/bench/`、B 配置启动参数差异（去 `--reserve-vram 6`，带 `--preview-method auto`）、step0 不装/不移植、验证范围与越界；旧 `plan4/API_workflows`、`plan4/workflows` 保持未改、短档兼容。

### 未改动
- 仓库内既有 plan1–4 脚本、工作流、`API_workflows/sulphur_t2v_8b_heretic_turbo.json` 均未改。
- Comfy Desktop launchArgs 的 `--reserve-vram 6` 删除与 `--preview-method auto` 追加均由用户在 Desktop 手动完成，脚本/工作流未改。

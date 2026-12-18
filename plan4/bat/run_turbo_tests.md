# Turbo LoRA 测试记录（更新于 2026-11-29；2026-12-18 补 0.49.2 更新）

> **2026-12-18 更新（ComfyUI 0.49.2）**：下文 2026-11-29 的 226/90 帧上限、`--reserve-vram 6` 启动参数与 step0 flag 都是 0.46.3 旧内核口径。0.49.2 + B 配置 + ContextWindows 下不交换边界为 480P **447 帧（18.62 s，8 步成片 H3 实测 606.2 s）**、720P **192 帧（8.0 s，641.6 s）**；旧 step0 钩子被原版覆盖、**不移植**。现行生产档见 `plan4/long/`（16 条：4 任务 × turbo 8 / 标准 20 步 × 2 预设），完整数据见 `../0.49.2-性能测试-2026-12-18.md`。

## 1. LoRA 适配问题（已解决）

原 `minimax_h3_turbo_v4_step600_ema_comfy.safetensors`（QrusherZA）报错
`shape '[96768,8]' is invalid for input of size 260112384`：LoRA 按全量 H3（adaln 2688）训练，
Sulphur pruned（adaln 8）不兼容。详见 `../TurboLoRA-适配问题诊断.md`。

**当前使用**：`minimax_h3_turbo_v4_step600_ema_pruned-adaln-port.safetensors`（dipjeb，794,858,840 B），
adaln 已重投影为 `[96768,8]` full delta，与 Sulphur 匹配，标准 `LoraLoaderModelOnly` 无报错。

## 2. 11-29 实测数据（新 pruned LoRA，8 步）

用户提供，**step 0 卸载关闭**（`flag=0`，纯 8 步 + 新 LoRA，无卸载干扰）：

| 分辨率 | 帧数 | 耗时 | 上限 |
|---|---:|---:|---|
| 864×480 (480P) | 124 | **155 s** | — |
| 864×480 (480P) | 226 | **385 s** | 再长爆显存 |
| 1280×736 (720P) | 90 | **270 s** | 再长爆显存 |

**注意**：720P 用的是 **1280×736**（不是 1280×720）——736 是 H3 帧网格 17k+5 + 32 倍数对齐的实用档。

这组数据替代此前用错 LoRA 的伪数据（180.2 / 330.3 / 410.6 s，那些是 adaln patch 失败下的 8 步结果）。

## 3. 与 20 步同档对比

| 配置 | 20 步 | 8 步（新 LoRA） | 倍率 |
|---|---:|---:|---:|
| 480P × 124 帧 | 320 s | 155 s | 2.06x |
| 720P × 124 帧（旧 LoRA 伪数据，new 未测同帧） | 900 s | — | — |

## 4. 显存墙（新实测）

- 480P：226 帧（约 9.4 s）是上限，再长爆显存
- 720P：90 帧（约 3.75 s）就爆——比 20 步时代的 720P 5 s 还保守，可能是 step0 状态/LoRA 显存叠加所致
- 判爆看 `Model Initializing` 耗时 + 首步 s/it，不是 vram_free

这组是 step0 **关闭**下测的，所以是纯净基线——后面要评估 step0 对 8 步长片的影响，
在这组基础上开 flag 跑同 seed 对照即可。

## 5. step0 卸载状态（2026-11-29 记录；0.49.2 已改为不移植）

> **2026-12-18 状态（0.49.2）**：升级 0.49.2 时 `latent_preview.py` 被原版覆盖，原版已无 step0 钩子；**不移植、不装回**（备份 `latent_preview.py.step0free.bak` 可回滚）。当前「不交换」路线（去 `--reserve-vram 6` + ContextWindows）不需要靠卸载防爆。以下为 0.46.3 旧内核的 flag 机制记录。

已从"改内核脚本开关"改成 **flag 文件开关**（常驻钩子 + flag 文件）：

- 钩子：`step0_free.py --install` 装一次到 `latent_preview.py`，重启一次 ComfyUI
- 开关：双击 `step0_free.bat` = `--on`（写 `ComfyUI\user\step0-flag.txt` = 1），`--off` 写 0
- 改 flag 后**下一个任务即生效，不用重启**
- 当前状态（0.46.3 时）：hook installed / flag=0 (OFF)

## 6. 待补

- ~~step0 ON vs OFF 的同 seed A/B~~（0.49.2 已定论：不移植，不需要）
- ~~720P × 124 帧（5.17 s）在新 LoRA + 8 步下是否真爆~~（0.49.2 已测：720P 192 帧 8.0 s 为不交换边界，226 帧 partial）
- ~~显存峰值时间线~~（0.49.2 已采集：H1/G2 等，见 `../0.49.2-性能测试-2026-12-18.md` §2.1）

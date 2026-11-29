# Turbo LoRA 全套测试（2026-11-29）

> 状态：耗时数据已完成，**显存峰值数据待补**（下一步用 `probe_vram.py` 类工具采集）。
> 用户明确：step0 卸载是**防爆显存卡死**，不是提速手段——124 帧的短片 A/B 不能拿来否定它。

## 部署内容

| 项 | 值 |
|---|---|
| LoRA | `minimax_h3_turbo_v4_step600_ema_comfy.safetensors`（QrusherZA，779,858,240 B） |
| 位置 | `C:\plan4\plan4\ComfyUI\models\loras\` |
| 节点 | 标准 `LoraLoaderModelOnly`（`strength_model=1.0`），接在 `MiniMaxH3SigmaShift` 之后 |
| 脚本 | `bat\gen_sulphur_turbo.py`（从 `gen_sulphur.py` 复制，加节点 1c，步数默认 8） |
| 其余参数 | 不变：4B heretic + 4B 矩阵、int8 视频 VAE、euler / simple / shift 12-3 / cfg 1、S3 JSON 提示词 |

## 耗时实测（seed 3538674239439636468，长提示词，step0 钩子**已装**）

| 配置 | 20 步基线 | 8 步 Turbo | 倍率 |
|---|---:|---:|---:|
| 480P × 5 s（124 帧） | 320 s | **180.2 s** | 1.78x |
| 480P × 10 s（243 帧） | 723 s | **330.3 s** | 2.19x |
| 720P × 5 s（124 帧） | 900 s | **410.6 s** | 2.19x |

三个分辨率/时长档都能跑完，无崩溃、无跨墙迹象。官方标称 4–5× 是 4 步对 20 步；
本机 8 步实测 1.78–2.19×，与"8 步约 2.5×"的预期同量级但偏低——原因是短片有固定开销
（TE 编码、VAE 解码、模型加载）不随步数减少。

## 显存峰值：**必须补测，当前没有数据**

本轮只记了墙钟时间，**没有采集显存时间线**。下一步要补：

| 要测的 | 方法 | 判据 |
|---|---|---|
| `Model Initializing` 时的显存占用（LoRA patch 后） | 日志 `usable` / `loaded` 行 + `torch.cuda.max_memory_allocated` 打点 | 对比 20 步基线；若峰值升高，step0 卸载要更早触发 |
| 整卡真实峰值（任务管理器口径） | `typeperf \GPU Adapter Memory(*)\Dedicated Usage` 3 s 间隔 | 24 GB 卡是否逼近红线 |
| step0 卸载 A/B（**有钩子 vs 无钩子**） | 同 seed 同参数各跑一次 480P × 10 s | 看**是否卡死/s/it 暴跌**，不看绝对秒数；Turbo 8 步下卸载的固定代价占比更高 |

当前钩子状态：**已 revert**（`step0_free.py --revert`），内核恢复无钩子状态，
8188 已停。重启后跑 A/B 时若要"有钩子"组，先 `--install` 再重启。

## 关键判断（不受显存数据影响的部分）

1. **LoRA 与 step0 卸载不冲突**：`unload_all_models()` 只清 GPU 权重映射，`self.patches`
   留在 CPU（代码已核实 `sd.py:125-126` / `model_management.py:2190`），重载时重新 patch。
2. **step0 卸载的目的不是提速**：短片不卸可能也没事（本机此前 315.3→330.5 s 的 +15 s
   是"不卸也没爆"的场景）；它的价值在长片/高分防止爆显存后系统换页卡死。
3. **不要和缓存节点叠加**：8 步下缓存节点没机会命中，收益归零。Turbo 和 Cache 二选一。

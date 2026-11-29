# Turbo LoRA 在 Sulphur 3 上的适配问题与修复

> 2026-11-29。记录了「Turbo LoRA 报错 → 找到正确 LoRA」的完整排查，避免以后重踩。

## 1. 现象

用 `workflows/sulphur_t2v_8b_heretic_turbo.json`（引用 `minimax_h3_turbo_v4_step600_ema_comfy.safetensors`）跑，报：

```
ERROR lora diffusion_model.blocks.N.adaln_proj.linear.weight shape '[96768, 8]' is invalid for input of size 260112384
```

（blocks 5–49 每个都报一次）。

## 2. 根因（实测确认，非猜测）

用 safetensors header + GGUF reader 逐层核对维度：

| 对象 | adaln_proj.linear.weight | 结论 |
|---|---|---|
| 本机 `Sulphur-3-Q4_K_M.gguf`（GGUF orig_shape） | `[96768, 8]` | 本机实际 |
| 官方 `s3_w4a8.safetensors` | `[96768, 8]` | 同 |
| 原版 `minimax_h3_fl2va_pruned_int8_convrot` | `[96768, 8]` | 同 |
| 原版 `minimax_h3_fl2va_bf16`（**全量**，66 GB） | `[96768, 2688]` | 唯一不同的 |
| `minimax_h3_turbo_v4_step600_ema_comfy.safetensors`（QrusherZA） | `lora_A [16,2688]` / `lora_B [96768,16]` | 按**全量**训练 |
| `minimax_h3_turbo_v4_step600_ema.safetensors`（larryvrh 原版，Range 读头） | `lora_A [16,2688]` / `lora_B [96768,16]` | 同上 |

**结论**：这两个 Turbo LoRA 都是给**全量 H3**（adaln 输入 2688）训练的；pruned 类模型（含 Sulphur）把时间编码器换成 8 维曲线表（`adaln_t_table`），adaln 层变成 `[out,8]`。ComfyUI 加载时 51 个 adaln patch 无法 reshape，逐个报错并跳过。

**关键点**：报错里的 `[96768,8]` 不是 rank8 的 LoRA，而是**模型权重的 packed/逻辑 shape**；`260112384 = 96768×2688` 是 LoRA delta 的元素数。之前「加载了另一个 rank8 文件」的猜测是错的，此处更正。

## 3. 影响

- 11-29 那组 Turbo 实测 **180.2 / 330.3 / 410.6 s** 是「8 步 + adaln LoRA 部分失败」的结果，**不是完整 Turbo LoRA 的收益**，画质不可信。
- 但社区实测（smeltcore）指出：**ComfyUI 会跳过不兼容部分、应用其余**，对多数 LoRA 输出与原版一致；对 turbo LoRA 这部分损失可能显著。

## 4. 修复：换成 pruned 适配版

`dipjeb/MiniMax-H3-Turbo-LoRA-Pruned` → `minimax_h3_turbo_v4_step600_ema_pruned-adaln-port.safetensors`（795 MB）：

- 把 51 个 adaln LoRA pair 用最小二乘重投影到 pruned 曲线基（`silu(t_emb) ≈ c + V·adaln_t_table`，相对残差 9.0e-05），存成 ComfyUI 原生 full delta：
  - `<module>.diff` = `[96768, 8]`（权重 delta）
  - `<module>.diff_b` = `[96768]`（bias delta）
- 其余 backbone tensors 原样保留。
- 用标准 `Load LoRA (Model Only)`，无需自定义节点，无报错。
- Header 实测：`blocks.9.adaln_proj.linear.diff [96768,8]` / `.diff_b [96768]`，与本机 Sulphur 完全匹配。

## 5. 部署方式（不影响 20 步链路）

- 新 LoRA 加到 `models\loras\`，**不删**旧的两个（供对照）。
- 只改 turbo 资产：`bat\gen_sulphur_multisegment-4b-turbo.py` 与 `tools\make_workflows.py` 的 `lora_name` 指向新文件；12 条 turbo 工作流重生成。
- 20 步的脚本、工作流、模型清单**零改动**。

## 6. 其他可行路线（社区资料，供参考）

- `larryvrh` 官方节点在 discussion #11 说「Node updated for pruned base」，但有用户反馈 pull master 后仍报错——不优先。
- `xueyeshengdan/ComfyUI-H3-LoRA-ShapeFilter`：自动跳过形状不兼容的 LoRA pair，不改权重。
- `ModelTC/Minimax-H3-Turbo` issue #7：社区 pruned 转换版直接删掉 51 个 AdaLN adapter（元数据明说 4-step 行为可能退化），dipjeb 版是重投影保留，理论上更好。
- **预烘蒸馏的整模型**（如 OliviaRossi 的 s3+10ErosMax+DMAD+PDMD merge、TenStrip 8-step）绕过 LoRA 兼容问题——但那是另一个模型，不是给 Sulphur Q4_K_M 套 LoRA。

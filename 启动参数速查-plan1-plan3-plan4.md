# 启动参数速查：plan1 / plan3 / plan4

> 2026-11-29。**按用途分三个独立环境**，不要混用参数。
> plan1 = 原生 H3 基准线；plan3 = HyperFlow 6 步快档；plan4 = Sulphur 3（plan1 的去审查增强）。

## 0. 一屏对照（核心差异）

| 参数 | plan1（H3 20 步） | plan3（HyperFlow 6 步） | plan4（Sulphur 20/8 步） |
|---|:---:|:---:|:---:|
| `--use-ck-attention` | ✅ | ✅ | ✅ |
| `--preview-method auto` | ✅ | ✅ | ✅ |
| `--disable-smart-memory` | ✅ | ✅ | ✅ |
| `--cache-none` | ✅ | ✅ | ✅ |
| `--fp16-intermediates` | ✅ | ✅ | ✅ |
| `--enable-dynamic-vram` | ✅（显式） | 默认（ROCm 7.14+） | 默认（ROCm 7.14+） |
| `--disable-pinned-memory` | ✅ | ❌ | ❌ **← 缺，20s 长片换页嫌疑** |
| `--reserve-vram 6` | ✅ | ❌ | ❌（摘掉后 usable 反而回到 15,299 MB） |
| `--windows-standalone-build` | ✅（bat） | — | — |

**最大差异**：plan1 有 `--disable-pinned-memory`，plan3/plan4 没有。plan1 §10.6 实测："关掉 Windows 默认锁 ~40% RAM 的缓冲，OOM-kill → 完整 15 s，仅此一条 flag 之差"。plan4 跑 20 s（481 帧）出现"几小时"很可能就是缺这条导致系统换页。

## 1. plan1 — 旧 portable（原生 MiniMax H3，20 步）

**启动方式**：bat（不是 Desktop 参数框）
**脚本**：`D:\localAI\ComfyUI-last\ComfyUI_windows_portable\run_amd_gpu_enable_dynamic_vram.bat`

```bat
@echo off
set PYTHON=.\python_embeded\python.exe
set TARGET=ComfyUI\main.py
%PYTHON% -s %TARGET% --windows-standalone-build --enable-dynamic-vram \
  --disable-pinned-memory --fp16-intermediates --disable-smart-memory \
  --reserve-vram 6 --cache-none --use-ck-attention
pause
```

**环境**：python_embeded 3.12 / torch 2.13.0+rocm10.1 / 内核 v0.39.2 / comfy-kitchen 0.2.37
**关键**：`--disable-pinned-memory` 是 20 s 长片能跑 2391 s 的前提之一。

> 注：Desktop 里 plan1 实例注册的 launchArgs 是 `--windows-standalone-build --disable-auto-launch`，
> 那是"不自动开浏览器"的壳参数；真正生效的是上面 bat 里的那串。

## 2. plan3 — Comfy Desktop（HyperFlow H3 Flash，6 步快档）

**启动方式**：Comfy Desktop 参数框
**配置位置**：`C:\Users\GAME\AppData\Roaming\Comfy Desktop\installations.json` → plan3 实例的 `launchArgs`
**安装路径**：`D:\localAI\plan3\Comfy-Desktop\ComfyUI-Installs\ComfyUI`

```
--enable-manager --use-ck-attention --preview-method auto --disable-smart-memory --cache-none --fp16-intermediates
```

Desktop 实际命令（自动拼出）：
```
python -s ComfyUI\main.py --feature-flag show_signin_button=true --enable-assets --enable-manager \
  --extra-model-paths-config "...\Comfy Desktop\instance-model-paths\inst-<id>.yaml" \
  --input-directory ... --output-directory ... \
  --use-ck-attention --preview-method auto --disable-smart-memory --cache-none --fp16-intermediates
```

**环境**：standalone Python 3.13.12 / torch 2.12.0+rocm7.14 / 内核 0.45.2 / comfy-kitchen 0.2.40 / comfy-aimdo 0.6.0
**说明**：`--enable-manager` / `--feature-flag` / `--enable-assets` / 路径参数都是 Desktop 自带，不要手删。
`--fast-disk` 不写（按磁盘类型自动判定）；`--reserve-vram` / `--disable-pinned-memory` 试过会降 usable，不写。

## 3. plan4 — Comfy Desktop（Sulphur 3，20 步 / Turbo 8 步）

**启动方式**：Comfy Desktop 参数框
**配置位置**：`C:\Users\GAME\AppData\Roaming\Comfy Desktop\installations.json` → plan4 实例的 `launchArgs`
**安装路径**：`C:\plan4\plan4`

```
--enable-manager --use-ck-attention --preview-method auto --disable-smart-memory --cache-none --fp16-intermediates
```

**环境**：standalone Python 3.13.12 / torch 2.12.0+rocm7.14 / 内核 0.46.3 / comfy-kitchen 0.2.41 / comfy-aimdo 0.6.0

**⚠️ 建议补一条**（解决 20 s 长片几小时的问题）：
```
--enable-manager --use-ck-attention --preview-method auto --disable-smart-memory --cache-none --fp16-intermediates --disable-pinned-memory
```

## 4. 参数逐条说明（来源：plan3 §3 / plan1 §10.6）

| 参数 | 作用 | 代价 / 注意 |
|---|---|---|
| `--use-ck-attention` | comfy-kitchen INT8 attention | 采样快一个数量级；kernel 不支持直接 exit(-1)；0.2.37 起生图也可用 |
| `--preview-method auto` | latent2rgb 缩略图预览 | 对 latent 小矩阵乘，不占权重显存 |
| `--disable-smart-memory` | 装不下就退回系统内存，而非尽量留显存 | 编码器用完就退，给 DiT 让路 |
| `--cache-none` | NullCache，每次运行所有节点重算 | 省 RAM/VRAM；代价是每次重新编码提示词 |
| `--fp16-intermediates` | 节点间中间张量 fp16 | 压采样激活，长片多窗口能站住的前提 |
| `--enable-dynamic-vram` | 按层流式加载 DiT | ROCm 7.14+ 默认开；显式传也无害 |
| `--disable-pinned-memory` | 关掉 Windows 默认锁 ~40% RAM 的缓冲 | 防内存锁死→换页；plan1 20s 长片关键 |
| `--reserve-vram 6` | 预留 6 GB 显存 | plan1 用；plan3 实测摘掉后 usable 从 9,634 回到 15,299 MB，故不写 |

## 5. 改参数的正确方式

- **plan1**：直接编辑 bat（改完重开窗口）。
- **plan3 / plan4**：Desktop 设置里的"启动参数"框，改完**完全退出 Desktop 再开**（只点实例 Stop/Start 会用旧 argv）。
  验证：`curl -s http://127.0.0.1:8188/system_stats` 看 `argv` 字段。
- 改 `installations.json` 也可以，但 Desktop UI 修改会覆盖它——以 UI 为准。

## 6. 未验证

- `--disable-pinned-memory` 在 plan4 的 0.46.3 + ROCm 7.14 下未做同 seed A/B；plan1 的验证是在 0.38/0.39 + ROCm 7.2 上做的。
- plan3 是否也需要补这条 flag 未测（plan3 甜点是 5 s，headroom 充足，可能不需要）。

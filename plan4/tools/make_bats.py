# -*- coding: utf-8 -*-
"""给 plan4/bat 的每个 py 生成同名 .bat 启动器（一次性工具，幂等）。

bat 格式统一：cd 到 bat 目录 → 用 plan4 的 .venv python 跑脚本 → %* 转发参数。
双击 = 用脚本默认参数（交互脚本进交互模式）；命令行可带任意参数。
"""
import os

SRC_BAT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bat")
# bat 用相对路径：%~dp0 = bat 自身所在目录，可随目录搬迁不硬编码
RUNTIME_BAT = "%~dp0."  # %~dp0 以反斜杠结尾，直接加引号会被 CMD 当转义；补 "." 规避
PY = r"%~dp0..\plan4\ComfyUI\.venv\Scripts\python.exe"

DESC = {
    "gen_sulphur": "20 步多段生成（4B 档，t2v/首帧续接）。默认 480P/5s，交互问提示词。",
    "gen_sulphur_turbo": "8 步 Turbo LoRA 生成（官方推荐加速）。默认 480P/5s。",
    "gen_h3_multisegment-8b": "8B stock int8 多段生成。默认 480P/5s。",
    "gen_h3_multisegment-8b-heretic": "8B heretic int8 多段生成。默认 480P/5s。",
    "gen_h3_ref2va-8b": "8B stock 参考图生视频。需 --ref 指定参考图。",
    "gen_h3_ref2va-8b-heretic": "8B heretic 参考图生视频。需 --ref 指定参考图。",
    "gen_h3_scenes-8b": "8B stock 分镜生成（### 切块）。需 --prompt-file。",
    "gen_h3_scenes-8b-heretic": "8B heretic 分镜生成（### 切块）。需 --prompt-file。",
    "gen_h3_scenes_ref-8b": "8B stock 带参考图分镜。需 --prompt-file + --ref-dir/--ref-image。",
    "gen_h3_scenes_ref-8b-heretic": "8B heretic 带参考图分镜。需 --prompt-file + --ref。",
    "gen_extract_frames": "抽帧工具（首/中/末帧 → PNG）。交互模式拖入视频。",
    "gen_h3_qc_frames": "帧质检工具（均匀抽帧 + contact sheet）。交互模式拖入视频。",
    "free_vram": "调 /free 卸载模型、释放显存。",
    "run_workflow": "通用提交器：run_workflow.py <工作流名> [参数]。工作流名见 API_workflows/。",
    "step0_free": "step0 卸 DiT 钩子：--install / --revert / --status（改内核需重启）。",
    "clear_history": "清空 ComfyUI /history（--size 只查看条数不清空）。",
}


def main():
    made = []
    for name in sorted(os.listdir(SRC_BAT)):
        if not name.endswith(".py") or name.startswith("make_"):
            continue
        stem = name[:-3]
        desc = DESC.get(stem, "plan4 生成/工具脚本。")
        lines = [
            "@echo off",
            "chcp 65001 >nul",
            f"rem {desc}",
            f"rem 双击=默认参数；命令行可加参数，例：{stem} --size 1280x720 --steps 8",
            f'cd /d "{RUNTIME_BAT}"',
            f'set "PY={PY}"',
            'if not exist "%PY%" set "PY=C:\\plan4\\plan4\\ComfyUI\\.venv\\Scripts\\python.exe"',
            'if not exist "%PY%" (echo [ERROR] python.exe not found & pause & exit /b 1)',
            f'"%PY%" {name} %*',
            "pause",
        ]
        with open(os.path.join(SRC_BAT, stem + ".bat"), "w", encoding="utf-8") as f:
            f.write("\r\n".join(lines) + "\r\n")
        made.append(stem + ".bat")
    print(f"generated {len(made)} bat files:")
    for m in made:
        print(" ", m)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

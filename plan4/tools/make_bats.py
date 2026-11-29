# -*- coding: utf-8 -*-
"""给 plan4/bat 每个 py 生成同名 .bat 启动器（幂等）。

递归遍历功能子目录，bat 写在脚本同目录；bat 用系统 PATH 的 python + %~dp0 定位自身。
生成脚本统一命名 gen_sulphur_<功能>-<4b|8b|8b-heretic>[-turbo]，描述由名字推导。
"""
import os

BAT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bat")
TOOL_DESC = {
    "gen_extract_frames": "抽帧工具（首/中/末帧 → PNG）。交互模式拖入视频。",
    "gen_h3_qc_frames": "帧质检工具（均匀抽帧 + contact sheet）。交互模式拖入视频。",
    "free_vram": "调 /free 卸载模型、释放显存。",
    "run_workflow": "通用提交器：run_workflow.py <工作流名> [参数]。工作流名见 API_workflows/。",
    "step0_free": "step0 卸 DiT 钩子：--install / --revert / --status。",
    "clear_history": "清空 ComfyUI /history（--size 只查看条数不清空）。",
}


def desc_for(stem):
    if not stem.startswith("gen_sulphur_"):
        return TOOL_DESC.get(stem, "plan4 工具脚本。")
    parts = stem[len("gen_sulphur_"):].split("-")
    turbo = parts[-1] == "turbo"
    te = "-".join(parts[1:-1] if turbo else parts[1:])
    return "%s / %s / %s，Sulphur-3 Q4_K_M。" % (parts[0], te, "Turbo 8 步" if turbo else "20 步")


def main():
    made = []
    for root, dirs, files in os.walk(BAT):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for fn in files:
            if not fn.endswith(".py"):
                continue
            stem = fn[:-3]
            lines = [
                "@echo off",
                "chcp 65001 >nul",
                "rem " + desc_for(stem),
                "rem 双击=默认参数；命令行可加参数，例：%s --size 1280x720 --steps 8" % stem,
                'cd /d "%~dp0."',
                "python %s %%*" % fn,
                "pause",
            ]
            with open(os.path.join(root, stem + ".bat"), "w", encoding="utf-8", newline="") as f:
                f.write("\r\n".join(lines) + "\r\n")
            made.append(os.path.relpath(os.path.join(root, stem + ".bat"), BAT))
    print("generated %d bat files" % len(made))
    for m in made:
        print("  " + m)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

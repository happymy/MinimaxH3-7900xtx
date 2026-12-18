# -*- coding: utf-8 -*-
"""生成 plan4/long 的 16 个专用 bat（4 任务 × 2 步数档 × 2 预设）。

每个 bat 固定 preset/task/steps 并透传额外参数（--image / --last-image / --out / --seed ...）。
UTF-8 无 BOM + CRLF；可重复运行覆盖。

    python make_bats.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = ("t2v", "i2v", "flf2v", "ref2v")
MODES = ((8, "turbo", "Turbo 8 步（带 Turbo LoRA）"), (20, "20step", "标准 20 步（无 Turbo LoRA）"))
PRESETS = (("480p447", "480P 447f"), ("720p192", "720P 192f"))
EXTRA_HELP = {
    "t2v": "双击=默认参数；命令行可追加参数，例：%s --out out.mp4 --seed 123",
    "i2v": "需 --image（首帧）；例：%s --image first.png --out out.mp4",
    "flf2v": "需 --image（首帧）和 --last-image（尾帧）；例：%s --image first.png --last-image last.png --out out.mp4",
    "ref2v": "需 --image（参考图）；例：%s --image ref.png --out out.mp4",
}


def build_bat(task, steps, mode_label, mode_desc, preset, preset_label):
    name = "run_%s_%s_%s" % (task, mode_label, preset)
    lines = [
        "@echo off",
        "chcp 65001 >nul",
        "rem 长片档 %s / %s / %s。" % (task, preset_label, mode_desc),
        "rem " + EXTRA_HELP[task] % name,
        'cd /d "%~dp0."',
        "python run_long.py %s --task %s --steps %d %%*" % (preset, task, steps),
        "pause",
        "",
    ]
    return name + ".bat", "\r\n".join(lines)


def main():
    for task in TASKS:
        for steps, mode_label, mode_desc in MODES:
            for preset, preset_label in PRESETS:
                fname, text = build_bat(task, steps, mode_label, mode_desc, preset, preset_label)
                with open(os.path.join(HERE, fname), "w", encoding="utf-8", newline="") as f:
                    f.write(text)
                print("generated", fname)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

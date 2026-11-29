# -*- coding: utf-8 -*-
"""统一所有 plan 的 .bat 为系统 PATH python + 相对 cd 格式。

只改 bat 内容，不改文件名/目录/层级。对每个 bat：
- cd /d "%~dp0."   （%~dp0 尾部反斜杠补 "." 规避 CMD 转义）
- python <同名.py> %*
- chcp 65001（UTF-8，避免中文注释乱码）
- pause

哪些目录处理由 ROOTS 指定；每个目录用 os.walk 找 *.bat，按同名 .py 是否存在决定是否改
（只改「bat 旁边有同名 py」的启动器，避免误改通用脚本如 run_nock_arms.bat）。
"""
import os

ROOTS = [
    r"D:\localAI\ComfyUI-last\plan\bat",
    r"D:\localAI\ComfyUI-last\plan",          # 顶层散落 bat（bak/ ck_ab 等）单独判断
    r"D:\localAI\ComfyUI-last\plan2",
    r"D:\localAI\plan3\Comfy-Desktop",
]


def make_bat(py_name):
    lines = [
        "@echo off",
        "chcp 65001 >nul",
        'cd /d "%~dp0."',
        "python %s %%*" % py_name,
        "pause",
    ]
    return "\r\n".join(lines) + "\r\n"


def main():
    changed, skipped = [], []
    for root in ROOTS:
        if not os.path.isdir(root):
            continue
        for dirpath, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git")]
            for f in files:
                if not f.lower().endswith(".bat"):
                    continue
                bp = os.path.join(dirpath, f)
                py = os.path.join(dirpath, f[:-4] + ".py")
                if not os.path.isfile(py):
                    skipped.append(bp)
                    continue
                with open(bp, "w", encoding="utf-8", newline="") as fh:
                    fh.write(make_bat(f[:-4] + ".py"))
                changed.append(bp)

    print("changed %d bat files:" % len(changed))
    for p in changed:
        print("  ", p)
    print("skipped %d (no sibling .py):" % len(skipped))
    for p in skipped:
        print("  ", p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

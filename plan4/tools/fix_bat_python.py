# -*- coding: utf-8 -*-
"""修复审计发现的非 PATH bat：把所有硬编码 python 改成系统 PATH 的 `python`。

针对：
- plan3/bat/ 下 13 个（C:\Comfy-Desktop\...\.venv\python.exe -X utf8 "%~dp0*.py" %*）
- plan4\bat\run_sulphur.bat（C:\plan4\...\.venv\python.exe gen_sulphur_multisegment-4b.py ...）
- plan\ck_ab_20261002\run_nock_arms.bat（set PY=...\python_embeded\python.exe）

原则：只改 python 执行体，不改参数/路径/结构。
"""
import os
import re

ROOT = r"C:\Users\GAME\Documents\GitHub\MinimaxH3-7900xtx"

# 匹配三种硬编码 python 调用，统一替换为 python（PATH）
PATTERNS = [
    # "C:\...\.venv\Scripts\python.exe" -X utf8 "%~dp0foo.py" %*
    (re.compile(r'^"[^"]*\.venv\\Scripts\\python\.exe"\s+-X\s+utf8\s+"%~dp0([^"]+\.py)"\s+%\*\s*$', re.I),
     r'python "%~dp0\1" %*'),
    # "C:\...\.venv\Scripts\python.exe" gen_sulphur_multisegment-4b.py ...（无 %*）
    (re.compile(r'^"[^"]*\.venv\\Scripts\\python\.exe"\s+(\S+\.py\s+.*)$', re.I),
     r'python \1'),
    # set PY=...\python_embeded\python.exe
    (re.compile(r'^set PY=.*python\.exe\s*$', re.I),
     'set PY=python'),
]


def fix(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().split("\n")
    out, n = [], 0
    for line in lines:
        s = line.rstrip("\r")
        new = s
        for pat, rep in PATTERNS:
            m = pat.match(s)
            if m:
                new = m.expand(rep)
                break
        if new != s:
            n += 1
        out.append(new)
    if n:
        with open(path, "w", encoding="utf-8", newline="\r\n") as f:
            f.write("\n".join(out) + "\n")
    return n


def main():
    targets = []
    for pd in ("plan", "plan3", "plan4"):
        base = os.path.join(ROOT, pd)
        for dp, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                if f.lower().endswith(".bat"):
                    targets.append(os.path.join(dp, f))

    total = 0
    for bp in targets:
        n = fix(bp)
        if n:
            print("fixed %d line(s): %s" % (n, bp))
            total += n
    print("total lines fixed:", total)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

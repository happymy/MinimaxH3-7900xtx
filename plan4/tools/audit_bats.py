# -*- coding: utf-8 -*-
"""审计所有 plan 的 .bat：
1) python 是否走系统 PATH（而不是硬编码 .venv/绝对路径）
2) bat 是否有同名 .py（缺失 = 指向不存在的脚本）
3) 统计汇总

只读，不改文件。输出：
  - 每个有问题的 bat 一行：路径 | 问题 | 当前 python 行
  - 汇总：总数 / PATH 合规 / 非 PATH / 缺 py
"""
import os
import re

ROOT = r"C:\Users\GAME\Documents\GitHub\MinimaxH3-7900xtx"
PLAN_DIRS = ["plan", "plan2", "plan3", "plan4"]

# 合规：python <script> 或 py -3 <script>（PATH 启动器）
PATH_RE = re.compile(r'^\s*(python|py\s+-3|python3)\s+\S+\.py', re.I)


def main():
    total = path_ok = bad = 0
    issues = []
    for pd in PLAN_DIRS:
        base = os.path.join(ROOT, pd)
        if not os.path.isdir(base):
            continue
        for dp, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                if not f.lower().endswith(".bat"):
                    continue
                total += 1
                bp = os.path.join(dp, f)
                with open(bp, encoding="utf-8", errors="replace") as fh:
                    lines = [l.rstrip("\r\n") for l in fh]
                py_lines = [l for l in lines if re.search(r'\.py\b', l, re.I)
                            and not l.strip().startswith("rem")]
                # 识别 set PY=python 这种间接 PATH 调用
                py_var_path = any(re.match(r'^\s*set\s+PY\s*=\s*python\s*$', l, re.I) for l in lines)
                uses_path = py_var_path or any(PATH_RE.match(l) for l in py_lines)
                # 同目录任意 .py 都算存在（bat 可能调非同名的 py，如 run_sulphur -> gen_sulphur_multisegment-4b.py）
                py_sibling = os.path.isfile(os.path.join(dp, f[:-4] + ".py")) or any(
                    x.endswith(".py") for x in os.listdir(dp))
                problems = []
                if not uses_path:
                    problems.append("NON-PATH")
                if not py_sibling:
                    problems.append("MISSING-PY")
                if problems:
                    bad += 1
                    cmd = py_lines[0].strip() if py_lines else "(no .py line)"
                    issues.append((bp, ",".join(problems), cmd))
                else:
                    path_ok += 1

    print("total=%d  path-ok=%d  issues=%d" % (total, path_ok, bad))
    for bp, prob, cmd in issues:
        print("[%s] %s\n    -> %s" % (prob, bp, cmd))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

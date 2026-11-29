# -*- coding: utf-8 -*-
"""历史一次性工具，2026-11-29 已执行完毕，勿重跑（下方旧名映射是当时的记录）。
把 plan4/bat 的扁平脚本按功能分目录（对齐 plan1/plan3 结构），
并把所有脚本的默认提示词从老格式 prompt.txt 改为新格式 prompt_s3.json。

映射（源文件名 -> 目标目录）：
  gen_sulphur*.py            -> multisegment/   （4B 20步 / Turbo 8步）
  gen_h3_multisegment-8b*.py -> multisegment/   （8B / 8B-heretic）
  gen_h3_ref2va-8b*.py       -> ref2va/
  gen_h3_scenes-8b*.py       -> scenes/
  gen_h3_scenes_ref-8b*.py   -> scenes_ref/
  gen_extract_frames.py      -> extract_frames/
  gen_h3_qc_frames.py        -> qc_frames/
  free_vram.py               -> free_vram/
  clear_history.py           -> clear_history/
  step0_free.py              -> step0_free/
  run_workflow.py            -> 留根目录（通用提交器）

每个生成目录放一份 prompt_s3.json（S3 JSON 结构化提示词，直接作为 caption 字符串提交）。
脚本改造：read_prompt_file 支持 .json（原样返回），默认提示词文件名 prompt_s3.json。
"""
import os
import shutil

BAT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bat")
PROMPT_SRC = os.path.join(BAT, "prompt_s3.json")

MAP = {
    "gen_sulphur.py": "multisegment",
    "gen_sulphur_turbo.py": "multisegment",
    "gen_h3_multisegment-8b.py": "multisegment",
    "gen_h3_multisegment-8b-heretic.py": "multisegment",
    "gen_h3_ref2va-8b.py": "ref2va",
    "gen_h3_ref2va-8b-heretic.py": "ref2va",
    "gen_h3_scenes-8b.py": "scenes",
    "gen_h3_scenes-8b-heretic.py": "scenes",
    "gen_h3_scenes_ref-8b.py": "scenes_ref",
    "gen_h3_scenes_ref-8b-heretic.py": "scenes_ref",
    "gen_extract_frames.py": "extract_frames",
    "gen_h3_qc_frames.py": "qc_frames",
    "free_vram.py": "free_vram",
    "clear_history.py": "clear_history",
    "step0_free.py": "step0_free",
}

# 生成类脚本（需要改默认提示词 + read_prompt_file）
GEN_SCRIPTS = {k for k, v in MAP.items() if v in ("multisegment", "ref2va", "scenes", "scenes_ref")}


def patch_script(path):
    """把默认 prompt.txt 改为 prompt_s3.json；read_prompt_file 对 .json 原样返回。"""
    with open(path, "r", encoding="utf-8") as f:
        s = f.read()
    orig = s

    # 1) 默认提示词文件名：'prompt.txt' -> 'prompt_s3.json'（脚本里所有出现处）
    s = s.replace("'prompt.txt'", "'prompt_s3.json'")
    s = s.replace('"prompt.txt"', '"prompt_s3.json"')

    # 2) read_prompt_file：对 .json 直接返回原文（S3 caption 就是 JSON 字符串）
    #    在 try 块里，读完后判断后缀
    old_read = """        try:
            with open(path, 'r', encoding=enc) as f:
                return f.read().strip()
        except UnicodeDecodeError:
            continue"""
    new_read = """        try:
            with open(path, 'r', encoding=enc) as f:
                text = f.read().strip()
            if path.lower().endswith('.json'):
                import json as _json
                _json.loads(text)  # 校验 JSON 合法性，原样返回作为 caption
            return text
        except (UnicodeDecodeError, ValueError):
            continue"""
    if old_read in s:
        s = s.replace(old_read, new_read)

    # 3) 提示文字（可选，避免误导）
    s = s.replace('发现 prompt.txt', '发现 prompt_s3.json')
    s = s.replace('从文件读提示词（UTF-8/GBK 自动识别，内容整文件为一条）',
                  '从文件读提示词（.json=S3结构化JSON原样提交；.txt=UTF-8/GBK纯文本）')

    if s != orig:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
        return True
    return False


def main():
    moved, patched = [], []
    for name, sub in MAP.items():
        src = os.path.join(BAT, name)
        if not os.path.isfile(src):
            print("SKIP (missing):", name)
            continue
        dst_dir = os.path.join(BAT, sub)
        os.makedirs(dst_dir, exist_ok=True)
        for ext in (".py", ".bat"):
            f = name[:-3] + ext
            sf = os.path.join(BAT, f)
            if os.path.isfile(sf):
                shutil.move(sf, os.path.join(dst_dir, f))
        moved.append((name, sub))

    # 生成目录放 prompt_s3.json（统一新格式）
    for sub in ("multisegment", "ref2va", "scenes", "scenes_ref"):
        d = os.path.join(BAT, sub)
        os.makedirs(d, exist_ok=True)
        shutil.copyfile(PROMPT_SRC, os.path.join(d, "prompt_s3.json"))

    # 改脚本默认提示词格式
    for name in GEN_SCRIPTS:
        sub = MAP[name]
        p = os.path.join(BAT, sub, name)
        if os.path.isfile(p) and patch_script(p):
            patched.append(name)

    print("moved %d scripts into %d dirs" % (len(moved), len(set(MAP.values()))))
    print("patched %d scripts to use prompt_s3.json" % len(patched))
    for name in patched:
        print("  patched:", name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

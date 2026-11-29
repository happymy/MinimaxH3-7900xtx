# -*- coding: utf-8 -*-
"""从 8B ref2va 脚本生成 4B 版：TE 三件套换成 4B，CLIP 节点按 4B 工作流改写。"""
import os
import re

BAT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bat")
SRC = os.path.join(BAT, "ref2va", "gen_sulphur_ref2va-8b.py")
DST = os.path.join(BAT, "ref2va", "gen_sulphur_ref2va-4b.py")
BAT_DST = os.path.join(BAT, "ref2va", "gen_sulphur_ref2va-4b.bat")

with open(SRC, encoding="utf-8") as f:
    s = f.read()

s = s.replace("【8B 文本编码器版】", "【4B 文本编码器版】")
s = re.sub(
    r"与 gen_sulphur_ref2va-4b\.py（4B 版）唯一的差别是文本编码器三件套：.*?ref2va/r2v 主力档。",
    "与 gen_sulphur_ref2va-8b.py 唯一的差别是文本编码器三件套：4B GGUF 走 CLIPLoaderGGUF + "
    "ClipProjApply，8B 走 ClipProjLoader。两档共用 Sulphur DiT / VAE / 采样参数。",
    s, flags=re.S)
s = s.replace("8B 编码期峰值约 11-12 GB（4B 约 3.6 GB）。8B 与 DiT 不能同时驻留，",
              "4B 编码期峰值约 3.6 GB。TE 与 DiT 不驻留同一阶段，")
s = s.replace("CLIP_NAME = 'qwen3vl_8b_int8_convrot.safetensors'",
              "CLIP_NAME = 'qwen3-vl-4b-heretic-Q4_K_M.gguf'")
s = s.replace("CLIP_TYPE = 'boogu'", "CLIP_TYPE = 'krea2'")
s = s.replace("CLIP_PROJ = 'mmh3-8b-ClipProj-v3.1.safetensors'",
              "CLIP_PROJ = 'mmh3-4b-ClipProj-v3.1.safetensors'")

OLD_NODE = ("'2': {'class_type': 'ClipProjLoader', 'inputs': {'clip_name': CLIP_NAME, "
            "'type': CLIP_TYPE, 'projection': CLIP_PROJ, 'device': 'cuda:0', 'mode': 'dynamic'}},")
NEW_NODE = ("'2': {'class_type': 'CLIPLoaderGGUF', 'inputs': {'clip_name': CLIP_NAME, 'type': CLIP_TYPE}},\n"
            "         '2b': {'class_type': 'ClipProjApply', 'inputs': {'clip': ['2', 0], 'projection': CLIP_PROJ}},")
if s.count(OLD_NODE) != 2:
    raise SystemExit("expected 2 ClipProjLoader nodes, got %d" % s.count(OLD_NODE))
if s.count("'clip': ['2', 0]") != 2:
    raise SystemExit("expected 2 clip refs, got %d" % s.count("'clip': ['2', 0]"))
# 先把主节点的 clip 引用改到 2b，再插入 ClipProjApply（它的输入必须仍指向 2，否则自引用）
s = s.replace("'clip': ['2', 0]", "'clip': ['2b', 0]")
s = s.replace(OLD_NODE, NEW_NODE)
if "'2b': {'class_type': 'ClipProjApply', 'inputs': {'clip': ['2b', 0]" in s:
    raise SystemExit("BUG: ClipProjApply self-reference")

with open(DST, "w", encoding="utf-8", newline="\n") as f:
    f.write(s)

bat = ('@echo off\r\n'
       'chcp 65001 >nul\r\n'
       'rem 4B 参考图生视频（CLIPLoaderGGUF + ClipProjApply）。需 --ref 指定参考图。\r\n'
       'rem 双击=默认参数；命令行可加参数，例：gen_sulphur_ref2va-4b --size 1280x720 --steps 8\r\n'
       'cd /d "%~dp0."\r\n'
       'python gen_sulphur_ref2va-4b.py %*\r\n'
       'pause\r\n')
with open(BAT_DST, "w", encoding="utf-8", newline="") as f:
    f.write(bat)

print("created:", DST, BAT_DST)

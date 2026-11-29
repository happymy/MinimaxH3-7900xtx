# -*- coding: utf-8 -*-
"""列出 plan4/bat 全部生成脚本的模型 / TE / 步数 / turbo 状态。"""
import os
import re

BAT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bat")
KEYS = ("GGUF_UNET", "GGUF_REF2VA", "GGUF_FL2VA", "CLIP_NAME", "CLIP_TYPE",
        "CLIP_PROJ", "STEPS_DEFAULT", "LORA", "LORA_NAME", "LORA_STRENGTH")

print("%-46s %-26s %-44s %-5s %s" % ("script", "DiT", "TE", "steps", "turbo"))
print("-" * 150)
for root, dirs, files in os.walk(BAT):
    dirs[:] = [d for d in dirs if d != "__pycache__"]
    for fn in sorted(files):
        if not fn.endswith(".py"):
            continue
        p = os.path.join(root, fn)
        with open(p, encoding="utf-8", errors="replace") as f:
            s = f.read()
        vals = {}
        for k in KEYS:
            m = re.search(r"^%s\s*=\s*['\"]?([^'\"]+?)['\"]?\s*(?:#|$)" % k, s, re.M)
            if m:
                vals[k] = m.group(1)
        steps = vals.get("STEPS_DEFAULT", "?")
        has_lora = bool(re.search(r"LoraLoader|lora_name|LoRA|LORA", s, re.I))
        rel = os.path.relpath(p, BAT).replace("\\", "/")
        print("%-46s %-26s %-44s %-5s %s" % (
            rel,
            vals.get("GGUF_UNET") or vals.get("GGUF_REF2VA") or "-",
            vals.get("CLIP_NAME", "-"),
            steps,
            "YES" if has_lora else "-"))

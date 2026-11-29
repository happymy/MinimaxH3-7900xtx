# -*- coding: utf-8 -*-
"""从 plan1 的功能提示词生成 plan4 的 S3 JSON，并同步参考图。

- multisegment 保留现有精写 JSON（本就来自 plan1），不覆盖。
- ref2va / scenes / scenes_ref 按 ### 分块逐块转 S3 JSON schema；
  块间仍用 ### 分隔，脚本的 split_prompt_blocks() 照常工作。
- 顺带修 read_prompt_file 里对整文件 json.loads 的 bug（多块 JSON 会误判非法）。
- 参考图 1_女孩.png / 2_男孩.png 复制到 ref2va/img、scenes_ref/img。
"""
import json
import os
import re
import shutil

P1 = r"D:\localAI\ComfyUI-last\plan\bat"
HERE = os.path.dirname(os.path.abspath(__file__))
P4 = os.path.join(os.path.dirname(HERE), "bat")
FUNCS = ("ref2va", "scenes", "scenes_ref")

FIELDS = {
    "subject_definitions", "summary", "retention_analysis", "detailed_description",
    "integrated_multimodal_description", "overall_soundscape", "non_diegetic_music",
}
OLD_CHECK = """            if path.lower().endswith('.json'):
                import json as _json
                _json.loads(text)  # 校验 JSON 合法性，原样返回作为 caption
            return text
        except (UnicodeDecodeError, ValueError):"""
NEW_CHECK = """            return text
        except UnicodeDecodeError:"""


def split_blocks(text):
    blocks, cur = [], []
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("###") or s.startswith("==="):
            if cur:
                blocks.append("\n".join(cur).strip())
                cur = []
            continue
        if s.startswith("#"):
            continue
        cur.append(ln)
    if cur:
        blocks.append("\n".join(cur).strip())
    return [b for b in blocks if b.strip()]


def parse_fields(block):
    out, cur = {}, None
    for ln in block.splitlines():
        m = re.match(r"^([a-z_]+):\s*(.*)$", ln.strip())
        if m and m.group(1) in FIELDS:
            cur = m.group(1)
            out[cur] = [m.group(2)] if m.group(2) else []
        elif cur:
            out[cur].append(ln)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def build_caption(block):
    f = parse_fields(block)
    desc = f.get("detailed_description") or f.get("integrated_multimodal_description") or ""
    subj_def = f.get("subject_definitions") or ""
    summary = f.get("summary") or ""
    sound = f.get("overall_soundscape") or ""
    music = f.get("non_diegetic_music") or ""
    retention = f.get("retention_analysis") or ""

    subjects = []
    for m in re.finditer(r"<Subject (\d+)>\s+is\s+(.*?)(?=<Subject \d+>|$)", subj_def, re.S):
        body = " ".join(m.group(2).split()).strip()
        lm = re.match(r"the\s+(.+?)\s+in\s+<Picture", body)
        label = lm.group(1) if lm else body[:40]
        subjects.append({"label": label, "appearance": body, "position": "", "motion": "", "interaction": ""})
    if not subjects:
        cand = [s for s in sentences(desc) if re.search(r"\b(girl|boy|woman|man|person|child)\b", s, re.I)]
        subjects = [{"label": "main subject",
                     "appearance": " ".join(cand[:2]) if cand else desc[:400],
                     "position": "", "motion": "", "interaction": ""}]

    env, cam, temporal, salient = [], [], [], []
    for s in sentences(desc):
        sl = s.lower()
        if re.search(r"camera|framing|focal length|angle|lens|\bshot\b", sl):
            cam.append(s)
        elif re.search(r"backdrop|background|floor|studio|seamless|softbox|light|shadow|illumination|palette", sl):
            env.append(s)
        elif re.search(r"no captions|no logos|razor-sharp|exactly|visible|weave|strands|resolved", sl):
            salient.append(s)
        elif re.search(r"\bmov|\brais|\bhold|\bbreath|\bblink|\bstand|\bwave|\bturn|\bstep|\bdrift|\bswish|\blift", sl):
            temporal.append(s)
        else:
            env.append(s)

    audio = [x for x in (sound, music) if x.strip() and x.strip().upper() != "N/A"]
    if retention:
        salient.extend(x.strip() for x in retention.splitlines() if x.strip())

    ss = sentences(desc)
    caption = {
        "subjects": subjects,
        "objects": [],
        "environment": {
            "setting": " ".join(env) if env else "seamless pure-white studio backdrop",
            "layout": "", "background": "", "foreground": "",
        },
        "camera": {
            "framing": cam[0] if cam else "",
            "angle": "",
            "movement": " ".join(cam[1:]) if len(cam) > 1 else ("completely static" if re.search(r"static|locked", desc, re.I) else ""),
        },
        "temporal": {
            "overall_action": summary or (ss[0] if ss else ""),
            "motion_sequence": temporal[:8],
        },
        "audio_context": audio,
        "salient_details": salient[:10],
    }
    return json.dumps(caption, ensure_ascii=False, indent=2)


def main():
    patched = 0
    for root, dirs, files in os.walk(P4):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for fn in files:
            if not (fn.startswith("gen_") and fn.endswith(".py")):
                continue
            p = os.path.join(root, fn)
            with open(p, encoding="utf-8") as fh:
                s = fh.read()
            if OLD_CHECK in s:
                with open(p, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(s.replace(OLD_CHECK, NEW_CHECK))
                patched += 1

    for func in FUNCS:
        src = os.path.join(P1, func, "prompt.txt")
        if not os.path.isfile(src):
            print("SKIP prompt (missing):", func)
            continue
        with open(src, encoding="utf-8") as fh:
            text = fh.read()
        blocks = split_blocks(text)
        content = "\n###\n".join(build_caption(b) for b in blocks)
        for i, b in enumerate(content.split("\n###\n")):
            json.loads(b)  # 每块必须是合法 JSON
        dst = os.path.join(P4, func, "prompt_s3.json")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        print("prompt_s3.json:", func, len(blocks), "block(s)")

    ref_src = os.path.join(P1, "测试素材")
    imgs = [f for f in os.listdir(ref_src) if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))] \
        if os.path.isdir(ref_src) else []
    for func in ("ref2va", "scenes_ref"):
        d = os.path.join(P4, func, "img")
        os.makedirs(d, exist_ok=True)
        for im in imgs:
            shutil.copyfile(os.path.join(ref_src, im), os.path.join(d, im))
    print("refs -> ref2va/img, scenes_ref/img:", imgs)
    print("patched read_prompt_file:", patched, "scripts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

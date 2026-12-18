# -*- coding: utf-8 -*-
"""提交 plan4 长片档工作流（480P 447f / 720P 192f，均带 ContextWindows）。

4 任务（t2v / i2v / flf2v / ref2v）× 2 档（turbo 8 步 / 标准 20 步）。
独立一套：不改 API_workflows/ 与 bat/run_workflow.py。
复用 C:\\plan4\\bat\\multisegment\\gen_sulphur_multisegment-4b.py 的 submit/wait/download/concat/upload_image。

    python run_long.py 480p447 --prompt-file prompt.txt --out out.mp4
    python run_long.py 720p192 --task flf2v --image first.png --last-image last.png
    python run_long.py 480p447 --task ref2v --image ref.png --steps 20
"""
import argparse
import importlib
import json
import os
import sys
import tempfile

CORE_DIR = r"C:\plan4\bat\multisegment"
DEFAULT_PROMPT = r"C:\plan4\bat\prompt.txt"

sys.path.insert(0, CORE_DIR)
gs = importlib.import_module("gen_sulphur_multisegment-4b")

HERE = os.path.dirname(os.path.abspath(__file__))
WF_DIR = os.path.join(HERE, "API_workflows")
PRESETS = ("480p447", "720p192")
PRESET_FILES = {"480p447": "480p_447f", "720p192": "720p_192f"}
TASKS = ("t2v", "i2v", "flf2v", "ref2v")
STEPS = {8: "turbo", 20: ""}


def wf_name(task, steps, preset):
    suffix = "_" + STEPS[steps] if STEPS[steps] else ""
    return "sulphur_%s_8b_heretic%s_%s.json" % (task, suffix, PRESET_FILES[preset])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("preset", choices=PRESETS)
    ap.add_argument("--task", choices=TASKS, default="t2v")
    ap.add_argument("--steps", type=int, choices=sorted(STEPS), default=8, help="8=Turbo LoRA，20=标准非 turbo")
    ap.add_argument("--image", help="i2v / ref2v 参考图；flf2v 首帧")
    ap.add_argument("--last-image", help="flf2v 尾帧")
    ap.add_argument("--workflow", default=None, help="覆盖：直接指定 API 工作流 JSON")
    ap.add_argument("--prompt-file", default=DEFAULT_PROMPT)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    if a.task in ("i2v", "ref2v") and not a.image:
        raise SystemExit("--image required for %s" % a.task)
    if a.task == "flf2v" and (not a.image or not a.last_image):
        raise SystemExit("--image (first) and --last-image required for flf2v")

    path = a.workflow or os.path.join(WF_DIR, wf_name(a.task, a.steps, a.preset))
    with open(path, encoding="utf-8") as f:
        graph = json.load(f)

    if not os.path.exists(a.prompt_file):
        raise SystemExit("prompt file not found: %s" % a.prompt_file)
    with open(a.prompt_file, encoding="utf-8") as f:
        prompt = f.read().strip()
    if not prompt:
        raise SystemExit("prompt file is empty: %s" % a.prompt_file)

    seed = a.seed if a.seed is not None else gs.random.randint(0, 2 ** 63 - 1)
    size = None
    for node in graph.values():
        c = node["class_type"]
        if c == "MiniMaxH3ImageToVideo":
            node["inputs"]["prompt"] = prompt
            size = "%dx%d / %d 帧" % (node["inputs"]["width"], node["inputs"]["height"], node["inputs"]["length"])
        elif c == "RandomNoise":
            node["inputs"]["noise_seed"] = seed

    if a.image:
        first = gs.upload_image(a.image)
        last = gs.upload_image(a.last_image) if a.last_image else None
        for node in graph.values():
            if node["class_type"] == "LoadImage":
                node["inputs"]["image"] = last if (a.task == "flf2v" and node["inputs"]["image"] == "last.png") else first

    out = a.out or "sulphur_long_%s_%s_%dstep_%d.mp4" % (a.task, a.preset, a.steps, seed)
    print(">>> %s %s | %s | %s%s | %s | seed=%d" % (
        a.task, a.preset, size, a.steps, " 步 turbo" if STEPS[a.steps] else " 步", os.path.basename(path), seed))
    pid = gs.submit(graph)
    print("  prompt_id:", pid)
    outputs = gs.wait(pid)
    v = gs.find_video_file(outputs, ".mp4")
    if v is None:
        raise RuntimeError("outputs 中未找到 mp4: %s" % json.dumps(outputs, ensure_ascii=False)[:800])

    workdir = tempfile.mkdtemp(prefix="sulphur_long_")
    local = os.path.join(workdir, "seg0.mp4")
    sub = v.get("subfolder") or ""
    url = gs.API + "/view?filename=" + gs.urllib.parse.quote(v["filename"], safe="") + \
          ("&subfolder=" + gs.urllib.parse.quote(sub, safe="") if sub else "") + \
          "&type=" + v.get("type", "output")
    gs.download(url, local)
    out_path = out if os.path.isabs(out) else os.path.join(os.getcwd(), out)
    gs.concat_segments(workdir, out_path)
    print("done. output:", out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
r"""Run one benchmark case against the local ComfyUI and record timings + log evidence.

    python run_case.py --tag A --frames 124 --steps 8 --size 864x480

Reuses submit/wait from plan4\bat\multisegment\gen_sulphur_multisegment-4b.py.
Writes C:\plan4\bench\data\<tag>.json and does not download the video.
"""
import argparse
import importlib
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"C:\plan4\bat\multisegment")
gs = importlib.import_module("gen_sulphur_multisegment-4b")

WF = r"C:\Users\GAME\Documents\GitHub\MinimaxH3-7900xtx\plan4\API_workflows\sulphur_t2v_8b_heretic_turbo.json"
PROMPT = r"C:\plan4\bat\prompt.txt"
LOG = r"C:\plan4\bench\logs\comfyui.err.log"
DATA = os.path.join(HERE, "data")

PATTERNS = {
    "vram_total": re.compile(r"Total VRAM (\d+) MB, total RAM (\d+) MB"),
    "requested": re.compile(r"Requested to load (\S+)"),
    "loaded": re.compile(r"loaded (completely|partially)[;,](.*)"),
    "dynamic": re.compile(r"DynamicVRAM support detected and enabled"),
    "pinned": re.compile(r"Enabled pinned memory"),
    "async": re.compile(r"Using async weight offloading with (\d+) streams"),
    "storage": re.compile(r"Model storage policy: fast_disk=(\w+) paths=\[(.*?)\]"),
    "sdpa_fix": re.compile(r"SDPA contiguous-k/v workaround enabled for (\S+)"),
    "staged": re.compile(r"prepared for dynamic VRAM loading\. (\d+)MB Staged"),
    "step0": re.compile(r"step0-free: unloaded at step (\d+)/(\d+)"),
    "model_init": re.compile(r"Model Initializing"),
    "prompt_done": re.compile(r"Prompt executed in ([\d.]+) seconds"),
    "s_it": re.compile(r"\| *(\d+)/(\d+) \[([\d:]+)<([\d:]+), *([\d.]+)s/it\]"),
}


def log_len():
    try:
        with open(LOG, "rb") as f:
            return len(f.read())
    except OSError:
        return 0


def read_new(start):
    try:
        with open(LOG, "rb") as f:
            f.seek(start)
            return f.read().decode("utf-8", "replace")
    except OSError:
        return ""


def parse(text):
    out = {"lines": len(text.splitlines())}
    hits = {}
    for name, pat in PATTERNS.items():
        found = pat.findall(text)
        if found:
            hits[name] = found[:40]
    out["hits"] = hits
    sit = [float(x[4]) for x in PATTERNS["s_it"].findall(text)]
    if sit:
        out["s_it_first"] = sit[0]
        out["s_it_last"] = sit[-1]
        out["s_it_median"] = sorted(sit)[len(sit) // 2]
    done = PATTERNS["prompt_done"].findall(text)
    if done:
        out["prompt_executed_s"] = float(done[-1])
    return out


def main():
    global LOG
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--frames", type=int, default=124)
    ap.add_argument("--steps", type=int, default=8)
    ap.add_argument("--size", default="864x480")
    ap.add_argument("--seed", type=int, default=3538674239439636468)
    ap.add_argument("--timeout", type=int, default=5400)
    ap.add_argument("--no-free", action="store_true")
    ap.add_argument("--log", default=LOG)
    ap.add_argument("--wf", default=WF)
    a = ap.parse_args()

    LOG = a.log
    with open(a.wf, encoding="utf-8") as f:
        graph = json.load(f)
    prompt = open(PROMPT, encoding="utf-8").read().strip()
    w, h = (int(x) for x in a.size.lower().split("x"))
    for node in graph.values():
        c = node["class_type"]
        if c == "MiniMaxH3ImageToVideo":
            node["inputs"].update(prompt=prompt, width=w, height=h, length=a.frames)
        elif c == "BasicScheduler":
            node["inputs"]["steps"] = a.steps
        elif c == "RandomNoise":
            node["inputs"]["noise_seed"] = a.seed

    os.makedirs(DATA, exist_ok=True)
    if not a.no_free:
        try:
            gs.free_vram()
        except Exception as e:
            print("free_vram failed:", e)

    start_len = log_len()
    t0 = time.time()
    print(">>> %s | %s | %d frames | %d steps | seed=%d" % (a.tag, a.size, a.frames, a.steps, a.seed))
    pid = gs.submit(graph)
    print("  prompt_id:", pid)
    try:
        outputs = gs.wait(pid, timeout=a.timeout)
        ok = True
        err = None
    except Exception as e:
        outputs = None
        ok = False
        err = repr(e)
    wall = round(time.time() - t0, 1)
    text = read_new(start_len).replace("\r", "")
    import re as _re
    text = _re.sub(r"\x1b\[[0-9;]*m", "", text)
    rec = {
        "tag": a.tag,
        "size": a.size,
        "frames": a.frames,
        "steps": a.steps,
        "seed": a.seed,
        "ok": ok,
        "error": err,
        "wall_s": wall,
        "prompt_id": pid,
        "video": None,
        "log": parse(text),
    }
    if outputs:
        v = gs.find_video_file(outputs, ".mp4")
        if v:
            rec["video"] = v
    path = os.path.join(DATA, a.tag + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=2)
    print(json.dumps(rec, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

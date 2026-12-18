# -*- coding: utf-8 -*-
"""生成 plan4/long 的 16 条 API + UI 工作流。

4 任务（t2v / i2v / flf2v / ref2v）× 2 档（turbo 8 步 / 标准 20 步）× 2 预设（480p_447f / 720p_192f）。
基准图只读复用 plan4/API_workflows/ 的 8b_heretic 图，仅改尺寸/帧数/步数并插入
MiniMaxH3ContextWindows（节点 1d）。改写前请确认 ComfyUI 在线（UI 生成要读 /object_info）。

    python make_long.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import make_workflows as mw  # noqa: E402

BASE = os.path.join(ROOT, "API_workflows")
API_DIR = os.path.join(HERE, "API_workflows")
UI_DIR = os.path.join(HERE, "workflows")

PRESETS = {
    "480p_447f": {"width": 864, "height": 480, "length": 447, "context_length": 124, "context_overlap": 5},
    "720p_192f": {"width": 1280, "height": 736, "length": 192, "context_length": 107, "context_overlap": 22},
}
TASKS = ("t2v", "i2v", "flf2v", "ref2v")
MODES = (("turbo", 8), ("", 20))


def build(task, suffix, steps, preset):
    src = os.path.join(BASE, "sulphur_%s_8b_heretic%s.json" % (task, ("_" + suffix) if suffix else ""))
    with open(src, encoding="utf-8") as f:
        g = json.load(f)
    p = PRESETS[preset]
    for node in g.values():
        c = node["class_type"]
        if c == "MiniMaxH3ImageToVideo":
            node["inputs"].update(width=p["width"], height=p["height"], length=p["length"])
        elif c == "BasicScheduler":
            node["inputs"]["steps"] = steps
    prev = "1c" if suffix == "turbo" else "1b"
    g["1d"] = {"class_type": "MiniMaxH3ContextWindows", "inputs": {
        "model": [prev, 0],
        "context_length": p["context_length"],
        "context_overlap": p["context_overlap"],
        "fuse_method": "pyramid",
        "freenoise": True,
        "split_conds_to_windows": False,
        "sequential_steps": 0,
        "carry_frames": 5,
    }}
    g["7"]["inputs"]["model"] = ["1d", 0]
    g["8"]["inputs"]["model"] = ["1d", 0]
    return g


def main():
    os.makedirs(API_DIR, exist_ok=True)
    os.makedirs(UI_DIR, exist_ok=True)
    for task in TASKS:
        for suffix, steps in MODES:
            for preset in PRESETS:
                name = "sulphur_%s_8b_heretic%s_%s" % (task, ("_" + suffix) if suffix else "", preset)
                graph = build(task, suffix, steps, preset)
                with open(os.path.join(API_DIR, name + ".json"), "w", encoding="utf-8") as f:
                    json.dump(graph, f, ensure_ascii=False, indent=1)
                ui = mw.api_to_ui(graph, name)
                with open(os.path.join(UI_DIR, name + ".json"), "w", encoding="utf-8") as f:
                    json.dump(ui, f, ensure_ascii=False, indent=1)
                print("generated %s: %d nodes, %d links" % (name, len(ui["nodes"]), len(ui["links"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

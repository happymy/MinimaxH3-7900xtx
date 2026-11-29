# -*- coding: utf-8 -*-
"""自检：各功能目录的 prompt_s3.json 必须是合法 JSON（multisegment 单块，其余 ### 多块）。"""
import hashlib
import json
import os

BAT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bat")
SEP = "\n###\n"


def main():
    for func in ("multisegment", "ref2va", "scenes", "scenes_ref"):
        p = os.path.join(BAT, func, "prompt_s3.json")
        with open(p, encoding="utf-8") as f:
            text = f.read()
        blocks = [json.loads(text)] if func == "multisegment" else [json.loads(b) for b in text.split(SEP)]
        digest = hashlib.md5(open(p, "rb").read()).hexdigest()[:10]
        print("%-13s blocks=%d  md5=%s" % (func, len(blocks), digest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

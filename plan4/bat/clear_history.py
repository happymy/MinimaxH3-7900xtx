# -*- coding: utf-8 -*-
"""清空 ComfyUI 的 /history（通用工具）。

    python clear_history.py            # 用默认地址 http://127.0.0.1:8188
    python clear_history.py --url http://127.0.0.1:8188
    python clear_history.py --size     # 只查看当前 history 条数，不清空

注意：POST /history {"clear": true} 是 ComfyUI 官方端点，等价于 UI 的「Clear History」。
清空只删历史记录，不影响正在运行的任务、队列、模型或显存。
"""
import argparse
import json
import sys
import urllib.request
import urllib.error

DEFAULT_URL = "http://127.0.0.1:8188"


def opener():
    # 空 ProxyHandler：绕过环境变量/注册表代理，避免 loopback 走 404
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def get_count(url, op):
    try:
        with op.open(url + "/history", timeout=10) as r:
            return len(json.loads(r.read()))
    except Exception as e:
        print("WARN: 无法读取 history 条数: %s" % e)
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument("--size", action="store_true", help="只打印条数，不清空")
    a = ap.parse_args()
    url = a.url.rstrip("/")
    op = opener()

    before = get_count(url, op)
    if a.size:
        print("history 条数: %s" % (before if before is not None else "未知"))
        return 0

    req = urllib.request.Request(
        url + "/history",
        data=json.dumps({"clear": True}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with op.open(req, timeout=15) as r:
            r.read()
    except urllib.error.HTTPError as e:
        print("FAIL: HTTP %s: %s" % (e.code, e.read().decode("utf-8", "replace")[:500]))
        return 1
    except Exception as e:
        print("FAIL: %s" % e)
        return 1

    after = get_count(url, op)
    print("已清空 /history：清空前 %s 条，清空后 %s 条" % (
        before if before is not None else "?", after if after is not None else "?"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

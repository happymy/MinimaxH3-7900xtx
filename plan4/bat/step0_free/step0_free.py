# -*- coding: utf-8 -*-
"""step 0 卸 DiT：常驻钩子 + flag 文件开关。

    python step0_free.py --install     # 装常驻钩子到 latent_preview.py（一次性，需重启）
    python step0_free.py --on          # 写 flag=1，下一个任务起 step0 卸载（不用重启）
    python step0_free.py --off         # 写 flag=0，下一个任务起不卸载（不用重启）
    python step0_free.py --status      # 查钩子 + flag 状态
    python step0_free.py --revert      # 卸掉常驻钩子，恢复原内核（需重启）

机制：
- --install 只做一次：在采样 callback 的 step 0 插入「读 flag 文件决定是否 unload」的钩子。
  装完重启一次 ComfyUI，之后开关都靠 flag 文件，改文件下一个任务即生效，不用再重启。
- flag 文件：ComfyUI\\user\\step0-flag.txt（内容 1=开 / 0=关；不存在=关）。
- step0 卸载是防爆显存卡死，不是提速——短片不卸也没事，长片/高分才需要开。
"""
import argparse
import os
import py_compile
import shutil
import sys

DEFAULT = r"C:\plan4\plan4\ComfyUI\latent_preview.py"
FLAG = r"C:\plan4\plan4\ComfyUI\user\step0-flag.txt"
MARK = "# iwm-step0-flag"

ANCHOR = "        preview_bytes = None\n"
HOOK = """        _every = max(1, total_steps // 4)  # iwm-step0-flag: plan1 rhythm, 20 steps -> every 5
        if step % _every == 0:
            try:
                with open(r"__FLAG__", "r", encoding="utf-8") as _f:
                    _on = _f.read().strip() == "1"
            except Exception:
                _on = False
            if _on:
                comfy.model_management.unload_all_models()
                comfy.model_management.soft_empty_cache()
                logging.info("step0-free: unloaded at step %d/%d (every=%d, flag=1)" % (step, total_steps, _every))
""".replace("__FLAG__", FLAG)


def read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def install(path):
    src = read(path)
    if MARK in src:
        return "hook already installed"
    if src.count(ANCHOR) != 1:
        return "FAIL: anchor 'preview_bytes = None' appears %d times" % src.count(ANCHOR)
    shutil.copyfile(path, path + ".step0free.bak")
    write(path, src.replace(ANCHOR, HOOK + ANCHOR))
    py_compile.compile(path, doraise=True)
    return "hook installed (backup: %s.step0free.bak); RESTART ComfyUI once" % path


def revert(path):
    bak = path + ".step0free.bak"
    if not os.path.isfile(bak):
        return "FAIL: no backup at %s" % bak
    shutil.copyfile(bak, path)
    py_compile.compile(path, doraise=True)
    return "hook reverted from backup; RESTART ComfyUI"


def set_flag(on):
    os.makedirs(os.path.dirname(FLAG), exist_ok=True)
    write(FLAG, "1" if on else "0")
    return "flag=%s written to %s (next task, no restart needed)" % (
        "1 (ON)" if on else "0 (OFF)", FLAG)


def flag_state():
    try:
        with open(FLAG, "r", encoding="utf-8") as f:
            v = f.read().strip()
        return "1 (ON)" if v == "1" else "0 (OFF)"
    except Exception:
        return "absent (OFF)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--comfy", default=DEFAULT, help="path to latent_preview.py")
    ap.add_argument("--install", action="store_true", help="install persistent hook (restart once)")
    ap.add_argument("--on", action="store_true", help="flag=1, next task unloads DiT at step 0")
    ap.add_argument("--off", action="store_true", help="flag=0, disable step0 unload")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--revert", action="store_true", help="remove persistent hook (restart)")
    a = ap.parse_args()

    if a.install:
        print(install(a.comfy))
    elif a.revert:
        print(revert(a.comfy))
    elif a.on:
        print(set_flag(True))
    elif a.off:
        print(set_flag(False))
    else:
        hook = "installed" if MARK in read(a.comfy) else "not installed"
        print("hook: %s | flag: %s" % (hook, flag_state()))
    return 0


if __name__ == "__main__":
    sys.exit(main())

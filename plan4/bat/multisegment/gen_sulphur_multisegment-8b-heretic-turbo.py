# -*- coding: utf-8 -*-
"""【Turbo LoRA 8 步版】 MiniMax H3 多段视频生成（首尾帧拼接）—— 通过 ComfyUI API。【8B 破限(Heretic)文本编码器版】

与 gen_h3_multisegment.py（4B 版）唯一的差别是文本编码器三件套：
    qwen3-vl-4b-heretic-Q4_K_M.gguf / krea2 / mmh3-4b-ClipProj-v3.1
 -> qwen3-vl-8b-heretic-1.3.0_fp8_e4m3fn.safetensors / boogu / mmh3-8b-ClipProj-v3.1
分辨率、步数、采样器、seed、图结构、FreeVideo 逻辑全部一致，便于单变量对照。

显存（这是 8B 版唯一需要额外留意的地方）:
    8B(破限版) 编码期峰值约 11-12 GB，4B 约 3.6 GB。8B 与 DiT 绝不能同时驻留，
    所以两个 ForceUnloadBeforeDecode 节点不是优化而是必需：
      节点 6  夹在 MiniMaxH3ImageToVideo 的 latent 输出与 SamplerCustomAdvanced 之间
              —— 采样开始前就把 8B 文本编码器卸掉，给 DiT 腾出整卡
      节点 12 夹在 SamplerCustomAdvanced 与 VAEDecode/VAEDecodeAudio 之间
              —— 解码前把 DiT 卸掉
    段与段之间的 POST /free 同样保留，防止上一段的 8B 权重页残留。
    24 GB 卡上不要同时开浏览器/其他 GPU 程序。

用法:
    python gen_h3_multisegment.py --prompt "第一段提示词" --segments 3 [--size 864x480 --duration 5 --steps 20 --seed 123]
    python gen_h3_multisegment.py        # 交互式（同 gen_video_ask.bat 风格，回车用默认）

分段提示词:
    --prompt 支持用换行分多条，行数决定段落数（每段一条）；若只有一条则所有段落复用。
    --segments 优先于换行数。

拼接方式:
    段 0 走 t2v（无参考帧）；段 i>0 用上一段视频的最后一帧作为 first_frame 续接（fl2va）。
    每段完成后下载 mp4 -> ffmpeg 提取末帧 -> 上传到 ComfyUI input/ -> 下一段 LoadImage。
    全部段完成后 ffmpeg 按顺序 concat 为一个文件（后续段 trim 掉与上一段重复的首帧）。

限制（重要）:
    所有段共用同一条提示词，且段 i>0 用首帧续接，所以提示词里的动作必须幂等
    （「保持得住」的动作）：
      安全：手放在额头上、镜头缓缓推近、雨一直下、身体轻微晃动
            —— 重复执行和接着演，产出的画面一样，看不出重播；
      危险：手指从额头滑到发际、从口袋掏出手机、镜头先拉后推、抬头又低头
            —— 这些是过程/递进动作，模型会在每段重新演一遍（动作循环、画面抽搐）。
    需要多个递进或不同动作 -> 用 gen_h3_scenes.py（每块一个动作，
    超硬件单段上限自动拆分），不要塞进本脚本。

与既有优化保持一致:
    - 每段提交前 POST /free 卸载模型释放 VRAM（同 gen_video.py free_vram 实测 3 连跑全过）
    - 图中带 ForceUnloadBeforeDecode 节点（与三个 gguf 工作流一致：采样后先卸载再解码）
"""
import json, urllib.request, urllib.error, urllib.parse, urllib.response, time, sys, argparse, os, subprocess, tempfile, random

API = 'http://127.0.0.1:8188'
# 本地 API 直连：系统代理 127.0.0.1:26561 不放行 loopback 会回 404；
# 空 ProxyHandler 同时绕过环境变量与注册表代理，不依赖启动方式。
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
FFMPEG = r'C:\Users\GAME\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg.Shared_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build-shared\bin\ffmpeg.exe'

# 模型文件（与 molbal_workflows/final/8b 里 t2v/i2v 模板一致）
GGUF_UNET = 'Sulphur-3-Q4_K_M.gguf'
CLIP_NAME = 'qwen3-vl-8b-heretic-1.3.0_int8_convrot.safetensors'
CLIP_TYPE = 'boogu'
CLIP_PROJ = 'mmh3-8b-ClipProj-v3.1.safetensors'
VIDEO_VAE = 'minimax_h3_video_vae_int8_convrot.safetensors'
AUDIO_VAE = 'minimax_h3_audio_vae_fp32.safetensors'
LORA_NAME = 'minimax_h3_turbo_v4_step600_ema_pruned-adaln-port.safetensors'
LORA_STRENGTH = 1.0

SEED_DEFAULT = None          # 未指定 seed 时随机生成
STEPS_DEFAULT = 8
DEFAULT_SIZE = (864, 480)   # 480P 16:9，H3 标注 0.4MP 档


def frames_for(duration):
    base = max(5, round(duration * 24))
    return base + (5 - base % 17) % 17


def build_graph(prompt, width, height, length, steps, seed, first_frame=None):
    """构造与 minimax_h3_t2v-gguf 模板同构的 API 图；i>0 时接 LoadImage -> first_frame。"""
    n = {'1': {'class_type': 'UnetLoaderGGUF', 'inputs': {'unet_name': GGUF_UNET}},
    '1b': {'class_type': 'MiniMaxH3SigmaShift', 'inputs': {'model': ['1', 0], 'shift_video': 12.0, 'shift_audio': 3.0}},
    '1c': {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': ['1b', 0], 'lora_name': LORA_NAME, 'strength_model': LORA_STRENGTH}},
         '2': {'class_type': 'ClipProjLoader', 'inputs': {'clip_name': CLIP_NAME, 'type': CLIP_TYPE, 'projection': CLIP_PROJ, 'device': 'cuda:0', 'mode': 'dynamic'}},
         '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': VIDEO_VAE}},
         '4': {'class_type': 'VAELoader', 'inputs': {'vae_name': AUDIO_VAE}},
         '5': {'class_type': 'MiniMaxH3ImageToVideo', 'inputs': {
             'clip': ['2', 0], 'vae': ['3', 0],
             'prompt': prompt, 'width': width, 'height': height, 'length': length}},
         '6': {'class_type': 'ForceUnloadBeforeDecode', 'inputs': {'latent': ['5', 1]}},
         '7': {'class_type': 'BasicGuider', 'inputs': {'model': ['1c', 0], 'conditioning': ['5', 0]}},
         '8': {'class_type': 'BasicScheduler', 'inputs': {'model': ['1c', 0], 'scheduler': 'simple', 'steps': steps, 'denoise': 1}},
         '9': {'class_type': 'KSamplerSelect', 'inputs': {'sampler_name': 'euler'}},
         '10': {'class_type': 'RandomNoise', 'inputs': {'noise_seed': seed}},
         '11': {'class_type': 'SamplerCustomAdvanced', 'inputs': {
             'noise': ['10', 0], 'guider': ['7', 0], 'sampler': ['9', 0], 'sigmas': ['8', 0], 'latent_image': ['6', 0]}},
         '12': {'class_type': 'ForceUnloadBeforeDecode', 'inputs': {'latent': ['11', 0]}},
         '13': {'class_type': 'VAEDecode', 'inputs': {'samples': ['12', 0], 'vae': ['3', 0]}},
         '14': {'class_type': 'VAEDecodeAudio', 'inputs': {'samples': ['12', 0], 'vae': ['4', 0]}},
         '15': {'class_type': 'CreateVideo', 'inputs': {'images': ['13', 0], 'fps': 24, 'audio': ['14', 0], 'bit_depth': 8}},
         '16': {'class_type': 'SaveVideo', 'inputs': {'video': ['15', 0], 'filename_prefix': 'video/MiniMax_H3', 'format': 'auto'}}}
    if first_frame is not None:
        n['17'] = {'class_type': 'LoadImage', 'inputs': {'image': first_frame}}
        n['5']['inputs']['first_frame'] = ['17', 0]
    return n


def free_vram():
    """POST /free：卸载模型并释放 DynamicVRAM 残留物理页（同 gen_video.py）。"""
    req = urllib.request.Request(API + '/free',
                                 data=json.dumps({'unload_models': True, 'free_memory': True}).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'}, method='POST')
    try:
        OPENER.open(req, timeout=15)
        print('vram: freed (unloaded models)')
    except Exception as e:
        print('WARN: free_vram failed: %s' % e)


def submit(graph):
    req = urllib.request.Request(API + '/prompt',
                                 data=json.dumps({'prompt': graph}).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'})
    try:
        resp = json.loads(OPENER.open(req, timeout=15).read())
    except urllib.error.HTTPError as e:
        raise RuntimeError('submit failed: ' + e.read().decode('utf-8', 'replace')[:2000])
    if 'error' in resp:
        raise RuntimeError('submit error: ' + json.dumps(resp, ensure_ascii=False)[:2000])
    return resp['prompt_id']


def wait(pid, timeout=3600, interval=5, cur=1, total=1):
    start = time.time()
    while time.time() - start < timeout:
        try:
            h = json.loads(OPENER.open(f'{API}/history/{pid}', timeout=5).read())
        except Exception:
            time.sleep(interval)
            continue
        if pid in h:
            st = h[pid].get('status', {})
            for m in st.get('messages', []):
                if m[0] == 'execution_error':
                    raise RuntimeError('execution error: ' + json.dumps(m[1], ensure_ascii=False)[:2000])
            if st.get('status_str') in ('success', 'completed'):
                print('  段 %d/%d 完成  耗时 %.1fs' % (cur, total, time.time() - start))
                return h[pid].get('outputs', {})
            if st.get('status_str') == 'error':
                raise RuntimeError('queue error: ' + json.dumps(st, ensure_ascii=False)[:2000])
        print('  段 %d/%d 已运行 %.0fs' % (cur, total, time.time() - start))
        time.sleep(interval)
    raise RuntimeError('timeout')


def find_mp4(outputs): return find_video_file(outputs, '.mp4')
def find_video_file(outputs, suffix):
    for outs in outputs.values():
        if not isinstance(outs, dict):
            continue
        for items in outs.values():
            lst = items if isinstance(items, list) else [items]
            for it in lst:
                if isinstance(it, dict) and it.get('filename', '').lower().endswith(suffix):
                    return it
    return None


def download(url, dest):
    urllib.request.urlretrieve(url, dest)
    print('  downloaded ->', dest)


def extract_last_frame(video_path, png_path):
    """ffmpeg 取视频最后一帧存 PNG。"""
    subprocess.run([FFMPEG, '-y', '-sseof', '-0.1', '-i', video_path, '-frames:v', '1', png_path],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print('  last frame ->', png_path)


def upload_image(png_path):
    """POST /upload/image 上传到 ComfyUI input/，返回可用做 LoadImage widgets 的文件名。"""
    import mimetypes
    ctype = mimetypes.guess_type(png_path)[0] or 'image/png'
    with open(png_path, 'rb') as f:
        data = f.read()
    boundary = '----oc' + uuid4hex()
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{os.path.basename(png_path)}"\r\n'
            f'Content-Type: {ctype}\r\n\r\n').encode('utf-8') + data + f'\r\n--{boundary}--\r\n'.encode('utf-8')
    req = urllib.request.Request(API + '/upload/image', data=body,
                                 headers={'Content-Type': f'multipart/form-data; boundary={boundary}'})
    r = json.loads(OPENER.open(req, timeout=30).read())
    name = r['name'] if not r.get('subfolder') else r['subfolder'] + '/' + r['name']
    return name


def uuid4hex():
    import uuid
    return uuid.uuid4().hex


def concat_segments(workdir, out_path):
    """ffmpeg 顺序拼接各段 mp4（i>0 段 trim 掉与上段共享的重复首帧）。"""
    segs = sorted(f for f in os.listdir(workdir) if f.startswith('seg') and f.endswith('.mp4'))
    segs = sorted(segs, key=lambda s: int(re_digits(s)))
    inputs, flt, maps = [], [], []
    for i, s in enumerate(segs):
        inputs += ['-i', os.path.join(workdir, s)]
        if i == 0:
            flt.append(f'[{i}:v:0]setpts=PTS-STARTPTS[v{i}]')
            flt.append(f'[{i}:a:0]asetpts=PTS-STARTPTS[a{i}]')
        else:
            flt.append(f'[{i}:v:0]trim=start_frame=1,setpts=PTS-STARTPTS[v{i}]')
            flt.append(f'[{i}:a:0]atrim=start_sample=1,asetpts=PTS-STARTPTS[a{i}]')
        maps += [f'[v{i}]', f'[a{i}]']
    cmd = [FFMPEG, '-y'] + inputs + \
          ['-filter_complex', ';'.join(flt) + ';' + ''.join(maps) + f'concat=n={len(segs)}:v=1:a=1[outv][outa]'] + \
          ['-map', '[outv]', '-map', '[outa]', '-c:v', 'libx264', '-c:a', 'aac', out_path]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print('concat ->', out_path)


def re_digits(s):
    import re as _re
    return _re.search(r'\d+', s).group(0)


def ask(msg, default, cast):
    raw = input(msg).strip()
    if not raw:
        return default
    try:
        return cast(raw)
    except ValueError:
        print('  无效输入，用默认 %s' % default)
        return default


def read_prompt_file(path):
    for enc in ('utf-8-sig', 'utf-8', 'gbk'):
        try:
            with open(path, 'r', encoding=enc) as f:
                text = f.read().strip()
            return text
        except UnicodeDecodeError:
            continue
    raise RuntimeError('prompt.txt 编码无法识别（尝试 utf-8/gbk 均失败）')


def ask_prompt():
    txt = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'prompt_s3.json')
    if os.path.exists(txt):
        p = read_prompt_file(txt)
        print('发现 prompt_s3.json，内容如下：')
        print('----------------------------------------')
        print(p)
        print('----------------------------------------')
        if input('使用以上内容？(回车=是 / n=重新输入): ').strip().lower() in ('', 'y', 'yes', '是'):
            return p
    while True:
        p = input('提示词: ').strip()
        if p:
            return p
        print('  提示词不能为空')


def ask_size():
    print('画面尺寸: [回车]=864x480（480P 默认） | 2=960x540 | 3=1280x720 | 自定义如 832x480')
    raw = input('尺寸: ').strip().lower()
    presets = {'': DEFAULT_SIZE, '2': (960, 540), '3': (1280, 720)}
    if raw in presets:
        return presets[raw]
    try:
        w, h = raw.split('x')
        return int(w), int(h)
    except ValueError:
        print('  无法解析，用默认 864x480')
        return DEFAULT_SIZE


def main():
    ap = argparse.ArgumentParser(description='MiniMax H3 multi-segment video (first-frame chaining) via ComfyUI API')
    ap.add_argument('--prompt', help='提示词（单条，全部段复用）；与 --prompt-file 互斥')
    ap.add_argument('--prompt-file', help='从文件读提示词（.json=S3结构化JSON原样提交；.txt=UTF-8/GBK纯文本）')
    ap.add_argument('--segments', type=int, default=0, help='段落数（默认 1）。提示词整条复用，段数只由本参数决定')
    ap.add_argument('--size', help='宽x高，默认 864x480')
    ap.add_argument('--duration', type=float, default=5)
    ap.add_argument('--steps', type=int, default=STEPS_DEFAULT)
    ap.add_argument('--seed', type=int, default=None, help='种子（默认随机，回车/不带则随机）')
    ap.add_argument('--out', default=None, help='输出文件（默认 h3_multisegment_<seed>.mp4，已存在自动加 _1/_2）')
    a = ap.parse_args()

    if a.prompt:
        prompts = [a.prompt.strip()]
    elif a.prompt_file:
        prompts = [read_prompt_file(a.prompt_file)]
    else:
        prompts = [ask_prompt()]
        w0, h0 = ask_size()
        a.duration = ask('每段时长（秒）[5]: ', 5.0, float)
        total = ask('总时长（秒）: ', 5.0, float)
        a.segments = max(1, round(total / a.duration))
        a.steps = ask('步数[%d]: ' % STEPS_DEFAULT, STEPS_DEFAULT, int)
        a.seed = ask('种子（回车=随机）: ', random.randint(0, 2**63), int)
        size = (w0, h0)
    if a.size:
        try:
            w, h = a.size.lower().split('x')
            size = (int(w), int(h))
        except ValueError:
            print('  无法解析 --size，用 864x480')
            size = DEFAULT_SIZE
    elif not a.prompt and not a.prompt_file:
        pass
    else:
        size = DEFAULT_SIZE

    if a.seed is None:
        a.seed = random.randint(0, 2**63)
    if a.out is None:
        a.out = 'h3_multisegment_%d.mp4' % a.seed

    n_seg = a.segments or len(prompts)
    if len(prompts) == 1:
        prompts = prompts * n_seg
    elif len(prompts) < n_seg:
        prompts = prompts + [prompts[-1]] * (n_seg - len(prompts))
    prompts = prompts[:n_seg]

    length = frames_for(a.duration)
    print('>>> %d 段，每段 %ds，总时长 %.0fs (%dx%d, length=%d 帧), %d 步, seed=%d' % (n_seg, a.duration, a.duration * n_seg, size[0], size[1], length, a.steps, a.seed))

    workdir = tempfile.mkdtemp(prefix='h3_seg_')
    output_dir = os.path.dirname(os.path.abspath(a.out)) or '.'
    out_path = a.out if os.path.isabs(a.out) else os.path.join(output_dir, a.out)
    stem, ext = os.path.splitext(out_path)
    n = 1
    while os.path.exists(out_path):
        out_path = '%s_%d%s' % (stem, n, ext)
        n += 1
    seg_videos = []

    prev_frame = None
    for i in range(n_seg):
        print('\n=== 段 %d/%d: %s' % (i + 1, n_seg, prompts[i][:60]))
        free_vram()
        graph = build_graph(prompts[i], size[0], size[1], length, a.steps, a.seed, first_frame=prev_frame)
        pid = submit(graph)
        print('  prompt_id:', pid)
        outputs = wait(pid, cur=i + 1, total=n_seg)
        v = find_video_file(outputs, '.mp4')
        if v is None:
            raise RuntimeError('段 %d: outputs 中未找到 mp4: %s' % (i, json.dumps(outputs, ensure_ascii=False)))
        sub = v.get('subfolder') or ''
        local = os.path.join(workdir, 'seg%d.mp4' % i)
        url = API + '/view?filename=' + urllib.parse.quote(v['filename'], safe='') + \
              ('&subfolder=' + urllib.parse.quote(sub, safe='') if sub else '') + '&type=' + v.get('type', 'output')
        download(url, local)
        seg_videos.append(local)
        prev_frame = None
        if i + 1 < n_seg:
            tail = os.path.join(workdir, 'tail%d.png' % i)
            extract_last_frame(local, tail)
            prev_frame = upload_image(tail)

    print('\n=== 拼接 %d 段 ===' % n_seg)
    concat_segments(workdir, out_path)
    print('done. output:', out_path)
    print('分段文件保留在:', workdir)


if __name__ == '__main__':
    sys.exit(main())
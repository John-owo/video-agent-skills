r"""Speech -> word-timed transcript + single-line subtitles (local faster-whisper, GPU when available).

usage: py transcribe.py MEDIA [--out DIR] [--lang zh|en|auto] [--model large-v3-turbo] [--max-width 26]
                              [--prompt "專有名詞、人名，用頓號分開"] [--fix "羅爾=LoRa,風包=封包"]
                              [--keep-simplified] [--cpu]
       py transcribe.py MEDIA --from-json DIR/transcript.json [--out DIR] [--max-width 26] [--fix ...]
           no recognition: rebuild transcript.txt and the subtitles from a transcript.json you corrected

Writes into DIR (default: <MEDIA without extension>.transcript):
  transcript.json   {"language", "duration", "segments": [{"id", "start", "end", "text", "words": [{"w","s","e"}]}]}
  transcript.txt    one line per segment: [id] start-end text   <- read this to pick what to keep or fix
  subs.srt / subs.ass   single-line subtitles split at punctuation and pauses, timed from word timestamps

Chinese output is converted to Traditional (Taiwan phrasing) unless --keep-simplified.
--max-width: full-width characters per subtitle line; 26 suits 1920x1080, use 14 for 1080x1920.
--fix: literal replacements applied to the text (recognition gets names, numbers and jargon wrong; a
  replacement that changes the number of characters keeps the timing of the segment, not of each word).
Models live in D:\video-agent\_tools\whisper-models (first use of a model downloads it, ~1.6 GB for
large-v3-turbo). Always read transcript.txt against what was actually said before burning subtitles.
"""
import json, os, subprocess, sys, site
sys.stdout.reconfigure(encoding='utf-8')
a = sys.argv[1:]


def opt(name, default=None):
    return a[a.index(name) + 1] if name in a else default


src = a[0]
out = opt('--out') or os.path.splitext(src)[0] + '.transcript'
os.makedirs(out, exist_ok=True)
lang = opt('--lang', 'zh')
MAXW = float(opt('--max-width', 26))
MODELS = r'D:\video-agent\_tools\whisper-models'
FIX = [p.split('=', 1) for p in (opt('--fix') or '').split(',') if '=' in p]


def fix(t):
    for k, v in FIX: t = t.replace(k, v)
    return t


if opt('--from-json'):
    data = json.load(open(opt('--from-json'), encoding='utf-8'))
    dev = data.get('device', '-')
else:
    # CUDA runtime DLLs come from the nvidia-*-cu12 pip packages; make them loadable on Windows
    for sp in site.getsitepackages() + [site.getusersitepackages()]:
        for sub in ('cublas', 'cudnn', 'cuda_nvrtc'):
            d = os.path.join(sp, 'nvidia', sub, 'bin')
            if os.path.isdir(d):
                os.add_dll_directory(d)
                os.environ['PATH'] = d + os.pathsep + os.environ['PATH']
    import wave
    import numpy as np
    import ctranslate2
    from faster_whisper import WhisperModel

    wav = os.path.join(out, '_audio16k.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vn', '-ac', '1', '-ar', '16000', wav], check=True)
    # decode ourselves: faster-whisper's PyAV path breaks with the av version manim installs
    with wave.open(wav) as w_:
        AUDIO = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32) / 32768
    os.remove(wav)
    use_gpu = '--cpu' not in a and ctranslate2.get_cuda_device_count() > 0
    name = opt('--model', 'large-v3-turbo')

    def run(device, compute):
        m = WhisperModel(name, device=device, compute_type=compute, download_root=MODELS)
        segs, info = m.transcribe(AUDIO, language=None if lang == 'auto' else lang, word_timestamps=True,
                                  vad_filter=True, vad_parameters={'min_silence_duration_ms': 400},
                                  initial_prompt=opt('--prompt'), condition_on_previous_text=False)
        return list(segs), info

    try:
        segs, info = run('cuda', 'float16') if use_gpu else run('cpu', 'int8')
        dev = 'cuda' if use_gpu else 'cpu'
    except Exception as e:   # missing/incompatible CUDA libraries: fall back rather than fail
        if not use_gpu: raise
        print('GPU failed, falling back to CPU:', str(e)[:200])
        segs, info = run('cpu', 'int8'); dev = 'cpu'

    conv = (lambda s: s)
    if info.language == 'zh' and '--keep-simplified' not in a:
        from opencc import OpenCC
        conv = OpenCC('s2twp').convert
    data = {'language': info.language, 'duration': round(len(AUDIO) / 16000, 3), 'model': name, 'device': dev, 'segments': []}
    for n, s in enumerate(segs):
        words = [{'w': conv(w.word), 's': round(w.start, 3), 'e': round(w.end, 3)} for w in (s.words or [])]
        data['segments'].append({'id': n, 'start': round(s.start, 3), 'end': round(s.end, 3),
                                 'text': conv(s.text.strip()), 'words': words})

# apply --fix: per word when the word text still matches, otherwise collapse the segment to one timed unit
for s in data['segments']:
    new = fix(s['text'])
    if new != s['text']:
        ws = [dict(w, w=fix(w['w'])) for w in s['words']]
        s['words'] = ws if ''.join(w['w'] for w in ws).strip() == new.strip() else []
        s['text'] = new

json.dump(data, open(os.path.join(out, 'transcript.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
with open(os.path.join(out, 'transcript.txt'), 'w', encoding='utf-8') as f:
    for s in data['segments']:
        f.write(f"[{s['id']}] {s['start']:.2f}-{s['end']:.2f} {s['text']}\n")


# ---------- subtitles ----------
def width(s):
    return sum(1 if ord(c) > 0x2E7F else 0.55 for c in s)


PUNCT = '，。；：、！？,.;:!?'


def units(s):
    """timed units of a segment: its words, or (after a manual edit) the text spread evenly over the segment"""
    if s['words'] and ''.join(w['w'] for w in s['words']).strip() == s['text'].strip(): return s['words']
    t, n = s['text'], max(len(s['text']), 1)
    d = (s['end'] - s['start']) / n
    return [{'w': c, 's': s['start'] + i * d, 'e': s['start'] + (i + 1) * d} for i, c in enumerate(t)]


events = []
for s in data['segments']:
    ws, cur = units(s), []

    def flush():
        if cur:
            t = ''.join(w['w'] for w in cur).strip().strip(PUNCT + ' ')
            if t: events.append((cur[0]['s'], cur[-1]['e'], t))
            cur.clear()
    for i, w in enumerate(ws):
        if cur and width(''.join(x['w'] for x in cur) + w['w']) > MAXW: flush()
        cur.append(w)
        nxt = ws[i + 1] if i + 1 < len(ws) else None
        if w['w'].strip()[-1:] in PUNCT and width(''.join(x['w'] for x in cur)) >= MAXW * 0.35: flush()
        elif nxt and nxt['s'] - w['e'] > 0.45: flush()
    flush()
ev = []   # hold each line until just before the next one (max +0.6 s) so short lines do not flicker
for k, (s0, e0, t) in enumerate(events):
    nxt = events[k + 1][0] if k + 1 < len(events) else data['duration']
    ev.append((s0, max(e0, min(e0 + 0.6, nxt - 0.04)), t))


def fmt(t, srt):
    h, m, sec = int(t // 3600), int(t % 3600 // 60), t % 60
    return f'{h:02d}:{m:02d}:{sec:06.3f}'.replace('.', ',') if srt else f'{h}:{m:02d}:{sec:05.2f}'


with open(os.path.join(out, 'subs.srt'), 'w', encoding='utf-8') as f:
    for k, (s0, e0, t) in enumerate(ev, 1):
        f.write(f'{k}\n{fmt(s0, True)} --> {fmt(e0, True)}\n{t}\n\n')
pv = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                     '-of', 'csv=p=0', src], capture_output=True, text=True).stdout.strip().split(',')
W, H = (int(pv[0]), int(pv[1])) if len(pv) >= 2 and pv[0].isdigit() else (1920, 1080)
size = round(min(W, H) * 0.046)
with open(os.path.join(out, 'subs.ass'), 'w', encoding='utf-8') as f:
    f.write(f'[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\n\n[V4+ Styles]\n'
            'Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, '
            'Shadow, Alignment, MarginL, MarginR, MarginV\n'
            f'Style: Default,Microsoft JhengHei,{size},&H00FFFFFF,&H28181C22,&H28181C22,-1,3,{round(size * 0.24)},0,2,'
            f'{round(W * 0.06)},{round(W * 0.06)},{round(H * (0.045 if W > H else 0.16))}\n\n'
            '[Events]\nFormat: Layer, Start, End, Style, Text\n')
    for s0, e0, t in ev:
        f.write(f'Dialogue: 0,{fmt(s0, False)},{fmt(e0, False)},Default,{t}\n')
print(f"{data['language']} {data['duration']:.1f}s on {dev}: {len(data['segments'])} segments, {len(ev)} subtitle lines -> {out}")

"""Per-video shake profile (phase correlation on small gray frames) + 1 fps labelled strips.
Videos come from <root>/index/selection.csv (pick != drop) or, before selection exists, cache/contact/items.csv.
Outputs <root>/cache/vidscan/: shake.csv (per second), shake_summary.csv (calmest first), strips/<id>.jpg.
jitter_px is measured on 96-px-wide frames. Run with `py` (needs numpy).
usage: py vidscan.py D:/video-agent/<slug>"""
import csv, os, subprocess, sys, json
import numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding='utf-8')
R = sys.argv[1].replace(chr(92), '/').rstrip('/')
OUT = R + '/cache/vidscan'
os.makedirs(OUT + '/strips', exist_ok=True)
FONT = 'C\\:/Windows/Fonts/arialbd.ttf'
SEL = R + '/index/selection.csv'
if not os.path.exists(SEL): SEL = R + '/cache/contact/items.csv'
rows = [r for r in csv.DictReader(open(SEL, encoding='utf-8-sig')) if r['kind'] == 'V' and r.get('pick') != 'drop']
W, H, FPS = 96, 170, 10

def shake(r):
    src = R + '/source/' + r['file']
    dur = float(r['dur'] or 0)
    # long clips: analyse whole thing but at 5 fps
    fps = FPS if dur < 60 else 5
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-vf', f'fps={fps},scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    n = len(raw) // (W * H)
    if n < 3: return r['id'], dur, fps, []
    f = np.frombuffer(raw[:n * W * H], np.uint8).reshape(n, H, W).astype(np.float32)
    win = np.outer(np.hanning(H), np.hanning(W))
    F = np.fft.fft2((f - f.mean(axis=(1, 2), keepdims=True)) * win)
    shifts = [(0.0, 0.0)]
    for i in range(1, n):
        c = F[i] * np.conj(F[i - 1]); c /= np.abs(c) + 1e-9
        corr = np.fft.ifft2(c).real
        y, x = np.unravel_index(np.argmax(corr), corr.shape)
        if y > H // 2: y -= H
        if x > W // 2: x -= W
        shifts.append((float(x), float(y)))
    s = np.array(shifts)
    path = np.cumsum(s, axis=0)
    k = max(3, int(fps * 0.8)) | 1
    pad = np.pad(path, ((k // 2, k // 2), (0, 0)), mode='edge')
    smooth = np.stack([np.convolve(pad[:, j], np.ones(k) / k, 'valid') for j in range(2)], 1)
    jitter = np.linalg.norm(path - smooth, axis=1)           # px at 96 wide
    speed = np.linalg.norm(s, axis=1) * fps                   # px/s pan speed
    per = []
    for sec in range(int(np.ceil(n / fps))):
        a, b = sec * fps, min(n, (sec + 1) * fps)
        per.append((sec, round(float(jitter[a:b].mean()), 2), round(float(speed[a:b].mean()), 1)))
    return r['id'], dur, fps, per

def strip(r):
    src = R + '/source/' + r['file']
    dur = float(r['dur'] or 0)
    step = 1 if dur <= 24 else (3 if dur <= 70 else 8)
    out = f"{OUT}/strips/{r['id']}.jpg"
    if os.path.exists(out): return
    n = max(1, int(dur // step) + (0 if dur % step < 0.3 else 1))
    cols = min(n, 12)
    rows_ = (n + cols - 1) // cols
    vf = (f"fps=1/{step},scale=150:-2,pad=150:268:(ow-iw)/2:(oh-ih)/2,"
          f"drawtext=fontfile='{FONT}':text='{r['id']} %{{eif\\:t\\:d}}s':x=3:y=3:fontsize=15:fontcolor=yellow:box=1:boxcolor=black,"
          f"tile={cols}x{rows_}:padding=2")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', vf, '-frames:v', '1', '-q:v', '4', out])

with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(shake, rows))
    list(ex.map(strip, rows))
with open(OUT + '/shake.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh); w.writerow(['id', 'sec', 'jitter_px', 'pan_px_s'])
    for iid, dur, fps, per in res:
        for sec, j, sp in per: w.writerow([iid, sec, j, sp])
summ = []
for iid, dur, fps, per in res:
    js = [j for _, j, _ in per]
    if not js: continue
    best = min(range(len(js)), key=lambda i: sum(js[i:i + 3]) / len(js[i:i + 3]))
    summ.append((iid, round(dur, 1), round(float(np.median(js)), 2), round(min(js), 2), best))
summ.sort(key=lambda x: x[2])
with open(OUT + '/shake_summary.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh); w.writerow(['id', 'dur', 'median_jitter', 'min_jitter', 'calmest_3s_start'])
    w.writerows(summ)
print('videos', len(rows), 'analysed', len(summ))
for s in summ: print(s)

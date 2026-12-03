"""Onsets + 0.5 s RMS inside a window of a music file. usage: onsets_window.py file start end [pct]"""
import subprocess, sys, numpy as np
src, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
pct = float(sys.argv[4]) if len(sys.argv) > 4 else 92
sr, hop, win = 22050, 512, 2048
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a), '-t', str(b - a), '-i', src, '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True).stdout
x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
n = 1 + (len(x) - win) // hop
fr = np.lib.stride_tricks.as_strided(x, (n, win), (x.strides[0] * hop, x.strides[0]))
lg = np.log1p(np.abs(np.fft.rfft(fr * np.hanning(win), axis=1)) * 10)
fl = np.concatenate([[0], np.maximum(0, np.diff(lg, axis=0)).sum(1)])
fl = (fl - np.convolve(fl, np.ones(16) / 16, 'same')).clip(0)
t = a + np.arange(n) * hop / sr
thr = np.percentile(fl, pct)
pk = []
for i in range(1, n - 1):
    if fl[i] > thr and fl[i] >= fl[i - 1] and fl[i] >= fl[i + 1] and (not pk or t[i] - pk[-1][0] > 0.2):
        pk.append((round(float(t[i]), 2), round(float(fl[i] / thr), 1)))
print('onsets (t, strength):', pk)
print('RMS 0.5s:', ' '.join(f'{a + k * 0.5:.1f}:{20 * np.log10(np.sqrt((g ** 2).mean()) + 1e-9):.0f}' for k, g in enumerate(np.array_split(x, int(len(x) / sr / 0.5)))))

"""Onset envelope + tempo estimate + loudness sections for a music file (numpy only)."""
import subprocess, sys, numpy as np
src = sys.argv[1]
sr = 22050
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True).stdout
x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
hop, win = 512, 2048
n = 1 + (len(x) - win) // hop
frames = np.lib.stride_tricks.as_strided(x, (n, win), (x.strides[0] * hop, x.strides[0]))
spec = np.abs(np.fft.rfft(frames * np.hanning(win), axis=1))
logs = np.log1p(spec * 10)
flux = np.maximum(0, np.diff(logs, axis=0)).sum(axis=1)
flux = np.concatenate([[0], flux])
flux = (flux - np.convolve(flux, np.ones(16) / 16, 'same')).clip(0)
fps = sr / hop
t = np.arange(n) / fps
# tempo via autocorrelation over 50-160 BPM
ac = np.correlate(flux - flux.mean(), flux - flux.mean(), 'full')[n - 1:]
lags = np.arange(len(ac))
bpm = 60 * fps / np.maximum(lags, 1)
m = (bpm > 50) & (bpm < 160)
cand = sorted(zip(ac[m], bpm[m]), reverse=True)[:8]
print('tempo candidates (BPM):', [round(b, 1) for _, b in cand])
best = cand[0][1]
period = 60 / best
# phase: choose offset maximizing flux at beat grid
best_off, best_score = 0, -1
for off in np.arange(0, period, 0.01):
    idx = ((np.arange(off, t[-1], period)) * fps).astype(int)
    s = flux[idx[idx < n]].sum()
    if s > best_score: best_off, best_score = off, s
beats = np.arange(best_off, t[-1], period)
print(f'chosen BPM {best:.1f}, period {period:.3f}s, first beat {best_off:.2f}s, beats {len(beats)}')
# strong onsets
thr = np.percentile(flux, 97)
peaks = [i for i in range(1, n - 1) if flux[i] > thr and flux[i] >= flux[i - 1] and flux[i] >= flux[i + 1]]
pk = []
for i in peaks:
    if not pk or t[i] - pk[-1] > 0.25: pk.append(round(float(t[i]), 2))
print('strong onsets:', pk[:80])
# loudness per 2 s
seg = [x[int(s * sr):int((s + 2) * sr)] for s in np.arange(0, len(x) / sr - 1, 2)]
print('RMS dB per 2s:', [round(float(20 * np.log10(np.sqrt((g ** 2).mean()) + 1e-9)), 1) for g in seg])
np.savetxt(sys.argv[2], beats, fmt='%.3f')

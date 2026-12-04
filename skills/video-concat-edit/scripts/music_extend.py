"""Stretch ONE music track to a longer film by repeating a bar-aligned middle section (numpy only).

  py music_extend.py MUSIC.mp3 EXTEND_SECONDS                       # list the best splice points
  py music_extend.py MUSIC.mp3 EXTEND_SECONDS --out bed.wav --total FILM_SECONDS   # also render the bed

Splice: play the track to t2, jump back to t1 (t2 - t1 ~= EXTEND, a whole number of bars), run on to the
track's own ending. For each candidate the onset envelope around t2 is cross-correlated with the one around t1
(lag search +-0.35 s puts the jump exactly on the beat), and the loudness on both sides is compared.
score = onset correlation - 0.08 * |loudness difference dB| - 0.03 * |extension - EXTEND|. A random-position baseline (95th percentile of the
correlation) is printed for comparison: a usable splice is well above it.

EXTEND: the track's audible end (where its RMS falls away, see beats.py) plus EXTEND should land on the film's end.
One track stretched this way usually sounds more continuous than a crossfade into a different track, but it is a
starting point: listen to the splice, and switch tracks instead when the film calls for a change of mood.
"""
import subprocess
import sys

import numpy as np

args = [a for a in sys.argv[1:] if not a.startswith("--")]
src, want = args[0], float(args[1])
opt = {sys.argv[i]: sys.argv[i + 1] for i in range(len(sys.argv) - 1) if sys.argv[i].startswith("--")}

sr, hop, win = 22050, 256, 2048
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                                 capture_output=True).stdout, np.int16).astype(np.float32) / 32768
dur = len(x) / sr
n = 1 + (len(x) - win) // hop
fr = np.lib.stride_tricks.as_strided(x, (n, win), (x.strides[0] * hop, x.strides[0]))
sp = np.log1p(np.abs(np.fft.rfft(fr * np.hanning(win), axis=1)) * 10)
flux = np.concatenate([[0], np.maximum(0, np.diff(sp, axis=0)).sum(axis=1)])
fps = sr / hop

# tempo (autocorrelation of the onset envelope, 60-150 BPM)
f0 = (flux - np.convolve(flux, np.ones(32) / 32, "same")).clip(0)
ac = np.correlate(f0 - f0.mean(), f0 - f0.mean(), "full")[n - 1:]
bpm = 60 * fps / np.maximum(np.arange(len(ac)), 1)
m = (bpm > 60) & (bpm < 150)
tempo = sorted(zip(ac[m], bpm[m]), reverse=True)[0][1]
period = 60 / tempo


def seg(t, w=6.0):
    i, k = int(t * fps), int(w * fps)
    return flux[max(0, i - k):i + k]


def loud(t):
    i = int(t * sr)
    return 20 * np.log10(np.sqrt((x[max(0, i - 2 * sr):i + 2 * sr] ** 2).mean()) + 1e-9)


lo, hi = 20.0, dur - 25.0     # keep away from intro and outro
res = []
for bars in range(max(1, int((want - 3) / (4 * period))), int((want + 3) / (4 * period)) + 1):
    D = bars * 4 * period
    if abs(D - want) > 3:
        continue
    for t2 in np.arange(lo + D, hi, period):
        a = seg(t2)
        best = None
        for lag in np.arange(-0.35, 0.351, 2 / fps):
            b = seg(t2 - D + lag)
            if len(b) != len(a):
                continue
            c = np.corrcoef(a, b)[0, 1]
            if best is None or c > best[0]:
                best = (c, lag)
        if best:
            t1 = t2 - D + best[1]
            dl = loud(t1) - loud(t2)
            res.append((best[0] - 0.08 * abs(dl) - 0.03 * abs(t2 - t1 - want), best[0], t1, t2, t2 - t1, dl))
res.sort(reverse=True)
rng = np.random.default_rng(0)
ref = seg((lo + hi) / 2)
base = [np.corrcoef(ref, seg(u))[0, 1] for u in rng.uniform(lo, hi, 200) if len(seg(u)) == len(ref)]
print(f"track {dur:.1f}s, tempo {tempo:.1f} BPM; random-position correlation p95 {np.percentile(base, 95):.2f}")
print("score  corr   t1(jump to)  t2(jump from)  extension  dB(t1-t2)")
for s, c, t1, t2, d, dl in res[:6]:
    print(f"{s:.3f}  {c:.3f}  {t1:9.3f}   {t2:9.3f}      {d:6.2f}    {dl:+.2f}")

if "--out" in opt and res:
    _, _, t1, t2, _, _ = res[0]
    total = float(opt.get("--total", dur + t2 - t1))
    xf = 0.5
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-t", f"{t2 + xf / 2:.3f}", "-i", src, "-ss", f"{t1 - xf / 2:.3f}", "-i", src,
                    "-filter_complex", f"[0:a][1:a]acrossfade=d={xf}:c1=tri:c2=tri,apad,atrim=0:{total:.3f},aresample=48000[a]",
                    "-map", "[a]", "-ac", "2", opt["--out"]], check=True)
    print(f"bed -> {opt['--out']}  (jump {t2:.3f} -> {t1:.3f}, {total:.1f}s)")

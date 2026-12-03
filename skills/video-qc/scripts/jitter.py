"""Camera jitter of a video or of one segment of it: sub-pixel phase correlation between consecutive 192-px-wide
gray frames, reported as deviation from a 0.8 s smoothed path (px at 192 wide; lower = steadier).
usage: py jitter.py FILE[@START+DUR] ...      e.g. py jitter.py out.mp4@12.4+2.8 nostab.mp4@12.4+2.8
Compare the same segment of a stabilised and an unstabilised export. Falling snow, rain and water ripples
disturb the measure; confirm those shots by tracking a fixed bright point by eye on extracted frames."""
import subprocess, sys, numpy as np
W, H, FPS = 192, 340, 30
for arg in sys.argv[1:]:
    f, seg = (arg.rsplit('@', 1) + [''])[:2] if '@' in arg and '+' in arg.rsplit('@', 1)[-1] else (arg, '')
    pre = []
    if seg:
        a, d = seg.split('+'); pre = ['-ss', a, '-t', d]
    raw = subprocess.run(['ffmpeg', '-v', 'error', *pre, '-i', f, '-vf', f'fps={FPS},scale={W}:{H},format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    n = len(raw) // (W * H)
    if n < 3: print(f'{arg}: too few frames ({n})'); continue
    v = np.frombuffer(raw[:n * W * H], np.uint8).reshape(n, H, W).astype(np.float32)
    win = np.outer(np.hanning(H), np.hanning(W))
    F = np.fft.fft2((v - v.mean(axis=(1, 2), keepdims=True)) * win)
    def ref(a, b, c):
        d = a - 2 * b + c
        return 0 if abs(d) < 1e-9 else 0.5 * (a - c) / d
    sh = [(0, 0)]
    for i in range(1, n):
        c = F[i] * np.conj(F[i - 1]); c /= np.abs(c) + 1e-9
        corr = np.fft.fftshift(np.fft.ifft2(c).real)
        y, x = np.unravel_index(np.argmax(corr), corr.shape)
        dy = ref(corr[(y - 1) % H, x], corr[y, x], corr[(y + 1) % H, x])
        dx = ref(corr[y, (x - 1) % W], corr[y, x], corr[y, (x + 1) % W])
        sh.append((x - W // 2 + dx, y - H // 2 + dy))
    path = np.cumsum(np.array(sh), axis=0)
    k = int(FPS * 0.8) | 1
    pad = np.pad(path, ((k // 2, k // 2), (0, 0)), mode='edge')
    sm = np.stack([np.convolve(pad[:, j], np.ones(k) / k, 'valid') for j in range(2)], 1)
    j = np.linalg.norm(path - sm, axis=1)
    print(f'{arg}: frames {n}, mean jitter {j.mean():.2f}px, p90 {np.percentile(j, 90):.2f}px, max step {np.abs(np.diff(path, axis=0)).max():.2f}px (192-wide)')

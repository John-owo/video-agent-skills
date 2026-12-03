r"""Stabilise one clip segment with ffmpeg vidstab (two-pass) into an intermediate file, and measure the gain.

usage: py stabilize.py SRC OUT.mp4 [--ss 2.3] [--t 4] [--smoothing 15] [--shakiness 6] [--zoom 0]
                                   [--optzoom 1] [--tripod] [--crf 16]

An alternative to Concat's built-in stabiliser for shots where that one fails. Writes OUT.mp4 (video only, source
resolution and fps) and OUT.raw.mp4 (same segment, unstabilised, same encode) and prints jitter for both, so the
decision is made on numbers. Use the stabilised file as the shot's "file" in the build spec only when it wins.
  --smoothing  frames averaged on each side (15 = about 1 s at 30 fps; higher is steadier and crops more)
  --tripod     lock the frame to the first frame: only for shots meant to be static
  --optzoom 1  static zoom just large enough to hide the borders (2 = adaptive zoom, can pump)
Limits measured on handheld phone footage: nothing here removes walking parallax, and heavy snow, rain or water
ripples mislead both the stabiliser and the jitter measure. When the numbers do not improve, re-cut instead.
"""
import os, subprocess, sys
sys.stdout.reconfigure(encoding='utf-8')
a = sys.argv[1:]


def opt(name, default=None):
    return a[a.index(name) + 1] if name in a else default


src, out = os.path.abspath(a[0]), os.path.abspath(a[1])
raw = os.path.splitext(out)[0] + '.raw.mp4'
os.makedirs(os.path.dirname(out), exist_ok=True)
seg = (['-ss', opt('--ss')] if opt('--ss') else []) + (['-t', opt('--t')] if opt('--t') else [])
trf = os.path.basename(os.path.splitext(out)[0]) + '.trf'   # relative name: the filter cannot parse C:\ paths
cwd = os.path.dirname(out)
enc = ['-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', opt('--crf', '16'), '-pix_fmt', 'yuv420p']


def ff(args):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', *args], cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode: raise SystemExit('ffmpeg failed:\n' + r.stderr[-1200:])


ff([*seg, '-i', src, '-vf', f"vidstabdetect=shakiness={opt('--shakiness', '6')}:accuracy=15:result={trf}", '-f', 'null', '-'])
tr = (f"vidstabtransform=input={trf}:smoothing={opt('--smoothing', '15')}:zoom={opt('--zoom', '0')}:optzoom={opt('--optzoom', '1')}"
      f":interpol=bicubic{':tripod=1' if '--tripod' in a else ''},unsharp=5:5:0.6:3:3:0.3")
if '--tripod' in a:   # tripod mode needs the detect pass in tripod mode too
    ff([*seg, '-i', src, '-vf', f"vidstabdetect=shakiness={opt('--shakiness', '6')}:accuracy=15:tripod=1:result={trf}", '-f', 'null', '-'])
ff([*seg, '-i', src, '-vf', tr, *enc, out])
ff([*seg, '-i', src, *enc, raw])
os.remove(os.path.join(cwd, trf))
j = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'video-qc', 'scripts', 'jitter.py')
subprocess.run([sys.executable, j, raw, out])

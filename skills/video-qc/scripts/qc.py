"""Measure an exported video and write check frames. Numbers only: it cannot tell whether the edit looks or sounds right.

usage: py qc.py OUT.mp4 [--frames DIR] [--build PROJECT-build.json] [--every SECONDS] [--allow-dips] [--silent] [--peaks]

Prints: container facts, integrated loudness (LUFS), true peak (dBFS), black segments, frozen segments.
--frames DIR writes DIR/contact.png. With --build (the json build.py writes next to the project) it takes
three frames per shot (0.15 s after the cut, middle, 0.15 s before the next cut) labelled with shot id and
time; without it, one frame every --every seconds (default 2).
--allow-dips: black shorter than 0.5 s is reported as a fade dip, not a failure (films that fade to black
between sections on purpose, e.g. video-narrated-explainer output).
--silent: the file is a generated clip with no sound on purpose; a missing audio stream is not a failure.
--peaks: also print the five loudest seconds (sample peak), to find where a true-peak failure comes from
(Aomori: the loudest seconds were narration over music, fixed by voice gain 1.0 -> 0.9).
Black under 0.6 s at the very start (a fade in from black) and in the last 1.5 s (fade out) is not a failure.
Exit code 1 when a hard check fails (true peak > -1.0 dBFS, any black segment, no audio/video stream).
"""
import json, os, re, subprocess, sys
sys.stdout.reconfigure(encoding='utf-8')
a = sys.argv[1:]
src = a[0]


def opt(name, default=None):
    return a[a.index(name) + 1] if name in a else default


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')


fail = []
info = json.loads(run(['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', src]).stdout or '{}')
dur = float(info.get('format', {}).get('duration', 0))
vs = [s for s in info.get('streams', []) if s['codec_type'] == 'video']
au = [s for s in info.get('streams', []) if s['codec_type'] == 'audio']
if vs:
    v = vs[0]
    print(f"video  {v['width']}x{v['height']}  {v.get('r_frame_rate')} fps  {v['codec_name']} {v.get('pix_fmt')}  {dur:.2f} s  "
          f"{int(info['format'].get('size', 0)) / 1e6:.1f} MB")
else: fail.append('no video stream')
if au: print(f"audio  {au[0]['codec_name']} {au[0].get('sample_rate')} Hz {au[0].get('channels')} ch")
elif '--silent' not in a: fail.append('no audio stream')

if au:
    err = run(['ffmpeg', '-hide_banner', '-nostats', '-i', src, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-']).stderr
    tail = err[err.rfind('Summary:'):]
    lufs = re.search(r'I:\s+(-?[\d.]+) LUFS', tail)
    peak = re.search(r'Peak:\s+(-?[\d.]+|-inf) dBFS', tail)
    lra = re.search(r'LRA:\s+(-?[\d.]+) LU', tail)
    print(f"loudness  {lufs[1] if lufs else '?'} LUFS   true peak {peak[1] if peak else '?'} dBFS   LRA {lra[1] if lra else '?'} LU")
    if peak and peak[1] != '-inf' and float(peak[1]) > -1.0: fail.append(f'true peak {peak[1]} dBFS is above -1.0: lower the loudest gain')
    if lufs and not -16.5 <= float(lufs[1]) <= -13.5: print(f'  note: {lufs[1]} LUFS is outside the usual -16 to -14 range for social video')

if au and '--peaks' in a:
    err = run(['ffmpeg', '-hide_banner', '-nostats', '-i', src, '-vn', '-af',
               'asetnsamples=48000,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.Peak_level', '-f', 'null', '-']).stderr
    secs = re.findall(r'pts_time:([\d.]+)', err)
    lv = re.findall(r'Peak_level=(-?[\d.]+|-inf)', err)
    top = sorted(((float(v), float(t)) for t, v in zip(secs, lv) if v != '-inf'), reverse=True)[:5]
    print('loudest seconds', [(f'{t:.0f}s', f'{v:.1f} dBFS') for v, t in top])

if vs:
    err = run(['ffmpeg', '-hide_banner', '-nostats', '-i', src, '-an', '-vf', 'blackdetect=d=0.1:pix_th=0.10,freezedetect=n=-60dB:d=1.0',
               '-f', 'null', '-']).stderr
    black = re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', err)
    freeze = list(zip(re.findall(r'freeze_start: ([\d.]+)', err), re.findall(r'freeze_duration: ([\d.]+)', err)))
    print('black segments ', black or 'none')
    print('frozen segments', [(s, f'{float(d):.1f}s') for s, d in freeze] or 'none',
          '(expected for still photos and locked-off shots)' if freeze else '')
    # an intended fade to black at the very end is not a defect
    hard = [b for b in black if float(b[0]) < dur - 1.5 and not (float(b[0]) < 0.05 and float(b[1]) <= 0.6)]
    if len(hard) < len([b for b in black if float(b[0]) < dur - 1.5]): print('  black under 0.6 s at the start: fade in, allowed')
    if '--allow-dips' in a:
        dips = [b for b in hard if float(b[1]) - float(b[0]) < 0.5]
        hard = [b for b in hard if b not in dips]
        if dips: print(f'  {len(dips)} fade dip(s) under 0.5 s allowed by --allow-dips')
    if hard: fail.append(f'black segment(s) inside the film: {hard}')

out = opt('--frames')
if out and vs:
    os.makedirs(out, exist_ok=True)
    marks = []
    if opt('--build'):
        for sid, st, d, *_ in json.load(open(opt('--build'), encoding='utf-8'))['shots']:
            marks += [(st + min(0.15, d / 4), sid), (st + d / 2, sid), (st + d - min(0.15, d / 4), sid)]
    else:
        step = float(opt('--every', 2))
        t = step / 2
        while t < dur: marks.append((t, '')); t += step
    FONT = 'C\\:/Windows/Fonts/arialbd.ttf'
    tiles = []
    for n, (t, sid) in enumerate(marks):
        p = f'{out}/f{n:03d}.jpg'
        label = f'{sid} {t:.2f}s'.strip().replace(':', '\\:')
        run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', src, '-frames:v', '1', '-vf',
             f"scale=-2:480,drawtext=fontfile='{FONT}':text='{label}':x=6:y=6:fontsize=20:fontcolor=yellow:box=1:boxcolor=black@0.7:boxborderw=4",
             '-q:v', '3', p])
        if os.path.exists(p): tiles.append(p)
    cols = 6 if len(tiles) > 12 else max(1, min(len(tiles), 4))
    rows = (len(tiles) + cols - 1) // cols
    lst = f'{out}/_list.txt'
    with open(lst, 'w', encoding='utf-8') as f:
        for p in tiles + [tiles[-1]] * (cols * rows - len(tiles)): f.write(f"file '{p}'\n")
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-vf', f'tile={cols}x{rows}:padding=4:color=black',
         '-frames:v', '1', f'{out}/contact.png'])
    print(f'frames {len(tiles)} -> {out}/contact.png  (look at it; single frames stay in the folder for close inspection)')

print('RESULT', 'FAIL: ' + '; '.join(fail) if fail else 'measurements pass (viewing and listening still unverified)')
sys.exit(1 if fail else 0)

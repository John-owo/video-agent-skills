r"""Cut a talking video by its transcript: keep the chosen segments, drop the rest and the dead air.

usage: py cut.py MEDIA TRANSCRIPT.json OUT.mp4 --keep "0-4,7,9-13" [--pad 0.12] [--max-gap 0.6] [--crf 18]
       py cut.py MEDIA TRANSCRIPT.json OUT.mp4 --drop "5,6,8"       (keep everything else)
       add --dry to print the cut list without rendering

Segment ids are the [n] in transcript.txt. Kept segments that are closer than --max-gap seconds stay joined
(natural pauses survive); longer silences are removed. Each piece gets --pad seconds of air on both sides and a
10 ms audio fade so cuts do not click. Writes OUT.mp4, OUT.cutlist.json and OUT.transcript/ (transcript.json
re-timed to the new video, ready for `transcribe.py OUT.mp4 --from-json ...` to make subtitles).
The source is never modified. Picture cuts are hard cuts: cover visible jumps with b-roll or a punch-in later.
"""
import json, os, subprocess, sys
sys.stdout.reconfigure(encoding='utf-8')
a = sys.argv[1:]


def opt(name, default=None):
    return a[a.index(name) + 1] if name in a else default


src, tj, out = a[0], a[1], a[2]
PAD, GAP = float(opt('--pad', 0.12)), float(opt('--max-gap', 0.6))
T = json.load(open(tj, encoding='utf-8'))
segs = {s['id']: s for s in T['segments']}


def ids(spec):
    r = set()
    for p in spec.split(','):
        p = p.strip()
        if not p: continue
        lo, hi = (p.split('-') + [p])[:2] if '-' in p else (p, p)
        r.update(range(int(lo), int(hi) + 1))
    return r


keep = ids(opt('--keep')) if opt('--keep') else set(segs) - ids(opt('--drop', ''))
missing = keep - set(segs)
if missing: raise SystemExit(f'no such segment ids: {sorted(missing)}')
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src],
                           capture_output=True, text=True).stdout.strip())
pieces = []   # [start, end, [segment ids]]
for i in sorted(keep):
    s = segs[i]
    a0, b0 = max(0.0, s['start'] - PAD), min(dur, s['end'] + PAD)
    if pieces and a0 - pieces[-1][1] <= GAP and i - 1 in keep and pieces[-1][2][-1] == i - 1:
        pieces[-1][1] = b0; pieces[-1][2].append(i)
    else:
        if pieces and a0 < pieces[-1][1]: a0 = pieces[-1][1]
        pieces.append([a0, b0, [i]])
total = sum(b - x for x, b, _ in pieces)
print(f'{len(keep)}/{len(segs)} segments kept in {len(pieces)} pieces: {dur:.1f}s -> {total:.1f}s')
for x, b, g in pieces: print(f'  {x:8.2f} - {b:8.2f}  ({b - x:5.2f}s)  segments {g[0]}-{g[-1]}')
if '--dry' in a: raise SystemExit(0)

has_v = bool(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=index',
                             '-of', 'csv=p=0', src], capture_output=True, text=True).stdout.strip())
fc, lab = [], ''
for n, (x, b, _) in enumerate(pieces):
    d = b - x
    if has_v: fc.append(f'[0:v]trim={x:.3f}:{b:.3f},setpts=PTS-STARTPTS[v{n}]')
    fc.append(f'[0:a]atrim={x:.3f}:{b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st={max(d - 0.01, 0):.3f}:d=0.01[a{n}]')
    lab += (f'[v{n}]' if has_v else '') + f'[a{n}]'
fc.append(f'{lab}concat=n={len(pieces)}:v={1 if has_v else 0}:a=1' + ('[v][a]' if has_v else '[a]'))
script = out + '.filter.txt'
open(script, 'w', encoding='utf-8').write(';\n'.join(fc))
cmd = ['ffmpeg', '-v', 'error', '-y', '-i', src, '-/filter_complex', script]   # ffmpeg 7+: read the option value from a file
cmd += (['-map', '[v]', '-c:v', 'libx264', '-preset', 'medium', '-crf', opt('--crf', '18'), '-pix_fmt', 'yuv420p'] if has_v else [])
cmd += ['-map', '[a]', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out]
r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
os.remove(script)
if r.returncode: raise SystemExit('ffmpeg failed:\n' + r.stderr[-1500:])

# re-time the kept transcript onto the new timeline
new, t0 = [], 0.0
for x, b, g in pieces:
    for i in g:
        s = segs[i]
        sh = t0 - x
        new.append({'id': len(new), 'src_id': i, 'start': round(s['start'] + sh, 3), 'end': round(s['end'] + sh, 3),
                    'text': s['text'], 'words': [{'w': w['w'], 's': round(w['s'] + sh, 3), 'e': round(w['e'] + sh, 3)} for w in s['words']]})
    t0 += b - x
od = os.path.splitext(out)[0] + '.transcript'
os.makedirs(od, exist_ok=True)
json.dump(dict(T, duration=round(total, 3), segments=new), open(od + '/transcript.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'source': src, 'pieces': [{'start': x, 'end': b, 'segments': g} for x, b, g in pieces]},
          open(os.path.splitext(out)[0] + '.cutlist.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('wrote', out, '|', od + '/transcript.json')

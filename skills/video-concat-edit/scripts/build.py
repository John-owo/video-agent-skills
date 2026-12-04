"""Build a Concat project from an edit spec (JSON) and export it.

usage: py build.py SPEC.json            build <root>/projects/<name>, export <root>/<output>
       py build.py SPEC.json --dry      print the shot table only (no Concat, nothing written)
       py build.py SPEC.json --nostab   same timeline with stabilisation off, for jitter comparison:
                                        projects/<name>-nostab, cache/stab-compare/<name>-nostab.mp4
       py build.py SPEC.json --noexport build and save the project, skip the export

Refuses to overwrite an existing project folder: bump "name" (v1, v2, ...) for every revision so
earlier versions stay intact. The spec format is documented in ../references/spec.md.
"""
import json, os, re, subprocess, sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

args = [a for a in sys.argv[1:] if not a.startswith('--')]
DRY, NOSTAB, NOEXPORT = ('--dry' in sys.argv), ('--nostab' in sys.argv), ('--noexport' in sys.argv)
S = json.load(open(args[0], encoding='utf-8'))
R = S['root'].replace('\\', '/').rstrip('/')
NAME = S['name'] + ('-nostab' if NOSTAB else '')
OUT = f"{R}/cache/stab-compare/{NAME}.mp4" if NOSTAB else f"{R}/{S['output']}"
PATH = f'{R}/projects/{NAME}'
V = {'width': 1080, 'height': 1920, 'fps': 30, **S.get('video', {})}


def P(f):
    f = f.replace('\\', '/')
    return f if re.match(r'^[A-Za-z]:/', f) else f'{R}/{f}'


def probe(f):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f],
                         capture_output=True, text=True).stdout.strip()
    if not out: raise SystemExit(f'cannot read {f}')
    return float(out)


# ---------- timing ----------
M = S.get('music')
MUSIC_IN = M.get('in', 0.0) if M else 0.0
G = S.get('grid')
ON = []
if G and M and G.get('snap', 0.15) > 0:
    import numpy as np

    def onsets(path, a, b):
        sr, hop, win = 22050, 512, 2048
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a), '-t', str(b - a), '-i', path, '-ac', '1',
                              '-ar', str(sr), '-f', 's16le', '-'], capture_output=True).stdout
        x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
        n = 1 + (len(x) - win) // hop
        fr = np.lib.stride_tricks.as_strided(x, (n, win), (x.strides[0] * hop, x.strides[0]))
        lg = np.log1p(np.abs(np.fft.rfft(fr * np.hanning(win), axis=1)) * 10)
        fl = np.concatenate([[0], np.maximum(0, np.diff(lg, axis=0)).sum(1)])
        fl = (fl - np.convolve(fl, np.ones(16) / 16, 'same')).clip(0)
        t = a + np.arange(n) * hop / sr
        thr = np.percentile(fl, 90)
        return [float(t[i]) for i in range(1, n - 1) if fl[i] > thr and fl[i] >= fl[i - 1] and fl[i] >= fl[i + 1]]
    ON = onsets(P(M['file']), MUSIC_IN, MUSIC_IN + S['total'] + 2)


def snap(m):
    near = [o for o in ON if abs(o - m) <= G.get('snap', 0.15)]
    return min(near, key=lambda o: abs(o - m)) if near else m


SH = S['shots']
IMG = ('.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tif', '.tiff', '.heic', '.avif')


def still(s): return s['file'].lower().endswith(IMG)


ids = [s['id'] for s in SH]
if len(set(ids)) != len(ids): raise SystemExit('shot ids must be unique')
# without a grid, 'total' may be omitted: it is the sum of the shots' 'dur'
TOTAL = float(S['total']) if 'total' in S else float(sum(s.get('dur', 0) for s in SH))
start, k, t = {}, 0.0, 0.0
for n, s in enumerate(SH):
    if 'beats' in s and not G: raise SystemExit(f"{s['id']}: 'beats' needs a 'grid'")
    if n == 0: start[s['id']] = 0.0
    elif G: start[s['id']] = snap(G['origin'] + k * 60 / G['bpm']) - MUSIC_IN
    else: start[s['id']] = t
    if G: k += s.get('beats') or 0
    else: t += s.get('dur') or 0
srclen = {s['id']: (1e9 if still(s) else probe(P(s['file']))) for s in SH}   # a still lasts as long as asked
last = SH[-1]
avail = srclen[last['id']] - last.get('in', 0) - 0.05
if TOTAL - start[last['id']] > avail:        # last shot too short: start it later, previous shot holds
    start[last['id']] = TOTAL - avail
dur = {s['id']: (start[SH[n + 1]['id']] if n + 1 < len(SH) else TOTAL) - start[s['id']] for n, s in enumerate(SH)}
bad = []
print(f"{'id':<8}{'start':>8}{'dur':>7}{'in':>8}{'src':>8}  grade/stab/transition")
for s in SH:
    i, inp = s['id'], s.get('in', 0)
    print(f"{i:<8}{start[i]:>8.2f}{dur[i]:>7.2f}{inp:>8.2f}{('still' if still(s) else format(srclen[i], '.2f')):>8}  {s.get('grade', '-')}"
          f"{' stab' if s.get('stabilize') else ''} {s.get('transition', '')}")
    if dur[i] <= 0.2: bad.append(f'{i}: duration {dur[i]:.2f}s')
    if still(s) and inp: bad.append(f'{i}: a still has no in-point')
    if still(s) and s.get('speed'): bad.append(f'{i}: a still has no speed')
    need = inp + dur[i] * s.get('speed', 1.0)
    if need > srclen[i] + 0.02: bad.append(f'{i}: needs {need:.2f}s of a {srclen[i]:.2f}s source')
if M and MUSIC_IN + TOTAL > probe(P(M['file'])) + 0.02: bad.append('music is shorter than in + total')
print('total', round(TOTAL, 2), '| music in', round(MUSIC_IN, 3))
if bad: raise SystemExit('spec errors:\n  ' + '\n  '.join(bad))


def tm(v):
    """number, or '@SHOT', '@SHOT+0.15', '@SHOT-0.25', '@end', '@end-1.0' -> timeline seconds"""
    if isinstance(v, (int, float)): return float(v)
    m = re.match(r'^@([^+\-]+)([+\-][\d.]+)?$', v)
    base = TOTAL if m[1] == 'end' else start[m[1]]
    return base + float(m[2] or 0)


if DRY: raise SystemExit(0)
if os.path.exists(PATH): raise SystemExit('project exists (bump "name"): ' + PATH)
os.makedirs(os.path.dirname(OUT), exist_ok=True)

# ---------- build ----------
from cc import Concat
c = Concat()
c('project_create', location=R + '/projects', name=NAME,
  video={'width': V['width'], 'height': V['height'], 'rateNum': V['fps'], 'rateDen': 1})
VT = 'T1'


def clips(): return {x['id']: x for x in c('timeline_read', path=PATH)['timeline']['clips']}


def place(media, track, t0, inp, d, park, speed=1.0):
    """add far to the right, trim both edges, then move: trimming in place would ripple/overlap neighbours"""
    cid = c('clip_add', path=PATH, mediaId=media, trackId=track, start=park)['createdId']
    if inp: c('clip_trim', path=PATH, clipId=cid, edge='start', delta=inp)
    c('clip_trim', path=PATH, clipId=cid, edge='end', delta=d * speed - clips()[cid]['duration'])
    if speed != 1.0: c('clip_speed', path=PATH, clipId=cid, speed=speed)   # same source stretch, timeline length becomes d
    c('edit_apply', path=PATH, command={'op': 'moveClips', 'moves': [{'clipId': cid, 'start': t0, 'trackId': track}]})
    got = clips()[cid]
    if abs(got['start'] - t0) > 1e-3 or abs(got['duration'] - d) > 1e-3:
        raise RuntimeError(f'clip placed at {got["start"]} dur {got["duration"]}, wanted {t0} {d}')
    return cid


_media = {}


def media(f):
    """import a file once; a second shot from the same file reuses the bin item"""
    if f not in _media: _media[f] = c('media_import', path=PATH, file=f)['createdId']
    return _media[f]


GR = S.get('grades', {})
FADE = S.get('fadeOutLast', 0)
for n, s in enumerate(SH):
    i, d = s['id'], dur[s['id']]
    mid = media(P(s['file']))
    cid = place(mid, VT, start[i], s.get('in', 0), d, 1000 + n * 400, s.get('speed', 1.0))
    c('clip_frame', path=PATH, clipId=cid, framing=s.get('framing', 'fill'))
    patch = {'muted': not s.get('keepAudio', False)}
    if s.get('keepAudio') and 'volume' in s: patch['volume'] = s['volume']
    fx = ([{'id': 'concat.adjust', 'params': GR[s['grade']]}] if s.get('grade') else []) + \
         [{'id': e['id'], 'params': e.get('params', {}), **({'keys': e['keys']} if e.get('keys') else {})} for e in s.get('effects', [])]
    if fx: patch['videoEffects'] = fx   # looks, blur, shake, grain, glow, keys... ids from effects_list
    if s.get('audioEffects'): patch['filters'] = [{'id': e['id'], 'params': e.get('params', {})} for e in s['audioEffects']]
    if s.get('transition'):
        tr = s['transition']
        patch['transitionIn'] = {'id': tr[0], 'duration': tr[1], **({'params': tr[2]} if len(tr) > 2 else {})}
    if s.get('motion'): patch['motion'] = s['motion']            # {'in': {'kind','seconds'}, 'out': {...}, 'loop': {'kind','seconds','amount'}}
    if s.get('background'): patch['background'] = s['background']  # {'kind': 'blur', 'amount': 0.6} behind a 'fit' picture
    patch.update(s.get('patch', {}))                              # anything else clip_update takes: blend, opacity, flipH, crop, masks
    if n == 0 and S.get('fadeInFirst'): patch['fadeIn'] = S['fadeInFirst']
    c('clip_update', path=PATH, clipId=cid, patch=patch)
    if s.get('stabilize') and not NOSTAB:
        st = s['stabilize'] if isinstance(s['stabilize'], dict) else {'smoothness': 0.5, 'maxZoom': 1.15}
        c('edit_apply', path=PATH, command={'op': 'setClipStabilize', 'clipId': cid, 'stabilize': st})
    for prop, key in (('scale', 'zoom'), ('offsetX', 'panX'), ('offsetY', 'panY')):   # slow push-in / drift, mainly for stills
        if key in s:
            base = clips()[cid].get(prop, 1.0 if prop == 'scale' else 0.0)   # 'fill' framing already set a scale: animate relative to it
            v0, v1 = ((base * s[key][0], base * s[key][1]) if prop == 'scale' else (base + s[key][0], base + s[key][1]))
            c('keyframe_set', path=PATH, clipId=cid, property=prop, at=0.0, value=v0)
            c('keyframe_set', path=PATH, clipId=cid, property=prop, at=1.0, value=v1)
    if n == len(SH) - 1 and FADE:   # clip fadeOut is audio-only in Concat: fade the picture with opacity keys
        c('keyframe_set', path=PATH, clipId=cid, property='opacity', at=max(0.0, 1 - FADE / d), value=1.0)
        c('keyframe_set', path=PATH, clipId=cid, property='opacity', at=1.0, value=0.0, ease=[0.4, 0, 0.6, 1])

if S.get('scrim'):   # bottom-half black gradient so white titles stay readable on snow/sky
    sc = S['scrim'] if isinstance(S['scrim'], dict) else {}
    tr = c('track_add', path=PATH)['createdId']
    style = {'kind': 'square', 'width': V['width'] / V['height'], 'height': sc.get('height', 0.5), 'cornerRadius': 0,
             'fill': '#00000000', 'strokeWidth': 0,
             'gradient': {'angle': 90, 'color': sc.get('color', '#000000a6'), 'radial': False}}
    for a_, b_ in sc.get('spans', [[0, TOTAL]]):   # 'spans': [[start, end], ...] leaves light-background shots unshaded
        sid = c('edit_apply', path=PATH, command={'op': 'addShapeClip', 'start': a_, 'duration': b_ - a_, 'name': 'Title scrim',
                                                  'style': style, 'trackId': tr})['createdId']
        c('clip_transform', path=PATH, clipId=sid, offsetY=sc.get('offsetY', 0.25))

TI = S.get('titles', [])
lanes = [c('track_add', path=PATH)['createdId'] for _ in range(1 + max([t.get('lane', 0) for t in TI], default=-1))]
for t in TI:   # titles that overlap in time must sit on different lanes
    st = {'content': t['text'], 'fontFamily': 'Georgia', 'fontSize': 0.016, 'fontWeight': 400, 'italic': False,
          'tracking': 0.0, 'color': '#ffffff', 'opacity': 1.0, 'shadow': True, **t.get('style', {})}
    s0, e0 = tm(t['start']), tm(t['end'])
    cid = c('title_add', path=PATH, start=s0, duration=e0 - s0, style=st, offsetY=t.get('y', 0.0),
            trackId=lanes[t.get('lane', 0)])['createdId']
    mo = t.get('motion') or {'in': {'kind': 'fade', 'seconds': t.get('fadeIn', 0.6)}, 'out': {'kind': 'fade', 'seconds': t.get('fadeOut', 0.4)}}
    c('clip_update', path=PATH, clipId=cid, patch={'motion': mo, **t.get('patch', {})})
    for w in t.get('words', []):   # highlight part of the text: {'start': 0, 'end': 2, 'patch': {'color': '#ffd400', 'fontScale': 1.3}}
        c('title_style_words', path=PATH, clipId=cid, start=w['start'], end=w['end'], patch=w['patch'])

for n, o in enumerate(S.get('overlays', [])):
    tr_ = c('track_add', path=PATH)['createdId']
    f_ = P(o['file'])
    s0, e0 = tm(o.get('start', 0)), tm(o.get('end', '@end'))
    cid = place(media(f_), tr_, s0, o.get('in', 0), e0 - s0, 3000 + n * 400, o.get('speed', 1.0))
    c('clip_frame', path=PATH, clipId=cid, framing=o.get('framing', 'fit'))
    tf = {k: o[k] for k in ('scale', 'offsetX', 'offsetY', 'rotation') if k in o}
    if tf: c('clip_transform', path=PATH, clipId=cid, **tf)
    op = {'muted': not o.get('keepAudio', False), **{k: o[k] for k in ('opacity', 'blend', 'motion') if k in o}, **o.get('patch', {})}
    if o.get('effects'): op['videoEffects'] = [{'id': e['id'], 'params': e.get('params', {})} for e in o['effects']]
    c('clip_update', path=PATH, clipId=cid, patch=op)

for L in S.get('layers', []):   # effect layers over part of the film: a flash of glitch, grain throughout, a look for one chapter
    s0, e0 = tm(L.get('start', 0)), tm(L.get('end', '@end'))
    lay = c('effect_layer_add', path=PATH, start=s0, duration=e0 - s0, effectId=L['effectId'], name=L.get('name', L['effectId']))['createdId']
    lp = {'opacity': L.get('opacity', 1.0)}
    if L.get('params'): lp['videoEffects'] = [{'id': L['effectId'], 'params': L['params']}]
    c('clip_update', path=PATH, clipId=lay, patch=lp)

if S.get('look'):   # one effect layer over the whole film ties phone and camera footage together
    lay = c('effect_layer_add', path=PATH, start=0, duration=TOTAL, effectId=S['look']['effectId'],
            name=S['look'].get('name', 'Look'))['createdId']
    c('clip_update', path=PATH, clipId=lay, patch={'opacity': S['look'].get('opacity', 0.55)})

if M:
    mt = c('track_add', path=PATH, bottom=True)['createdId']
    mc = place(media(P(M['file'])), mt, 0, MUSIC_IN, TOTAL, 0)
    c('clip_update', path=PATH, clipId=mc, patch={'fadeIn': M.get('fadeIn', 0.3), 'fadeOut': M.get('fadeOut', 1.8),
                                                  'volume': M.get('gain', 1.0),
                                                  **({'filters': [{'id': e['id'], 'params': e.get('params', {})} for e in M['effects']]} if M.get('effects') else {})})
    VO = S.get('voice', [])
    if VO:
        vt = c('track_add', path=PATH, bottom=True)['createdId']
        vmedia, spans = {}, []
        for n, v in enumerate(VO):
            f = P(v['file'])
            if f not in vmedia: vmedia[f] = media(f)
            a, b = v.get('in', 0.0), v.get('out') or probe(f)
            t0 = tm(v['at'])
            cid = place(vmedia[f], vt, t0, a, b - a, 2000 + n * 60)
            c('clip_update', path=PATH, clipId=cid, patch={'volume': v.get('gain', 1.0), 'fadeOut': 0.12,
                                                           **({'filters': [{'id': e['id'], 'params': e.get('params', {})} for e in v['effects']]} if v.get('effects') else {})})
            spans.append((t0, t0 + b - a))
        duck, g = S.get('duck', 0.35) * M.get('gain', 1.0), M.get('gain', 1.0)

        def vkey(t, val):   # keyframe position is a 0-1 fraction of the clip, not seconds
            c('keyframe_set', path=PATH, clipId=mc, property='volume', at=min(max(t / TOTAL, 0), 1), value=val)
        vkey(0, g); vkey(TOTAL, g)
        for s0, e0 in spans:
            vkey(s0 - 0.3, g); vkey(s0 - 0.05, duck); vkey(e0 + 0.05, duck); vkey(e0 + 0.45, g)

c('project_save', path=PATH)
tl = c('timeline_read', path=PATH)['timeline']
vids = sorted([x for x in tl['clips'] if x['track'] == VT], key=lambda x: x['start'])
gaps = [(round(a['end'], 4), round(b['start'], 4)) for a, b in zip(vids, vids[1:]) if abs(a['end'] - b['start']) > 0.002]
json.dump({'spec': S, 'shots': [(s['id'], start[s['id']], dur[s['id']], P(s['file']), s.get('in', 0)) for s in SH],
           'music_in': MUSIC_IN, 'timeline': tl},
          open(f'{R}/projects/{NAME}-build.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('gaps', gaps, '| timeline duration', tl['duration'])
if not NOEXPORT:
    st = c.export(PATH, OUT, crf=S.get('crf', 18), codec='h264')
    print('export', st.get('state'), st.get('error', ''), '->', OUT)
c('project_close', path=PATH, save=True)
c.close()
if gaps: raise SystemExit('video track has gaps/overlaps: fix the spec')

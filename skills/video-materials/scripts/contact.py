"""Build labeled thumbnails and per-day contact sheets for material pre-selection.
Reads <root>/index/media-exif.csv (from index.py); writes only under <root>/cache/contact/.
usage: py contact.py D:/video-agent/<slug> [folder=TAG ...]
  IDs are P001/V001 (photo/video) in time order; a TAG letter per source folder keeps sources apart
  (e.g. phone-line=L -> PL001). Folders without a TAG share the untagged counters.
"""
import csv, os, subprocess, collections, re, sys
from concurrent.futures import ThreadPoolExecutor

sys.stdout.reconfigure(encoding='utf-8')
R = sys.argv[1].replace(chr(92), '/').rstrip('/')
TAGS = dict(a.split('=', 1) for a in sys.argv[2:])
OUT = R + '/cache/contact'
TH = OUT + '/thumbs'
os.makedirs(TH, exist_ok=True)
FONT = 'C\\:/Windows/Fonts/arialbd.ttf'
T = 300  # tile size

rows = list(csv.DictReader(open(R + '/index/media-exif.csv', encoding='utf-8')))

def ts_of(r):
    m = re.search(r'(\d{8})_(\d{6})', r['FileName'])
    if m: return m[1] + m[2]
    d = (r.get('DateTimeOriginal') or r.get('CreateDate') or '').replace(':', '').replace(' ', '')
    return d[:14] if d and not d.startswith('0000') else ''

items = []  # id, file, kind, ts, day, src
cnt = collections.Counter()
for r in sorted(rows, key=lambda r: (ts_of(r) or '99', r['FileName'])):
    src = r['Directory'].strip('./')
    kind = 'V' if r['MIMEType'].startswith('video') else 'P'
    tag = TAGS.get(src, '')
    cnt[kind + tag] += 1
    iid = f"{kind}{tag}{cnt[kind + tag]:03d}"
    ts = ts_of(r)
    day = ts[:8] if ts else 'nodate'
    items.append(dict(id=iid, file=f"{src}/{r['FileName']}", kind=kind, ts=ts, day=day, src=src,
                      dur=r.get('Duration', '')))

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if p.returncode: print('ERR', ' '.join(cmd[:6]), p.stderr[-300:])

def label(text):
    text = text.replace(':', '\\:')
    return (f"scale={T}:{T}:force_original_aspect_ratio=decrease,pad={T}:{T}:(ow-iw)/2:(oh-ih)/2:color=0x202020,"
            f"drawtext=fontfile='{FONT}':text='{text}':x=6:y=6:fontsize=22:fontcolor=yellow:box=1:boxcolor=black@0.7:boxborderw=4,format=yuvj420p")

jobs = []
tiles = []  # (day, tile path)
for it in items:
    src = f"{R}/source/{it['file']}"
    hm = f"{it['ts'][8:10]}:{it['ts'][10:12]}" if it['ts'] else ''
    if it['kind'] == 'P':
        out = f"{TH}/{it['id']}.jpg"
        tiles.append((it['day'], out))
        if not os.path.exists(out):
            jobs.append(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', label(f"{it['id']} {hm}"), '-frames:v', '1', '-q:v', '4', out])
    else:
        d = float(it['dur'] or 0)
        for k, frac in zip('abc', (0.1, 0.5, 0.9)):
            t = max(0.0, d * frac)
            out = f"{TH}/{it['id']}{k}.jpg"
            tiles.append((it['day'], out))
            if not os.path.exists(out):
                jobs.append(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', src, '-vf',
                             label(f"{it['id']}{k} {hm} {d:.0f}s"), '-frames:v', '1', '-q:v', '4', out])

with ThreadPoolExecutor(6) as ex:
    list(ex.map(run, jobs))

# per-day sheets, 4x3 tiles
COLS, ROWS = 4, 3
byday = collections.defaultdict(list)
for day, p in tiles: byday[day].append(p)
sheets = []
for day in sorted(byday):
    ps = byday[day]
    for n in range(0, len(ps), COLS * ROWS):
        chunk = ps[n:n + COLS * ROWS]
        name = f"{OUT}/sheet_{day}_{n // (COLS * ROWS) + 1:02d}.jpg"
        lst = f"{OUT}/_list.txt"
        with open(lst, 'w', encoding='utf-8') as f:
            for p in chunk: f.write(f"file '{p}'\n")
            for _ in range(COLS * ROWS - len(chunk)): f.write(f"file '{chunk[-1]}'\n")
        run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst,
             '-vf', f'tile={COLS}x{ROWS}:padding=4:color=black', '-frames:v', '1', '-q:v', '3', name])
        sheets.append(name)

with open(OUT + '/items.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=['id', 'file', 'kind', 'ts', 'day', 'src', 'dur'])
    w.writeheader(); w.writerows(items)
print('items', len(items), 'tiles', len(tiles), 'sheets', len(sheets))
print(collections.Counter(os.path.basename(s)[6:14] for s in sheets))

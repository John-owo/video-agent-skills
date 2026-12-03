"""Merge cache/contact/review_g*.csv with items.csv -> index/selection.csv + previews/selection.html.
usage: py gallery.py D:/video-agent/<slug> ["頁面標題"]"""
import csv, glob, json, os, sys, html
from collections import Counter
sys.stdout.reconfigure(encoding='utf-8')
R = sys.argv[1].replace(chr(92), '/').rstrip('/')
TITLE = sys.argv[2] if len(sys.argv) > 2 else os.path.basename(R) + ' 素材初選'
KEY = os.path.basename(R)
C = R + '/cache/contact'
items = {r['id']: r for r in csv.DictReader(open(C + '/items.csv', encoding='utf-8-sig'))}
rev = {}
for fn in sorted(glob.glob(C + '/review_g*.csv')):
    for r in csv.DictReader(open(fn, encoding='utf-8-sig')):
        rid = (r.get('id') or '').strip()
        if rid: rev[rid] = {k: (v or '').strip() for k, v in r.items()}
missing = [i for i in items if i not in rev]
unknown = [i for i in rev if i not in items]
print('items', len(items), 'reviewed', len(rev), 'missing', len(missing), missing[:20], 'unknown', unknown[:10])

tech = set()
if os.path.exists(R + '/index/tech-rescue.txt'):
    tech = {l.strip() for l in open(R + '/index/tech-rescue.txt', encoding='utf-8') if l.strip()}
rows = []
for iid, it in items.items():
    r = rev.get(iid, {})
    row = {**it, **{k: r.get(k, '') for k in ['desc', 'category', 'quality', 'aesthetic', 'vertical_fit', 'tier', 'dup_of', 'note']}}
    row['pick'] = 'keep' if row['tier'] in ('A', 'B') else 'keep_tech' if iid in tech else 'drop'
    rows.append(row)
print('picks', Counter(r['pick'] for r in rows))
rows.sort(key=lambda r: (r['day'], r['ts'], r['id']))
with open(R + '/index/selection.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

from collections import Counter
print('tiers', Counter(r['tier'] or '?' for r in rows))
print('A by kind', Counter(r['kind'] for r in rows if r['tier'] == 'A'))
print('A by category', Counter(r['category'] for r in rows if r['tier'] == 'A').most_common())

data = []
for r in rows:
    thumbs = [f"../cache/contact/thumbs/{r['id']}.jpg"] if r['kind'] == 'P' else [f"../cache/contact/thumbs/{r['id']}{k}.jpg" for k in 'abc']
    data.append(dict(id=r['id'], file=r['file'], day=r['day'], t=(r['ts'][8:10] + ':' + r['ts'][10:12]) if r['ts'] else '',
                     kind=r['kind'], dur=r['dur'], desc=r['desc'], cat=r['category'], q=r['quality'], a=r['aesthetic'],
                     vf=r['vertical_fit'], tier=r['tier'] or '?', pick=r['pick'], dup=r['dup_of'], note=r['note'], thumbs=thumbs))

page = """<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title><style>
:root{--bg:#141414;--fg:#e8e8e8;--mut:#9a9a9a;--card:#1f1f1f;--A:#4caf7a;--B:#c9a43a;--C:#7a3b3b;--keep:#4c8dff}
body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,"Microsoft JhengHei",sans-serif}
header{position:sticky;top:0;background:#141414ee;padding:10px 16px;border-bottom:1px solid #333;z-index:2;display:flex;flex-wrap:wrap;gap:8px;align-items:center}
button{background:#2a2a2a;color:var(--fg);border:1px solid #444;border-radius:6px;padding:5px 10px;cursor:pointer}
button.on{border-color:var(--keep);color:#fff}
h2{margin:22px 16px 8px;font-size:16px;color:var(--mut)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px;padding:0 16px}
.card{background:var(--card);border-radius:8px;overflow:hidden;border:2px solid transparent;cursor:pointer}
.card.keep{border-color:var(--keep)} .card.drop{opacity:.35}
.th{display:flex;background:#000;height:180px}.th img{flex:1;min-width:0;object-fit:contain;height:100%}
.meta{padding:6px 8px;font-size:12px}.id{font-weight:700}.tag{display:inline-block;padding:0 6px;border-radius:4px;margin-left:4px;font-size:11px;color:#111}
.tA{background:var(--A)}.tB{background:var(--B)}.tC{background:var(--C);color:#eee}.t\\?{background:#666}
.mut{color:var(--mut)}#count{margin-left:auto;color:var(--mut)}
</style></head><body><header>
<b>__TITLE__</b>
<button data-f="A" class="on">A</button><button data-f="B" class="on">B</button><button data-f="T" class="on">C 技術</button><button data-f="C">C 其他</button>
<button data-f="P" class="on">照片</button><button data-f="V" class="on">影片</button>
<button id="exp">匯出勾選清單</button><span id="count"></span></header>
<div id="root"></div>
<script>
const DATA=__DATA__;
const show={A:true,B:true,C:false,T:true,P:true,V:true};
let mark={};try{mark=JSON.parse(localStorage.getItem('__KEY__-mark')||'{}')}catch(e){}
function save(){try{localStorage.setItem('__KEY__-mark',JSON.stringify(mark))}catch(e){}}
function esc(s){return (s||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
function render(){const root=document.getElementById('root');root.innerHTML='';let day='',grid,n=0,k=0;
for(const d of DATA){if(!show[d.kind])continue;const t=d.pick==='keep_tech'?'T':(d.tier==='?'?'C':d.tier);if(!show[t])continue;
 if(d.day!==day){day=d.day;const h=document.createElement('h2');h.textContent=day==='nodate'?'無日期':day.slice(0,4)+'-'+day.slice(4,6)+'-'+day.slice(6);root.appendChild(h);grid=document.createElement('div');grid.className='grid';root.appendChild(grid)}
 const c=document.createElement('div');const m=mark[d.id];c.className='card'+(m==='keep'?' keep':m==='drop'?' drop':'');n++;if(m==='keep'||(!m&&d.pick!=='drop'))k++;
 c.innerHTML='<div class="th">'+d.thumbs.map(s=>'<img loading="lazy" src="'+s+'">').join('')+'</div><div class="meta"><span class="id">'+d.id+'</span><span class="tag t'+esc(d.tier)+'">'+esc(d.tier)+'</span> <span class="mut">'+esc(d.t)+(d.kind==='V'?' · '+Math.round(+d.dur)+'s':'')+' · 品質'+esc(d.q)+' 美感'+esc(d.a)+'</span><br>'+esc(d.desc)+(d.note?'<br><span class="mut">'+esc(d.note)+'</span>':'')+(d.dup?'<br><span class="mut">近似：'+esc(d.dup)+'</span>':'')+'</div>';
 c.title=d.file+'\\n點一下：保留 → 不要 → 還原';c.onclick=()=>{mark[d.id]=!mark[d.id]?'keep':mark[d.id]==='keep'?'drop':undefined;if(!mark[d.id])delete mark[d.id];save();render()};grid.appendChild(c)}
document.getElementById('count').textContent='顯示 '+n+' 項；預設保留＋勾選'+DATA.filter(d=>mark[d.id]==='keep'||(!mark[d.id]&&d.pick!=='drop')).length+' 項';}
document.querySelectorAll('button[data-f]').forEach(b=>b.onclick=()=>{show[b.dataset.f]=!show[b.dataset.f];b.classList.toggle('on');render()});
document.getElementById('exp').onclick=()=>{const rows=[['id','file','tier','decision']];for(const d of DATA){const m=mark[d.id];const dec=m||(d.pick!=='drop'?'default_'+d.pick:'');if(dec)rows.push([d.id,d.file,d.tier,dec])}
 const blob=new Blob(['\\ufeff'+rows.map(r=>r.join(',')).join('\\n')],{type:'text/csv'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='__KEY__-picks.csv';a.click()};
render();
</script></body></html>"""
os.makedirs(R + '/previews', exist_ok=True)
open(R + '/previews/selection.html', 'w', encoding='utf-8').write(page.replace('__TITLE__', html.escape(TITLE)).replace('__KEY__', KEY).replace('__DATA__', json.dumps(data, ensure_ascii=False)))
print('wrote', R + '/previews/selection.html')

"""Build the GitHub Pages demo with optional live inference and exact replay."""
from pathlib import Path
import json, shutil
from viewer import application, archived
from dataset import BASE
out=Path('docs')
out.mkdir(exist_ok=True)
def write(name,s):
    (out/name).write_text(s,encoding='utf8')
def read(name):
    return Path(name).read_text(encoding='utf8')
for name in ['site.css','app.css','mark.svg','figure.json','offsets.json']:
    write(name,read('assets/'+name).replace('/assets/','./'))
for pattern in ['*.woff2','*LICENSE*']:
    for file in Path('assets').glob(pattern):shutil.copyfile(file,out/file.name)
for split in ['test','dev']:
    path=Path('results')/(split+'3')
    r=json.loads(read(path/'report.json'))
    r['ablation']=json.loads(read(path/'ablation.json'))
    write(split+'-report.json',json.dumps(r))
    shutil.copyfile(path/'trace.json.gz',out/(split+'.gz'))
    shutil.copyfile(path/'ledger.csv',out/(split+'.csv'))
html=application().decode().replace('/assets/','./')
html=html.replace('<a href="/live">Study desk</a>','<a href="/live">Study desk</a><a href="/film">Video</a>').replace('href="/live">Explore one trial ↗','href="/film">Watch demo · 1:58 ↗').replace('Compare studies <span>','Try the demo <span>')
html=html.replace('href="/#method">HydraDB &nbsp;/&nbsp; Prove It','href="https://github.com/ANSHUL-REAL/TrialTrace">GitHub &nbsp; ↗')
html=html.replace('Clinical research &nbsp; / &nbsp; Evidence review','Interactive demo &nbsp; / &nbsp; Public trials')

html=html.replace('<div id="desk" hidden>','''<main class="wide" id="film" hidden>
<section style="padding:22px 0;text-align:center">
<video style="display:block;width:min(100%,1320px);max-height:75vh;background:#092623;margin:0 auto 18px" controls playsinline preload="metadata" poster="cover.jpg" src="demo.mp4"></video>
<a href="demo.mp4" download>Download film ↓</a> &nbsp; / &nbsp; <a href="demo.srt" download>Captions ↓</a> &nbsp; / &nbsp; <a href="/workspace">Compare three trials →</a> &nbsp; / &nbsp; <a href="/live">Test graph vs vector →</a>
</section></main><div id="desk" hidden>
''')
html=html.replace('href="/live"','href="#/live"').replace('Review a report','Explore review')
html=html.replace('href="/benchmark"','href="#/benchmark"').replace('href="/workspace"','href="#/workspace"').replace('href="/review"','href="#/review"').replace('href="/atlas"','href="#/atlas"').replace('href="/film"','href="#/film"').replace('href="/"','href="#/"')
html=html.replace('<html lang','<html data-hosted lang')
html=html.replace('<button id="upload"','<button style="display:none" id="upload"').replace('<button id="add"','<button style="display:none" id="add"')
html=html.replace('Public papers only. Up to 8 per comparison. This browser saves projects. The local server processes selected texts and stores graph links.',
    'Questions go to the demo server when online. Use public information only. Notes stay in this browser. When offline, the film examples use recorded results.')
html=html.replace('Explore how three trials describe lidocaine. Follow the graph from a term to the passages that mention it, then decide whether the studies can be compared.', 'Load the question, extract the fields and compare the studies. Follow the pain link to check the highlighted passages, flag a finding and export your review.')
html=html.replace('Research workspace','01 &nbsp; / &nbsp; Three trials').replace('Explore sample collection →','Load the film question →')
html=html.replace('Check the group order before running.','Check the fields, then compare all three trials.')
html=html.replace('Research use only · Local inference','Public demo · No personal data · Recorded fallback')
html=html.replace('Both methods use the same report and the same local model.','Compare disease control on the same paper and model. Public questions only.')
html=html.replace('</head>','<style>@media(min-width:1041px){#top nav{gap:clamp(12px,1.7vw,32px)}}</style></head>')
write('index.html',html)
write('data.js',"""const base='"""+BASE+"""'
const memo=new Map()
export async function data(path){
 if(memo.has(path))return memo.get(path)
 const url=new URL(path,location.origin),split=url.searchParams.get('run')==='test'?'test':'dev'
 let value
 if(path.startsWith('/paper/')){
  const id=path.slice(7)
  if(!/^\\d+$/.test(id))throw Error('Invalid paper')
  const file=id==='2206488'?'abstracts/PMC2206488.abst':'txt_files/PMC'+id+'.txt'
  const res=await fetch(base+file)
  if(!res.ok)throw Error('Paper unavailable')
  value=(await res.text()).replace(/\\r\\n?/g,'\\n')
 }else if(path.startsWith('/all?')){
  const res=await fetch(split+'.gz')
  const buffer=await res.arrayBuffer()
  const stream=new Blob([buffer]).stream()
  value=await new Response(new Uint8Array(buffer)[0]===31?stream.pipeThrough(new DecompressionStream('gzip')):stream).json()
 }else if(path.startsWith('/case/')){
  const row=(await data('/all?run='+split))[Number(url.pathname.split('/')[2])]
  value={...row,source:await data('/paper/'+row.query.PMCID)}
 }else if(path.startsWith('/cases')){
  const rows=await data('/all?run='+split)
  value={cases:rows.map((r,id)=>({id,q:r.query,gold:r.gold,arms:r.arms})),report:await data('/report?run='+split)}
 }else if(path.startsWith('/report'))value=await (await fetch(split+'-report.json')).json()
 else if(path==='/progress')value={done:1224,total:1224}
 else value=await (await fetch(path.replace('/assets/','./'))).json()
 if(!path.startsWith('/case/'))memo.set(path,value)
 return value
}
""")
s=read('assets/app.js').replace("'/live':'desk'","'/live':'desk','/film':'film'")
s=s.replace("const url=new URL(location.href)","const url=new URL(location.hash.slice(1)||'/',location.origin)").replace('const view=routes[url.pathname]',"""const view=routes[url.pathname]||'intro'
 if(view!=='film')$('film').querySelector('video').pause()""").replace('if(a.pathname===url.pathname)','if(a.hash.slice(1)===url.pathname)')
s=s[:s.index("document.addEventListener('click'")]+"""window.addEventListener('hashchange',show)
show().catch(console.error)
"""+s[s.index('const quotes='):]
s=s.replace("'/report?run=test'","'test-report.json'")
write('app.js',s)
s=read('assets/library.js')
s=s[:s.index('const get=')]+"""const get=path=>data(path+'?run='+$('split').value)
"""+s[s.index('function classify'):]
s=s.replace('let r=await get(\'/case/\'+id);',"""let r
 try{r=await get('/case/'+id)}catch{if(v===version)$('detail').textContent='The original paper is unavailable. Check your network and try again.';return}
 """)
s=s.replace('href="/ledger?run=\'+$(\'split\').value+\'"','href="\'+$(\'split\').value+\'.csv"')
s=s.replace("new URLSearchParams(location.search)","new URLSearchParams(location.hash.split('?')[1]||'')")
s=s.replace("const url=new URL(location.href);url.searchParams.set('run',$('split').value);url.searchParams.delete('prompt');history.replaceState(null,'',url);","")
write('library.js',"import {data} from './data.js'\n"+s)
s=read('assets/home.js').replace('const get=async path=>(await fetch(path)).json()','const get=data')
write('home.js',"import {data} from './data.js'\n"+s)
write('atlas.js',read('assets/atlas.js'))
write('showcase.js',read('assets/showcase.js'))
for page in ['research','desk']:
    s=read('assets/'+page+'.js')
    s=s.replace('Opening local research services…','Comparing retrieval methods…')
    s=s.replace('href="/review?run=test#benchmark','href="#/benchmark').replace('href="/review?', 'href="#/review?')
    write(page+'.js',"import {request as fetch} from './showcase.js'\n"+s)

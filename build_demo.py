"""Build the read-only GitHub Pages experience from audited snapshots."""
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
html=html.replace('<a href="/live">Study desk</a>','<a href="/film">Video</a>').replace('href="/live">Explore one trial ↗','href="/film">Watch demo · 1:58 ↗').replace('Compare studies <span>','Explore review <span>')
html=html.replace('href="/#method">HydraDB &nbsp;/&nbsp; Prove It','href="https://github.com/ANSHUL-REAL/TrialTrace">GitHub &nbsp; ↗')
html=html.replace('Clinical research &nbsp; / &nbsp; Evidence review','Interactive demo &nbsp; / &nbsp; Saved results')
html=html.replace('href="/workspace">Workspace','href="/workspace">Sample review')
html=html.replace('<div id="desk" hidden>'+html.split('<div id="desk" hidden>')[1].split('<div id="library" hidden>')[0],'''<main class="wide" id="film" hidden>
<section style="padding:22px 0;text-align:center">
<video style="display:block;width:min(100%,1320px);max-height:75vh;background:#092623;margin:0 auto 18px" controls playsinline preload="metadata" poster="cover.jpg" src="demo.mp4"></video>
<a href="demo.mp4" download>Download film ↓</a> &nbsp; / &nbsp; <a href="demo.srt" download>Captions ↓</a> &nbsp; / &nbsp; <a href="/workspace">Explore the sample review →</a>
</section></main>
''')
html=html.replace('href="/live"','href="/workspace"').replace('Review a report','Explore review')
html=html.replace('href="/benchmark"','href="#/benchmark"').replace('href="/workspace"','href="#/workspace"').replace('href="/review"','href="#/review"').replace('href="/atlas"','href="#/atlas"').replace('href="/film"','href="#/film"').replace('href="/"','href="#/"')
html=html.replace('<div class="heading"><div><small>Research workspace</small><h1>Compare studies</h1></div>', '''<div class="heading"><div><small>Three public trials / Saved model output</small><h1>Compare studies</h1>
<p>Explore the recorded comparison. Select a shared term, inspect passages, add review notes and export your report. Edits stay in this tab.</p>
<a href="https://github.com/ANSHUL-REAL/TrialTrace#run-trialtrace">Run the full app for uploads and new questions ↗</a></div>''')
html=html.replace('<div class="surface research">','''<div class="surface research"><style>.research .heading .tools,.research aside>button,.research aside>p,.research aside .bar,.research #parse,.research .query>.bar,.research #intro,.research #saved{display:none!important}.research .query{padding:20px}.research #fields{margin-bottom:0}.research #question{resize:none}.research .source{cursor:default}</style>''')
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
s=read('assets/app.js').replace("'/live':'desk'","'/film':'film'").replace(" desk:()=>import('./desk.js'),","")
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
s=read('assets/research.js')
s=s[:s.index(' function save()')]+' function save(){}\n'+s[s.index(' function context('):]
s=s[:s.index(" $('fields').innerHTML")]+"""
 $('close').onclick=()=>$('reader').close()
 $('intro').hidden=true
 $('status').textContent='Loading three published papers…'
 try{
 const r=await data('review.json')
 const papers=await Promise.all(r.sources.map(async p=>{
  const text=await data('/paper/'+p.pmc)
  if(await digest(text)!==p.id)throw Error('Source mismatch')
  return {...p,text}
 }))
 project={papers,name:'Sample review'}
 $('papers').innerHTML=papers.map(p=>'<div class="source"><div><b>PMC'+p.pmc+'</b>'+esc(p.title)+'</div></div>').join('')
 $('question').value=r.question;$('question').readOnly=true
 $('fields').innerHTML=fields.map(f=>'<label>'+f+'<input readonly value="'+esc(r.fields[f])+'"></label>').join('')
 for(const row of r.rows){
  const p=papers.find(p=>p.id===row.digest)
  for(const d of row.docs)d.text=Array.from(p.text).slice(d.start,d.end).join('')
 }
 $('status').textContent='Saved comparison · open any passage to check the original text.'
 display(r)
 }catch(error){
 $('status').textContent='Could not load the pinned source papers. Check network access to raw.githubusercontent.com or watch the demo.'
 console.error(error)
 }
}
"""
s=s.replace("  result.scrollIntoView({block:'start'})","")
write('research.js',"import {data} from './data.js'\n"+s)

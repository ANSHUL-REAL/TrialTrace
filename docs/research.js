import {request as fetch} from './showcase.js'
const fields=['Intervention','Comparator','Outcome']
const choices=['Unreviewed','Supported','Exclude','Needs checking']
const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const uid=()=>crypto.randomUUID()
const empty=name=>({id:uid(),name,papers:[],reports:[],question:'',fields:{}})
const ref=(p,i)=>p.pmc?'PMC'+p.pmc:'S'+(i+1)
const fmt=iso=>new Date(iso).toLocaleString()
const caveat='These are model predictions. Check the population, dose, route, time point, comparator and outcome definition in each source. Opposite predictions are a review flag, not proof of a contradiction. No pooled effect is inferred.'
async function database(){
 return new Promise((ok,fail)=>{
  const req=indexedDB.open('TrialTrace-reviews',1)
  req.onupgradeneeded=()=>req.result.createObjectStore('projects',{keyPath:'id'})
  req.onsuccess=()=>ok(req.result)
  req.onerror=()=>fail(req.error)
 })
}
async function post(path,body,file=false){
 const res=await fetch(path,{method:'POST',headers:{'Content-Type':file?'application/pdf':'application/json'},body:file?body:JSON.stringify(body)})
 if(!res.ok)throw Error('Could not process the request. Check the file size and local server.')
 const data=await res.json()
 if(data.error)throw Error(data.error)
 return data
}
async function digest(text){
 const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text))
 return Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('')
}
function download(name,content,type){
 const url=URL.createObjectURL(new Blob([content],{type})),a=document.createElement('a')
 a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000)
}
function reportHTML(report,docs,name){
 return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TrialTrace · '+esc(name)+'</title><style>body{max-width:850px;margin:5vh auto;padding:0 5%;font:16px/1.55 system-ui;color:#20382f;overflow-wrap:anywhere}h1,h2{font-family:Georgia}h1{font-size:36px}section{border-top:1px solid #668376;padding:20px 0;margin-top:24px}blockquote{white-space:pre-wrap;font:17px/1.5 Georgia;margin:10px 0 20px;border-left:2px solid #668376;padding-left:15px}small{display:block}h2,h3,small{break-after:avoid}blockquote{break-inside:avoid}@media print{button{display:none}}</style><button onclick="window.print()">Print / Save PDF</button><p>TRIALTRACE · RESEARCH REVIEW · '+esc(fmt(report.date))+'</p><h1>'+esc(name)+'</h1><p>'+esc(report.question)+'</p><h2>'+esc(report.summary)+'</h2><p>'+esc(caveat)+'</p><p>'+fields.map(k=>k+' · '+esc(report.fields[k])).join('<br>')+'</p><p>Shared terms · '+esc(report.paths.map(b=>b.term).join(', ')||'None')+'</p>'+
 report.rows.map((row,i)=>{
  const paper=docs[i]
  return '<section><small>'+esc(ref(paper,i))+' · '+esc(row.review)+'</small><h2>'+esc(paper.title)+'</h2>'+
   (paper.pmc?'<a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC'+encodeURIComponent(paper.pmc)+'/">Open original article</a>':'')+
   '<h3>'+esc(row.label)+'</h3><p>'+esc([...row.missing,...(row.cautions||[])].join(' '))+'</p><p>Reviewer notes · '+esc(row.notes||'None')+'</p>'+
   row.docs.map(d=>'<small>'+esc(d.section)+' · P'+d.index+' · characters ['+d.start+', '+d.end+') · '+esc(d.path.join(' / '))+'</small><blockquote>'+esc(d.text)+'</blockquote>').join('')+
   '<small>Text SHA-256 · '+esc(row.digest)+'</small></section>'
 }).join('')+'<footer>SelfGraph / HydraDB / '+esc(report.model)+' · '+(report.mode?esc(report.mode)+' · ':'')+report.seconds.toFixed(2)+' s for paper comparison · $0 API fees · Research use only</footer></html>'
}

export async function mount(root){
 const $=id=>root.getElementById(id)
 let db,projects=[],project,current=null,busy=false
 const status=(message,err=false)=>{$('status').className=err?'error':'';$('status').textContent=message}
 function save(){
  if(!db)return
  const tx=db.transaction('projects','readwrite')
  tx.objectStore('projects').put(project)
  tx.onabort=()=>status('Browser storage is full. Export your report before leaving.',true)
 }
 function lock(on){
  busy=on
  root.querySelectorAll('button,input,select,textarea').forEach(b=>b.disabled=on)
 }
 async function task(message,fn){
  if(busy)return
  lock(true);status(message)
  try{await fn()}catch(e){status(e.message,true)}finally{lock(false)}
 }
 function sidebar(){
  $('count').textContent=project.papers.filter(p=>p.use).length+' of '+project.papers.length+' papers'
  $('all').textContent=project.papers.length&&project.papers.every(p=>p.use)?'Clear selection':'Select all'
  $('papers').innerHTML=project.papers.map((p,i)=>'<label class="source"><input type="checkbox" data-paper="'+i+'" '+(p.use?'checked':'')+'><div><b>'+esc(ref(p,i))+'</b><span title="'+esc(p.title)+'">'+esc(p.title)+'</span></div></label>').join('')
  $('saved').innerHTML=project.reports.map((r,i)=>'<button class="history" data-report="'+i+'"><small>'+esc(fmt(r.date))+'</small>'+esc(r.fields.Outcome)+' · '+r.rows.length+' papers</button>').join('')||'<p>Completed comparisons appear here.</p>'
 }
 function clear(){
  current=null
  $('result').hidden=true
  $('intro').hidden=project.papers.length>0
 }
 function showProject(p){
  project=p;clear();sidebar()
  $('projects').innerHTML=projects.map(x=>'<option value="'+x.id+'">'+esc(x.name)+'</option>').join('')
  $('projects').value=p.id
  $('question').value=p.question
  fields.forEach(f=>$(f).value=p.fields[f]||'')
  status(db?'':'Private session. Browser storage unavailable. Export reports before leaving.',!db)
  try{localStorage.setItem('trialtrace-active',p.id)}catch{}
 }
 function update(){
  project.question=$('question').value.trim()
  project.fields=Object.fromEntries(fields.map(f=>[f,$(f).value.trim()]))
  save()
 }
 async function add(items){
  const next=[]
  for(const item of items){
   const text=item.text.replace(/\r\n?/g,'\n')
   const len=Array.from(text).length
   if(len<200||len>100000||text.includes('\0'))throw Error('Each document needs 200–100,000 readable characters.')
   const id=await digest(text)
   if([...project.papers,...next].some(p=>p.id===id))continue
   const title=item.name||text.replace(/^TITLE:\s*/,'').split('\n')[0].slice(0,260)
   next.push({title,id,text,pmc:item.pmc,use:true})
  }
  project.papers.push(...next)
  clear();save();sidebar()
  status(next.length+' added · '+(items.length-next.length)+' duplicate files skipped.')
 }
 function example(){
  task('Loading three public trial reports…',async()=>{
   const data=await (await fetch('/collection')).json()
   await add(data)
   project.papers.forEach(p=>p.use=!!p.pmc)
   $('question').value='Did lidocaine reduce pain compared with placebo?'
   fields.forEach((f,i)=>$(f).value=['lidocaine','placebo','pain'][i])
   update();sidebar();status('Three studies selected. Check the fields, then compare.')
  })
 }
 function context(paper,d){
  const chars=Array.from(paper.text)
  $('ref').textContent=d.section+' · P'+d.index+' · '+d.start+'–'+d.end
  $('title').textContent=paper.title
  const mark=document.createElement('mark')
  mark.textContent=chars.slice(d.start,d.end).join('')
  $('context').replaceChildren(chars.slice(0,d.start).join(''),mark,chars.slice(d.end).join(''))
  $('reader').showModal()
  mark.scrollIntoView({block:'center'})
 }
 function display(report){
  current=report
  const docs=report.rows.map(r=>project.papers.find(p=>p.id===r.digest))
  const result=$('result')
  $('intro').hidden=true;result.hidden=false
  const name=i=>esc(ref(docs[i],i))
  result.innerHTML='<div class="summary"><small>02 &nbsp; / &nbsp; Review · '+esc(fmt(report.date))+'</small><h2>'+esc(report.summary)+'</h2><b>'+esc(report.fields.Outcome)+' · '+esc(report.fields.Intervention)+' vs '+esc(report.fields.Comparator)+'</b><p>'+esc(caveat)+'</p><div class="tools"><button id="html">Export report ↗</button><button id="json">Download JSON ↓</button><span>'+(report.mode?esc(report.mode)+' · ':'')+report.seconds.toFixed(2)+' s · $0 API</span></div></div>'+
   '<h3>Shared terms in HydraDB</h3><div class="paths">'+(report.paths.map((b,i)=>'<button data-path="'+i+'">'+esc(b.term)+' · '+Object.keys(b.papers).length+' studies</button>').join('')||'No shared question terms found.')+'</div><div id="bridge"></div>'+
   '<div class="matrix"><table><thead><tr><th>Study</th><th>Model prediction</th><th>Review</th></tr></thead><tbody>'+report.rows.map((r,i)=>'<tr><td><button data-row="'+i+'">'+name(i)+' · '+esc(docs[i].title)+'</button></td><td>'+esc(r.label)+'</td><td id="decision'+i+'">'+esc(r.review)+'</td></tr>').join('')+'</tbody></table></div>'+
   report.rows.map((r,i)=>'<article class="entry" id="row'+i+'"><div class="bar"><small>'+name(i)+'</small>'+(docs[i].pmc?'<a target="_blank" rel="noopener" href="https://pmc.ncbi.nlm.nih.gov/articles/PMC'+encodeURIComponent(docs[i].pmc)+'/">Original paper ↗</a>':'')+'</div><h3>'+esc(docs[i].title)+'</h3><b>'+esc(r.label)+'</b>'+(r.missing.length?'<p class="warning">Missing support · '+esc(r.missing.join(', '))+'</p>':'')+'<div id="cite'+i+'"></div><div class="bar"><div class="ranks">'+r.docs.map((d,j)=>'<button data-i="'+i+'" data-j="'+j+'">P'+d.index+'</button>').join('')+'</div><button data-read="'+i+'">Read in context ↗</button></div><div class="bar review"><span>Reviewer decision</span><select aria-label="Decision for '+name(i)+'" data-review="'+i+'">'+choices.map(c=>'<option '+(c===r.review?'selected':'')+'>'+c+'</option>').join('')+'</select></div><textarea rows="2" aria-label="Notes for '+name(i)+'" data-note="'+i+'" placeholder="Record population, time point or reason for exclusion…">'+esc(r.notes)+'</textarea></article>').join('')
  if(report.mode)result.insertAdjacentHTML('beforeend','<p><a href="#/live">Next · Compare graph and vector on disease control →</a></p>')
  const ranks=docs.map(()=>0)
  function cite(i,j){
   ranks[i]=j
   const d=report.rows[i].docs[j]
   $('cite'+i).innerHTML='<blockquote>'+esc(d.text)+'</blockquote><p>'+esc(d.path.join(' · '))+' · ['+d.start+', '+d.end+')</p>'
   result.querySelectorAll('[data-i="'+i+'"]').forEach(b=>b.classList.toggle('active',+b.dataset.j===j))
  }
  function path(i){
   const b=report.paths[i]
   const links=docs.map((p,k)=>{
    const ids=b.papers[p.id]||[]
    const j=report.rows[k].docs.findIndex(d=>ids.includes(d.index))
    if(!ids.length)return ''
    const label=name(k)+'<i></i>'+ids.length+' passages'
    if(!report.refs)return '<button data-row="'+k+'" data-rank="'+j+'">'+label+'</button>'
    return '<details><summary>'+label+'</summary>'+ids.map(id=>'<button data-paper-index="'+k+'" data-passage="'+id+'">P'+id+'</button>').join('')+'</details>'
   }).join('')
   $('bridge').innerHTML='<div class="bridge"><b>'+esc(b.term)+' · select a study to trace its passages</b>'+links+'</div>'
   result.querySelectorAll('[data-path]').forEach(el=>el.classList.toggle('active',+el.dataset.path===i))
  }
  report.rows.forEach((r,i)=>{
   cite(i,0)
   for(const text of r.cautions||[]){
    const flag=document.createElement('div')
    flag.className='flag';flag.textContent=text
    $('cite'+i).before(flag)
   }
  })
  if(report.paths.length)path(0)
  result.onclick=e=>{
   const b=e.target.closest('button');if(!b||busy)return
   const d=b.dataset
   if(d.passage!==undefined){
    const p=docs[d.paperIndex]
    context(p,{index:d.passage,...report.refs[p.id][d.passage]})
   }
   if(d.path!==undefined)path(+d.path)
   if(d.i!==undefined)cite(+d.i,+d.j)
   if(d.read!==undefined)context(docs[d.read],report.rows[d.read].docs[ranks[d.read]])
   if(d.row!==undefined){
    if(+d.rank>=0)cite(+d.row,+d.rank)
    $('row'+d.row).scrollIntoView({block:'start'})
   }
   const base='TrialTrace-'+report.date.slice(0,10)
   if(b.id==='html')download(base+'.html',reportHTML(report,docs,project.name),'text/html;charset=utf-8')
   if(b.id==='json')download(base+'.json',JSON.stringify({...report,project:project.name,sources:docs.map(({title,id,pmc})=>({title,id,pmc})),caveat},null,2),'application/json')
  }
  result.oninput=e=>{
   const {review,note}=e.target.dataset
   if(review!==undefined)$('decision'+review).textContent=report.rows[review].review=e.target.value
   if(note!==undefined)report.rows[note].notes=e.target.value
   save()
  }
  result.scrollIntoView({block:'start'})
 }
 $('fields').innerHTML=fields.map(f=>'<label>'+f+'<input id="'+f+'" maxlength="180"></label>').join('')
 $('fields').oninput=()=>{clear();update()}
 $('question').oninput=()=>{clear();fields.forEach(k=>$(k).value='');update()}
 $('projects').onchange=()=>showProject(projects.find(p=>p.id===$('projects').value))
 $('new').onclick=()=>{$('name').value='';$('create').showModal()}
 $('cancel').onclick=()=>$('create').close()
 $('projectForm').onsubmit=e=>{
  e.preventDefault()
  if(!$('name').value.trim())return
  const p=empty($('name').value.trim());projects.push(p);showProject(p);save();$('create').close()
 }
 $('close').onclick=()=>$('reader').close()
 $('papers').onchange=e=>{project.papers[e.target.dataset.paper].use=e.target.checked;clear();sidebar();save()}
 $('all').onclick=()=>{const on=!project.papers.every(p=>p.use);project.papers.forEach(p=>p.use=on);clear();sidebar();save()}
 $('saved').onclick=e=>{
  const b=e.target.closest('[data-report]');if(!b)return
  const r=project.reports[b.dataset.report]
  project.papers.forEach(p=>p.use=r.rows.some(row=>row.digest===p.id))
  fields.forEach(k=>$(k).value=r.fields[k]);$('question').value=r.question
  update();sidebar();display(r);status('Saved report · no new model call.')
 }
 $('start').onclick=$('example').onclick=example
 $('add').onclick=()=>$('files').click()
 $('files').onchange=()=>task('Reading files…',async()=>{
  const files=Array.from($('files').files);$('files').value=''
  if(files.length>8)throw Error('Add up to eight files at a time.')
  const items=[]
  for(const f of files){
   if(f.size>12000000)throw Error('Each file must be under 12 MB.')
   const text=/\.pdf$/i.test(f.name)?(await post('/pdf',f,true)).text:await f.text()
   items.push({name:f.name,text})
  }
  await add(items)
 })
 $('parse').onclick=()=>task('Qwen3 is reading your question…',async()=>{
  if(!project.question)throw Error('Enter a question or fill in the three fields manually.')
  const r=await post('/research',{action:'parse',question:project.question})
  fields.forEach(f=>$(f).value=r.fields[f])
  clear();update();status((r.mode?r.mode+' · ':'')+'Verify the extracted comparison. Correct any missing or inferred details.')
 })
 $('compare').onclick=()=>task('Linking terms in HydraDB and reading each paper with Qwen3…',async()=>{
  update()
  const papers=project.papers.filter(p=>p.use)
  if(!papers.length||papers.length>8)throw Error('Select one to eight papers.')
  if(fields.some(f=>!project.fields[f]))throw Error('Extract or enter the intervention, comparator and outcome.')
  const inputs=document.documentElement.hasAttribute('data-hosted')?{ids:papers.map(p=>p.pmc)}:{texts:papers.map(p=>p.text)}
  const report=await post('/research',{fields:project.fields,...inputs})
  report.date=report.date||new Date().toISOString();report.question=project.question
  report.rows.forEach((r,i)=>{
   if(r.digest!==papers[i].id)throw Error('Source digest mismatch.')
   r.notes='';r.review=choices[0]
  })
  project.reports.unshift(report);save();sidebar();display(report)
  status(db?'Saved in this browser. Export an HTML report to print or save as PDF.':'Export this temporary report before leaving.')
 })
 lock(true)
 try{
  db=await database()
  projects=await new Promise((ok,fail)=>{
   const req=db.transaction('projects').objectStore('projects').getAll()
   req.onsuccess=()=>ok(req.result);req.onerror=()=>fail(req.error)
  })
 }catch{db=null}
 if(!projects.length)projects.push(empty('My review'))
 let active
 try{active=localStorage.getItem('trialtrace-active')}catch{}
 showProject(projects.find(p=>p.id===active)||projects[0])
 save();lock(false)
}

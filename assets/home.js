import {atlas} from './atlas.js'
export function mount(root){
const $=id=>root.getElementById(id)
const get=async path=>(await fetch(path)).json()
let completed=false
async function update(){
 if(completed)return
 const {done,total}=await get('/progress')
 $('run').textContent='Official test · '+done.toLocaleString('en-US')+' / '+total.toLocaleString('en-US')+' scored'
 const split=done===total?'test':'dev'
 const m=await get('/report?run='+split)
 if(!m.graph)return
 const pct=n=>+(100*n).toFixed(2)+'%'
 $('sample').textContent=(m.complete?'Official test':'Validation sample')+' · '+m.pairs.toLocaleString('en-US')+' questions'
 $('accuracy').textContent=pct(m.graph.accuracy)
 $('hit').textContent=pct(m.graph.evidence_hit_at_3)
 $('time').textContent=m.graph.mean_seconds.toFixed(2)+' s'
 $('base').textContent='vs '+pct(m.vector.accuracy)+' for vector RAG'
 $('baseHit').textContent='vs '+pct(m.vector.evidence_hit_at_3)+' for vector RAG'
 $('control').textContent='The section-aware control scored '+pct(m.flat.accuracy)+' accuracy without graph expansion. Evidence hit rate counts any overlap with expert-marked text in the top three passages.'
 completed=m.complete
 if(completed)$('run').textContent=m.papers+' papers · '+m.model
 if(completed)root.querySelectorAll('a[href="/review#benchmark"]').forEach(a=>a.href='/review?run=test#benchmark')
}
update();setInterval(update,30000)
function draw(data){
 const graphInk='#606060',emphasis='#101010',ink='#161616'
 const docs=data['paper:PMC4815882'],anchors=Object.entries(data).filter(([k])=>!k.startsWith('paper'))
 const xy=(i,r)=>[310+Math.cos((i-36)*Math.PI/32-.78)*r,250+Math.sin((i-36)*Math.PI/32-.78)*r]
 const path=(p,stroke,width=1,extra='')=>'<path fill="none" stroke="'+stroke+'" stroke-width="'+width+'" d="'+p+'" '+extra+'/>'
 const circ=(p,r,c,more='')=>'<circle cx="'+p[0]+'" cy="'+p[1]+'" r="'+r+'" fill="'+c+'" '+more+'/>'
 const txt=(x,y,s,c=ink,cls='')=>'<text x="'+x+'" y="'+y+'" fill="'+c+'" class="'+cls+'">'+s+'</text>'
 let rings='',lines='',points='',labels=''
 for(let r of [55,113,163,205,225])rings+=circ([310,250],r,'none','stroke="#cdcdcd" stroke-dasharray="'+(r===205?'0':'2 4')+'"')
 for(let i=0;i<256;i++)rings+=path('M'+xy(i/4,227)+'L'+xy(i/4,i%16===0?239:i%4===0?234:230),i%16===0?ink:'#acacac',i%4===0?1:.6)
 for(let x of [20,600])for(let y of [19,485])rings+=path('M'+(x-5)+' '+y+'h10m-5 -5v10','#a0a0a0')
 let positions=anchors.map(([key,links],j)=>{
   const p=xy((j*24.446)%64,Math.sqrt((j+.5)/anchors.length)*188)
   if(key==='entity:dcr')return [368,209]
   if(key==='section:BODY.RESULTS.EFFICACY')return [267,301]
   return p
 })
 anchors.forEach(([key,links],i)=>{
   const p=positions[i]
   for(const id of links){
     const from=xy(id,205)
     lines+=path('M'+from+'Q'+[(p[0]+from[0]+310)/3,(p[1]+from[1]+250)/3]+' '+p,graphInk,links.length>2?1.05:.8,'opacity="'+(links.length>2?.39:.23)+'" class="thread p'+id+'"')
   }
   points+=circ(p,Math.min(7,1.2+links.length*.82),key.startsWith('section')?'#292929':graphInk)
 })
 for(const id of docs){
   const p=xy(id,205),n=anchors.filter(([k,s])=>s.includes(id)).length
   points+=circ(p,Math.min(7,2+n*.52),graphInk,'data-id="'+id+'" class="point" stroke="#fafafa" stroke-width="1"')
 }
 const hot=[xy(36,205),[368,209],[267,301]]
 labels+=path('M'+hot[0]+'L'+hot[1]+'L'+xy(37,205)+'L'+hot[2]+'L'+hot[0],emphasis,2.3)
 labels+=path('M'+hot[0]+'l44 -44h74M368 209l-47 -47H106M267 301l-79 79H60',ink,1)
 for(const point of [...hot,xy(37,205)]){
   labels+=circ(point,13,'none','class="pulse" stroke="'+emphasis+'" stroke-width="1.4"')
   labels+=circ(point,7,emphasis,'stroke="#ffffff" stroke-width="2"')
 }
 function tag(x,y,w,title,subtitle){
   return '<rect x="'+x+'" y="'+y+'" rx="4" width="'+w+'" height="51" fill="#ffffff" stroke="#d5d5d5"/>'+txt(x+12,y+18,title,graphInk,'tag')+txt(x+12,y+38,subtitle)
 }
 labels+=tag(430,15,165,'PASSAGE 36','Reported outcomes')+tag(9,111,174,'ENTITY / DCR','Disease control rate')+tag(23,380,161,'SECTION','Results · Efficacy')
 $('map').innerHTML=rings+lines+points+labels
 $('map').querySelectorAll('.point').forEach(c=>{
   c.onmouseenter=()=>{let id=Number(c.dataset.id);$('hint').textContent='Passage '+id+' · '+anchors.filter(([k,s])=>s.includes(id)).length+' links';$('map').querySelectorAll('.thread').forEach(l=>l.style.opacity=l.classList.contains('p'+id)?1:.05)}
   c.onmouseleave=()=>{$('map').querySelectorAll('.thread').forEach(l=>l.style.opacity='');$('hint').textContent='64 passages · 140 anchors'}
 })
}
get('/assets/figure.json').then(draw)

atlas(root,$,get)
}

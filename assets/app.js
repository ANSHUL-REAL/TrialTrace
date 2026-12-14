const $=id=>document.getElementById(id)
// Older browsers leave declarative shadow roots as inert templates.
for(const template of document.querySelectorAll('template[shadowrootmode]')){
 const host=template.parentElement
 if(!host.shadowRoot)host.attachShadow({mode:'open'}).append(template.content)
 template.remove()
}
const routes={'/':'intro','/workspace':'research','/live':'desk','/review':'library','/benchmark':'benchmark','/atlas':'atlas'}
const loaders={
 research:()=>import('./research.js'),
 desk:()=>import('./desk.js'),
 library:()=>import('./library.js'),
 benchmark:()=>import('./library.js'),
 atlas:()=>import('./home.js')
}
const modules=new Map(),position=new Map()
let active,serial=0
history.scrollRestoration='manual'
async function show(){
 const id=++serial
 const url=new URL(location.href)
 if(url.pathname==='/review'&&url.hash==='#benchmark'){
   url.pathname='/benchmark';url.hash='';history.replaceState(null,'',url)
 }
 const view=routes[url.pathname]
 if(active)position.set(active,scrollY)
 active=view
 document.querySelectorAll('#top nav a').forEach(a=>{
   if(a.pathname===url.pathname){
     a.setAttribute('aria-current','page')
     document.title='TrialTrace · '+a.textContent
   }else a.removeAttribute('aria-current')
 })
 for(const panel of Object.values(routes))$(panel).hidden=panel!==view
 if(!modules.has(view)&&loaders[view]){
   modules.set(view,loaders[view]().then(module=>module.mount($(view).shadowRoot)))
 }
 const update=await modules.get(view)
 if(id!==serial)return
 if(update)await update(url)
 if(id!==serial)return
 const anchor=url.hash.slice(1)
 const target=anchor&&($(view).shadowRoot||document).getElementById(anchor)
 if(target)target.scrollIntoView()
 else window.scrollTo(0,url.searchParams.has('prompt')?0:position.get(view)||0)
}
document.addEventListener('click',event=>{
 if(event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.altKey||event.shiftKey)return
 const a=event.composedPath().find(el=>el instanceof HTMLAnchorElement)
 if(!a||a.target||a.hasAttribute('download')||a.origin!==location.origin||!routes[a.pathname])return
 event.preventDefault()
 if(location.href===a.href){window.scrollTo(0,0);return}
 history.pushState(null,'',a.href)
 show()
})
window.addEventListener('popstate',show)
show()

const quotes=[
 '“Secondary end points included response rate, duration of tumour response, overall survival (OS), time to progression (TTP), and safety profile.”',
 '“No significant differences were observed between the simvastatin and placebo groups regarding two of the secondary end points, OS and TTP.”',
 '“The median TTP was 5.9 months in the simvastatin group and 7.0 months in the placebo group.”'
]
function draw(step){
 const green='#21534b',rust='#934932'
 let svg=''
 for(let j=0;j<2;j++){
   const color=j===0?green:rust
   for(let i=0;i<64;i++){
     const f=(i-31.5)/32, end=j?240:100
     const wave=Math.sin(i*.12)*22
     svg+='<path d="M58 170 C135 '+(170+f*164)+' 174 '+(170-f*208+wave)+' 278 170 C382 '+(170+f*156-wave)+' 420 '+(end+f*88)+' 551 '+end+'" stroke="'+color+'" stroke-width=".83" stroke-opacity="'+((step===0||step===j+1)?.62:.13)+'" fill="none"/>'
   }
 }
 const type=(x,y,label,size=14,color=green)=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" fill="'+color+'" font-family="Geist,Arial">'+label+'</text>'
 for(const [x,y,label,k] of [[58,170,'24',0],[551,100,'35',1],[551,240,'36',2]]){
   const c=k===2?rust:green
   svg+='<g data-step="'+k+'" style="cursor:pointer"><circle cx="'+x+'" cy="'+y+'" r="27" fill="#fffef9" stroke="'+c+'"/><circle cx="'+x+'" cy="'+y+'" r="22" fill="'+(step===k?c:'#fffef9')+'"/>'+type(x-10,y+5,label,16,step===k?'white':c)+'</g>'
 }
 svg+='<circle cx="278" cy="170" r="32" fill="#fffef9" stroke="'+green+'"/>'+type(260,176,'TTP',18)
 svg+='<path d="M58 142V60H93M551 72V39H517M551 268V303H518" fill="none" stroke="#96998a"/>'
 svg+=type(102,65,'Time to progression',17)+type(404,44,'Significance',17)+type(409,309,'Group values',17,rust)+type(23,317,'METHODS   /   RESULTS',13,'#686a5f')
 $('weave').innerHTML=svg
 $('quote').textContent=quotes[step]
 document.querySelectorAll('#legend button').forEach((b,i)=>b.setAttribute('aria-pressed',i===step))
}
document.querySelector('.print').onclick=e=>{
 const node=e.target.closest('[data-step]')
 if(node)draw(Number(node.dataset.step))
}
draw(0)
async function report(){
 const r=await (await fetch('/report?run=test')).json()
 if(!r.complete)throw Error()
 const pct=n=>(n*100).toFixed(1)+'%'
 $('scope').textContent=r.pairs.toLocaleString('en-US')+' questions · '+r.papers+' papers'
 $('scores').innerHTML=[['accuracy','Answer accuracy'],['evidence_hit_at_3','Evidence hit @3'],['correct_with_overlap','Correct + evidence']].map(([k,label])=>'<article><strong>'+pct(r.graph[k])+'</strong><b>'+label+'</b><small>Vector RAG '+pct(r.vector[k])+'</small></article>').join('')
 $('limits').textContent='Evidence hit means at least one of three passages overlaps an expert annotation. Correct + evidence also requires the right answer. These measures cover '+r.graph.scorable.toLocaleString('en-US')+' annotated questions. An overlap alone cannot establish support for a claim.'
}
report().catch(()=>$('scope').textContent='Full results unavailable')

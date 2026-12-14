export async function atlas(root,$,get){

const [graph,offsets]=await Promise.all([get('/assets/figure.json'),get('/assets/offsets.json')])
const canvas=$('volume'), ctx=canvas.getContext('2d'), tau=Math.PI*2
const {sin,cos}=Math, docs=graph['paper:PMC4815882']
const keys=docs.map(n=>Object.keys(graph).filter(k=>!k.startsWith('paper:')&&graph[k].includes(n)))
const section=n=>(keys[n].find(k=>k.startsWith('section:'))||'section:Article').slice(8).replace(/^BODY\./,'').replace(/:+$/,'').toLowerCase().replace(/(^|\.)[a-z]/g,s=>s.toUpperCase()).replaceAll('.',' / ')
const names=n=>keys[n].filter(k=>k.startsWith('entity:')).map(k=>k.slice(7))
let active=36, angle=0, pitch=0, last=0, drag=null, still=matchMedia('(prefers-reduced-motion: reduce)').matches, paper, points=[], onscreen=true
let seed=123
const random=()=>{seed=seed*16807%2147483647;return seed/2147483647}
const specks=Array.from({length:900},()=>[random()*690,random()*568,random()**3,random()])
function position(u,v){
 const twist=v+u*1.5+.35*sin(3*u+.3)
 const r=163+22*sin(2*u+.9)+10*cos(3*u)
 const width=67+27*cos(2*u-.6)
 const x=(r+width*cos(twist))*cos(u),y=(r+width*cos(twist))*sin(u),z=100*sin(twist)+48*sin(2*u+.55)
 return [x,y,z]
}
const strands=docs.map((n,i)=>Array.from({length:241},(_,j)=>position(j/240*tau,i/64*tau)))
function project(v){
 const [x,y,z]=v,t=.79+.19*sin(angle*.7)+pitch,a=.36+angle
 const X=x*cos(a)-y*sin(a),Y=x*sin(a)+y*cos(a),h=Y*cos(t)-z*sin(t),d=Y*sin(t)+z*cos(t)
 const sc=1.07*1050/(1050-d)
 return [348+(X*.87+h*.493)*sc,287+(h*.87-X*.493)*sc,d]
}
function dot(x,y,r,color){ctx.fillStyle=color;ctx.beginPath();ctx.arc(x,y,r,0,tau);ctx.fill()}
function render(){
 ctx.setTransform(2,0,0,2,0,0);ctx.clearRect(0,0,700,570)
 for(let [x,y,a,r] of specks){ctx.globalAlpha=a*.66;dot(x,y,r*.9,'#bababa')}
 ctx.globalAlpha=1
 ctx.save();ctx.translate(348,287)
 for(let i=0;i<180;i++){
   ctx.rotate(tau/180)
   ctx.strokeStyle=i%9===0?'#bcbcbc88':'#c7c7c745';ctx.lineWidth=.68;ctx.beginPath();ctx.moveTo(266,0);ctx.lineTo(i%9===0?275:269,0);ctx.stroke()
 }
 ctx.strokeStyle='#96969635';ctx.lineWidth=.8;ctx.beginPath();ctx.arc(0,0,262,0,tau);ctx.stroke()
 ctx.setLineDash([2,6]);ctx.beginPath();ctx.ellipse(0,0,340,145,-.45,0,tau);ctx.strokeStyle='#c5c5c555';ctx.stroke()
 ctx.beginPath();ctx.ellipse(0,0,194,260,.8,0,tau);ctx.stroke();ctx.restore()
 ctx.globalCompositeOperation='source-over'
 const pts=strands.map(s=>s.map(project))
 let n=0
 for(const curve of pts){
   ctx.lineWidth=n%5===0?1.05:.64
   ctx.strokeStyle=n%5===0?'#ddddddb5':'#999999a3'
   ctx.beginPath();for(const [x,y] of curve)ctx.lineTo(x,y);ctx.stroke()
   n++
 }
 for(let j=0;j<240;j+=3){
   ctx.beginPath()
   for(let i=0;i<=64;i++){const p=pts[i%64][j];ctx.lineTo(p[0],p[1])}
   ctx.lineWidth=.5;ctx.strokeStyle='#9d9d9d46';ctx.stroke()
 }
 points=[]
 for(let i=0;i<64;i++){
   let curve=pts[i]
   for(let j=0;j<240;j+=2){
     let [x,y,z]=curve[j],weight=Math.max(.1,(z+250)/460)
     ctx.globalAlpha=weight*.8
     ctx.fillStyle=j%12?'#939393':'#cccccc'
     let r=weight*(j%12?1.15:2)
     ctx.fillRect(x-r/2,y-r/2,r,r)
   }
   const pos=curve[(i*7+85)%240]
   points.push(pos)
   ctx.globalAlpha=.72;dot(pos[0],pos[1],1.5+Math.sqrt(keys[i].length)*.65,'#c3c3c3')
 }
 ctx.globalAlpha=1
 const origin=points[active],links=new Set(keys[active].flatMap(key=>graph[key]))
 for(let index of links){
   if(index===active)continue
   let dest=points[index]
   ctx.lineWidth=1;ctx.strokeStyle='#9797975c'
   ctx.beginPath();ctx.moveTo(...origin.slice(0,2));ctx.quadraticCurveTo(348,287,...dest.slice(0,2));ctx.stroke()
   dot(dest[0],dest[1],2.6,'#acacac')
 }
 ctx.globalCompositeOperation='source-over'
 ctx.beginPath();for(const [x,y] of pts[active])ctx.lineTo(x,y)
 ctx.lineWidth=4.6;ctx.strokeStyle='#151515';ctx.stroke();ctx.lineWidth=2.2;ctx.strokeStyle='#ffffff';ctx.stroke()
 const tag=$('locator')
 tag.style.left=(origin[0]/7)+'%';tag.style.top=(origin[1]/5.7)+'%'
 tag.classList.toggle('left',origin[0]>430)
}
function loop(now){
 if(!still&&onscreen&&!drag&&!$('reader').open&&now-last>50){angle+=.0022;last=now;render()}
 requestAnimationFrame(loop)
}
new IntersectionObserver(([entry])=>{onscreen=entry.isIntersecting}).observe(canvas)
function select(n){
 active=(n+64)%64
 $('section').textContent=section(active)
 $('passage').textContent='P'+String(active).padStart(2,'0')+' · 64 passages'
 $('tag').textContent='P'+String(active).padStart(2,'0')+' · '+keys[active].length+' links'
 root.querySelectorAll('#ticks button').forEach((b,i)=>{b.classList.toggle('on',i===active);b.tabIndex=i===active?0:-1;b.setAttribute('aria-pressed',String(i===active))})
 render()
 if($('reader').open)excerpt()
}
function move(by){select(active+by)}
async function excerpt(){
 $('paperSection').textContent=section(active)+' · P'+active
 $('terms').textContent=names(active).length?'Extracted terms · '+names(active).join(' / '):'Section link only'
 $('excerpt').textContent='Loading the source…'
 try{
   if(!paper)paper=Array.from((await get('/case/41?run=dev')).source)
   $('excerpt').textContent=paper.slice(...offsets[active]).join('')
 }catch{$('excerpt').textContent='The source is unavailable. Open the full paper to check the text.'}
}
function open(){if(!$('reader').open)$('reader').showModal();excerpt()}
$('tag').onclick=$('inspect').onclick=open
$('dismiss').onclick=()=>$('reader').close()
$('prev').onclick=$('earlier').onclick=()=>move(-1)
$('next').onclick=$('later').onclick=()=>move(1)
for(let n of docs){
 const b=document.createElement('button')
 b.title='P'+n+' · '+section(n)
 b.setAttribute('aria-label',b.title)
 b.style.setProperty('--h',Math.min(96,10+keys[n].length*8)+'%')
 b.onclick=()=>select(n)
 $('ticks').append(b)
}
function playState(){
 $('motion').textContent=still?'▶':'Ⅱ'
 $('motion').setAttribute('aria-label',still?'Play motion':'Pause motion')
}
$('motion').onclick=()=>{still=!still;playState()}
canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY,angle,pitch];canvas.setPointerCapture(e.pointerId)}
canvas.onpointermove=e=>{if(!drag)return;angle=drag[2]+(e.clientX-drag[0])/170;pitch=Math.max(-1.3,Math.min(.8,drag[3]+(e.clientY-drag[1])/220));render()}
canvas.onpointercancel=()=>{drag=null}
canvas.onpointerup=e=>{
 if(drag&&Math.hypot(e.clientX-drag[0],e.clientY-drag[1])<6){
   const rect=canvas.getBoundingClientRect(),x=(e.clientX-rect.left)*700/rect.width,y=(e.clientY-rect.top)*570/rect.height
   const ds=points.map(p=>Math.hypot(x-p[0],y-p[1]))
   select(ds.indexOf(Math.min(...ds)))
 }
 drag=null
}
canvas.onkeydown=$('ticks').onkeydown=e=>{
 if(e.key==='Enter'){e.preventDefault();open()}
 if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();move(e.key==='ArrowLeft'?-1:1);if(e.target!==canvas)$('ticks').children[active].focus()}
}
playState();select(36);requestAnimationFrame(loop)
}

import {request as fetch} from './showcase.js'
export function mount(root){
'use strict';
const $=id=>root.getElementById(id), say=(id,t)=>$(id).textContent=t;
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const keys=['Intervention','Comparator','Outcome'], ms=s=>Math.round(s*1000)+' ms';
let source='', sample, query, arms={}, size=100, busy=false, questions=[], currentSample=0;
function plate(){
  let seed=173, rand=()=>((seed=(seed*16807)%2147483647)/2147483647);
  let svg='<svg viewBox="0 0 520 136" preserveAspectRatio="xMidYMid slice"><g fill="none" stroke="#29564e">';
  for(const [x,y,r,n] of [[14,12,62,5],[94,112,60,6],[160,9,52,4],[266,79,85,7],[365,-10,49,5],[409,115,65,5],[504,29,69,6]]){
    const phi=rand()*6;
    for(let j=1;j<43;j++){
      let d='';
      for(let i=0;i<146;i++){
        const t=i*Math.PI*2/146,a=r*j/44*(1+.102*Math.sin(n*t+phi+j*.032)+.045*Math.sin(13*t+j*.03)+rand()*.014);
        d+=(i?'L':'M')+(x+a*Math.cos(t)+j*.11).toFixed(1)+' '+(y+a*Math.sin(t)).toFixed(1);
      }
      svg+='<path stroke-width="'+(j%7===0?1:.52)+'" stroke-opacity="'+(.43+rand()*.55)+'" d="'+d+'Z"/>';
    }
  }
  svg+='</g><g fill="#673325">';
  for(let i=0;i<1700;i++)svg+='<circle cx="'+(rand()*520).toFixed(1)+'" cy="'+(rand()*136).toFixed(1)+'" r="'+(rand()*.86).toFixed(2)+'" opacity=".55"/>';
  $('engraving').innerHTML=svg+'</g></svg>';
}
plate();
for(const [id,y] of [['g',31],['v',111]])$(id+'Sockets').innerHTML=[298,316,334].map(x=>'<rect x="'+x+'" y="'+(y-10)+'" width="13" height="20" rx="1"/>').join('');
function render(doc,method){
  let offset=0, html='';
  for(const line of source.split('\n')){
    const chars=Array.from(line), start=offset, end=start+chars.length;
    offset=end+1;
    if(!line.trim())continue;
    const selected=doc && start<doc.end && end>doc.start;
    if(!start && sample && !selected)continue;
    if(!selected && /^\s*(BODY|ABSTRACT|TABLE).{0,215}:\s*$/.test(line)){
      html+='<h3>'+esc(line.trim().replace(/^BODY\./,'').replace(/:+$/,'').toLowerCase().replaceAll('.',' / ').replace(/\b\w/g,c=>c.toUpperCase()))+'</h3>';
    }else if(selected){
      let a=Math.max(0,doc.start-start),b=doc.end-start;
      html+='<p>'+esc(chars.slice(0,a).join(''))+'<mark class="'+method+'">'+esc(chars.slice(a,b).join(''))+'</mark>'+esc(chars.slice(b).join(''))+'</p>';
    }else html+='<p>'+esc(line)+'</p>';
  }
  $('content').innerHTML=html;
  $('cover').hidden=!!doc && doc.start===0;
  const mark=$('content').querySelector('mark'), paper=$('paper');
  paper.scrollTo({top:mark?paper.scrollTop+mark.getBoundingClientRect().top-paper.getBoundingClientRect().top-paper.clientHeight*.24:0,behavior:'instant'});
  $('back').hidden=!doc;
  say('location',doc?'P'+doc.index+' · chars '+doc.start+'–'+doc.end:Array.from(source).length.toLocaleString()+' characters');
}
$('back').onclick=()=>render();
function zoom(delta){
  size=Math.max(70,Math.min(160,size+delta));say('zoom',size+'%');
  $('paper').style.setProperty('--size',size/100*(innerWidth<=780?16:18)+'px');
}
$('plus').onclick=()=>zoom(10);$('minus').onclick=()=>zoom(-10);
$('expand').onclick=()=>{const full=root.querySelector('.surface').classList.toggle('full');say('expand',full?'×':'⛶');$('expand').ariaLabel=full?'Close expanded document':'Expand document'};
function reset(){
  arms={};
  $('log').replaceChildren();$('verify').hidden=true;
  root.querySelectorAll('#trace .on').forEach(node=>node.classList.remove('on','finished'));
  $('output').hidden=true;$('run').hidden=false;
  say('timer','Ready');say('activity',document.documentElement.hasAttribute('data-hosted')?'Use public questions only. Recorded examples are available if the server is offline.':'Both methods use the same report and the same local model.');
  render();
}
function editing(on){
  $('other').hidden=on||!sample;
  $('fields').hidden=!on;$('question').hidden=on;$('run').disabled=on||busy||!source;
  say('edit',on?'Close ×':'Edit fields ✎');
  keys.forEach(k=>$(k).value=query[k]||'');
}
function ask(){
  const {Outcome:o,Intervention:i,Comparator:c}=query;
  $('question').innerHTML=o?'Did the <em class="target">'+esc(sample&&questions.some(x=>x.query.Outcome===o)?o.trim().toLowerCase():o)+'</em> differ between '+esc(sample&&i==='Simvastatine'?'simvastatin':i)+' and '+esc(sample&&c==='Placebo'?'placebo':c)+'?':'Define the groups and outcome to compare.';
  if(sample)say('other','↳ Try another outcome · '+questions[1-currentSample].query.Outcome);
  editing(!o);reset();
}
$('edit').onclick=()=>editing($('fields').hidden||!query.Outcome);
$('fields').onsubmit=e=>{
  e.preventDefault();
  if(keys.some(k=>!$(k).value.trim()))return;
  query=Object.fromEntries(keys.map(k=>[k,$(k).value.trim()]));ask();
};
function load(text,q,title){
  source=text;sample=!!q;query=q||{};
  $('external').hidden=!sample;
  say('paperId',sample?'PMC 4815882':'Local report');
  say('rubric',sample?'Original research':'Imported text');
  say('paperTitle',sample?text.split('\n')[0].replace(/^TITLE: /,''):title);
  ask();
}
function lock(on){
  busy=on;
  for(const id of ['sample','upload','edit','run','again','other'])$(id).disabled=on;
}
async function example(){
  lock(true);
  try{
    const data=await (await fetch('/sample')).json();questions=data.questions;currentSample=0;load(data.source,questions[0].query);
  }catch{say('activity','Sample unavailable. Open a local paper or retry.');}
  finally{lock(false);$('run').disabled=$('edit').disabled=!source;}
}
$('sample').onclick=example;example();
$('other').onclick=()=>{currentSample=1-currentSample;load(source,questions[currentSample].query)};
$('upload').onclick=()=>{$('file').value=$('pasted').value='';say('issue','');$('importer').showModal()};
$('cancel').onclick=()=>$('importer').close();
$('drop').ondragover=e=>e.preventDefault();
$('drop').ondrop=e=>{e.preventDefault();$('file').files=e.dataTransfer.files};
$('use').onclick=async()=>{
  const f=$('file').files[0];let text=$('pasted').value;
  $('use').disabled=true;say('issue','Reading source…');
  try{
    if(f){
      if(f.size>12000000)throw Error('The file exceeds 12 MB.');
      if(/\.pdf$/i.test(f.name)){
        const data=await (await fetch('/pdf',{method:'POST',headers:{'Content-Type':'application/pdf'},body:f})).json();
        if(data.error)throw Error(data.error);text=data.text;
      }else text=await f.text();
    }
    if(Array.from(text).length>100000||text.trim().length<200||text.includes('\0'))throw Error('Use 200 to 100,000 characters of readable text.');
    load(text,null,f?.name||'Pasted report');$('importer').close();$('Intervention').focus();
  }catch(e){say('issue',e.message);}
  finally{$('use').disabled=false;}
};
const names={graph:'HydraDB',vector:'Vector RAG'};
function cite(method,i){
  const d=arms[method].docs[i];
  root.querySelectorAll('.rank').forEach(b=>{const on=b.dataset.key===method+i;b.classList.toggle('sel',on);b.setAttribute('aria-pressed',on)});
  say('citation',names[method]+'   /   '+d.section.replace(/^BODY\./,'').replace(/:+$/,'').replaceAll('.',' / ')+'   /   P'+d.index);
  say('excerpt',d.text);$('excerpt').scrollTop=0;
  say('why',d.path.length?d.path.join('  ·  ').replaceAll('->','→'):'MiniLM → cosine similarity → rank '+(i+1));
  render(d,method);
  $('definitions').replaceChildren();
  for(const definition of d.definitions||[]){
    const b=document.createElement('button');
    let showing=false;
    function label(){b.textContent=showing?'Return to result · P'+d.index+' →':'← See '+definition.term+' defined in P'+definition.index}
    b.onclick=()=>{
      showing=!showing;label();render(showing?definition:d,method);
      if(innerWidth<=780)$('stage').scrollIntoView({block:'center'});
    };
    label();$('definitions').append(b);
  }
}
const outcomes=['Significantly lower','No significant difference','Significantly higher'];
$('jump').onclick=()=>$('stage').scrollIntoView({block:'center'});
async function verify(current){
  if(!sample)return;
  try{
    const test=questions.find(x=>keys.every(k=>x.query[k].trim()===query[k].trim()));
    if(!test)return;
    const r=await (await fetch('/case/'+test.id+'?run=dev')).json();
    if(current!==arms||r.source!==source||r.query.PromptID!==test.query.PromptID)return;
    const mismatch=arms.graph.pred!==r.gold;
    $('verify').classList.toggle('conflict',mismatch);
    $('verify').innerHTML='<b>Expert label · '+outcomes[r.gold+1]+'</b><a href="#/review?run=dev&prompt='+r.query.PromptID+'">Check annotations ↗</a>';
    if(mismatch){
      const warning=document.createElement('span');
      warning.textContent=(arms.vector.pred!==r.gold?'Both predictions disagree':'The graph prediction disagrees')+' with the expert label. Review the original passage.';
      $('verify').append(warning);
    }
    $('verify').hidden=false;
  }catch{}
}
function findings(){
  const {graph,vector}=arms;
  $('output').hidden=false;$('run').hidden=true;
  say('match',graph.pred===vector.pred?'Predictions agree':'Predictions differ');
  $('predictions').replaceChildren();
  for(const [k,a] of Object.entries(arms)){
    const row=document.createElement('div');row.className='result';
    row.innerHTML='<div><b>'+names[k]+'</b><strong>'+outcomes[a.pred+1]+'</strong><small>'+ms(a.retrieval)+' retrieval · '+ms(a.generation)+' model · '+a.tokens+' tokens</small></div>';
    const buttons=document.createElement('div');
    buttons.className='ranks';buttons.setAttribute('role','group');buttons.ariaLabel=names[k]+' evidence';
    a.docs.forEach((d,i)=>{
      const b=document.createElement('button');b.className='rank '+k;b.dataset.key=k+i;b.textContent=i+1;
      b.title=b.ariaLabel=names[k]+' passage '+(i+1)+' · '+d.section;
      b.onclick=()=>cite(k,i);buttons.append(b);
    });
    row.append(buttons);$('predictions').append(row);
  }
  cite('graph',0);
  verify(arms);
  $('output').scrollIntoView({block:'nearest'});
}
const on=id=>$(id).classList.add('on');
function stage(e){
  if(e.error)throw Error(e.error);
  const entry=document.createElement('li');
  const messages={
    source:'Source SHA-256 · '+e.digest,
    graph:(e.cached?'Reused':'Built')+' HydraDB graph · '+e.anchors+' anchors · '+ms(e.seconds),
    index:'MiniLM · '+e.dimensions+' dimensions · '+ms(e.index_s)+' cumulative setup',
    retrieval:names[e.method]+' selected '+e.docs?.map(d=>'P'+d.index).join(', ')+' in '+ms(e.seconds),
    prediction:'Qwen3 · '+names[e.method]+' · '+outcomes[e.arm?.pred+1]+' · '+ms(e.arm?.generation),
    done:'Finished both predictions in '+ms(e.elapsed)
  };
  entry.textContent=messages[e.stage];$('log').append(entry);
  switch(e.stage){
    case 'source':on('inputNode');say('activity',e.cached?'Reusing the indexed paper…':'SelfGraph is extracting entities and linking passages in HydraDB…');break;
    case 'graph':on('graphNode');say('activity',e.passages+' passages · '+e.anchors+' anchors · preparing MiniLM vectors…');break;
    case 'index':on('vectorNode');say('activity',e.dimensions+' dimensions · ranking passages…');break;
    case 'retrieval':{
      const p=e.method[0];on(p+'path');on(p+'Sockets');
      Array.from($(p+'Sockets').children).forEach((n,i)=>n.style.opacity=i<e.docs.length?1:.15);
      say('activity',names[e.method]+' → '+e.docs.map(d=>'P'+d.index).join(' · ')+' → Qwen3 is reading…');break;
    }
    case 'prediction':$(e.method[0]+'path').classList.add('finished');break;
    case 'done':
      on('outputNode');arms=e.arms;say('timer',(e.replay?'Recorded replay · ':document.documentElement.hasAttribute('data-hosted')?'Live · ':'')+e.elapsed.toFixed(2)+' s total');
      say('activity',e.passages+' passages · '+e.anchors+' anchors · '+(e.cached?'cached index':ms(e.index_s)+' indexing')+' · $0 API fees');
      findings();return true;
  }
}
async function compare(){
  if(busy||!source||!query.Outcome)return;
  reset();lock(true);say('activity','Comparing retrieval methods…');
  $('trace').scrollIntoView({block:'nearest'});
  const start=performance.now(), timer=setInterval(()=>say('timer',((performance.now()-start)/1000).toFixed(1)+' s'),100);
  try{
    const input=document.documentElement.hasAttribute('data-hosted')?{...query}:{source,...query};
    const res=await fetch('/compare',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(input)});
    if(!res.ok)throw Error('Start the local viewer on port 8765 and retry.');
    const reader=res.body.getReader(),decoder=new TextDecoder();
    let pending='',finished=false;
    while(!finished){
      const {value,done}=await reader.read();if(done)throw Error('Comparison interrupted. Retry when the local services are ready.');
      const lines=(pending+decoder.decode(value,{stream:true})).split('\n');pending=lines.pop();
      for(const line of lines)if(line&&stage(JSON.parse(line)))finished=true;
    }
  }catch(e){say('timer','Paused');say('activity',e.message);root.querySelectorAll('#routes .on').forEach(n=>n.classList.add('finished'));}
  finally{clearInterval(timer);lock(false);}
}
$('run').onclick=$('again').onclick=compare;
fetch('/report?run=test').then(r=>r.json()).then(r=>{
  if(!r.complete)return;
  const g=r.graph,p=x=>(x*100).toFixed(1)+'%';
  $('summary').innerHTML='<div class="eyeline">Test split · '+r.pairs.toLocaleString()+' questions<span class="rule"></span><a href="#/benchmark">Benchmark ↗</a></div><div class="stats">'+[[p(g.accuracy),'Graph accuracy'],[p(g.evidence_hit_at_3),'Evidence hit @3'],[ms(g.median_seconds||g.mean_seconds),g.median_seconds?'Median query time':'Mean query time']].map(([v,l])=>'<div><strong>'+v+'</strong><span>'+l+'</span></div>').join('')+'</div><small>Vector RAG scored '+p(r.vector.accuracy)+' accuracy. Evidence counts any overlap on '+g.scorable.toLocaleString()+' annotated questions. Mean '+ms(g.mean_seconds)+' including outliers · indexing excluded · $0 API fees per question.</small>';
}).catch(()=>say('summary','Benchmark unavailable.'));

}

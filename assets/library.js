export function mount(root){

const $=id=>root.getElementById(id), esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;'), labels={'0':'No significant difference','1':'Significantly higher','-1':'Significantly lower'}, arms={graph:'TrialTrace',vector:'Vector RAG',flat:'Section control'}, pct=n=>n==null?'—':(n*100).toFixed(1)+'%', sec=n=>n.toFixed(2)+' s'
let cases=[],report={},selected=-1,record,arm='graph',rank=0,version=0
const get=async path=>{let res=await fetch(path+'?run='+$('split').value);if(!res.ok)throw Error('Result not found');return res.json()}
function classify(c){let a=c.arms;return a.graph.correct?(a.vector.correct?'both':'wins'):(a.vector.correct?'loss':'miss')}
function queue(reset=false){
 let f=$('filter').value, term=$('search').value.trim().toLowerCase()
 let matches=cases.filter(c=>(f==='all'||classify(c)===f)&&Object.values(c.q).join(' ').toLowerCase().includes(term))
 $('count').textContent=matches.length+' of '+cases.length
 if(reset||!matches.some(c=>c.id===selected))selected=matches[0]?.id??-1
 $('list').innerHTML=matches.map(c=>'<button data-id="'+c.id+'" class="item '+(c.id===selected?'selected':'')+'"><b>'+esc(c.q.Outcome)+'</b><small>PMC'+c.q.PMCID+' · Q'+c.q.PromptID+'</small></button>').join('')
 if(selected<0){version++;$('detail').textContent=cases.length?'No matching comparisons.':'No results yet. Run the benchmark and refresh.';return}
 choose(selected)
}
async function choose(id){
 selected=id;const v=++version;arm='graph';rank=0
 root.querySelectorAll('.item').forEach(b=>b.classList.toggle('selected',+b.dataset.id===id))
 let r=await get('/case/'+id);if(v!==version)return;record=r;draw()
}
function marked(p){
 let out='',i=p.start
 for(let [a,b] of record.spans.slice().sort((a,b)=>a[0]-b[0])){
  a=Math.max(i,a);b=Math.min(p.end,b);if(a>=b)continue
  out+=esc(Array.from(record.source).slice(i,a).join(''))+'<mark>'+esc(Array.from(record.source).slice(a,b).join(''))+'</mark>';i=b
 }
 return out+esc(Array.from(record.source).slice(i,p.end).join(''))
}
function draw(){
 let r=record,q=r.query,a=r.arms[arm],p=a.docs[rank],citation='PMC'+q.PMCID
 let choices=Object.keys(arms).map(k=>{let d=r.arms[k];return '<button class="arm '+(arm===k?'active':'')+'" data-arm="'+k+'"><div class="row"><b>'+arms[k]+'</b><span class="chip '+(d.correct?'':'wrong')+'">'+(d.correct?'Correct':'Incorrect')+'</span></div><strong>'+labels[d.pred]+'</strong><small>'+sec(d.seconds)+' · '+(d.hit==null?'No span label':d.hit?'Evidence overlap':'No overlap')+'</small></button>'}).join('')
 let path=[['Paper',citation],['Section',p.section.replace(/^BODY\./,'').replaceAll('.',' / ').replace(/:+$/,'')],['Passage','#'+p.index],['Outcome',q.Outcome.length>56?q.Outcome.slice(0,55)+'…':q.Outcome]]
 let links=p.path.filter(v=>!v.startsWith('section:')).map(v=>esc(v.replaceAll(' -> ',' → ')))
 $('detail').innerHTML='<section class="panel summary"><div class="row"><a target="_blank" rel="noopener" href="https://pmc.ncbi.nlm.nih.gov/articles/'+citation+'/">'+citation+' ↗</a><small>Prompt '+q.PromptID+' · Saved prediction</small></div><h2>'+esc(q.Outcome)+'</h2><div class="pair"><div><span class="k">Intervention</span><b>'+esc(q.Intervention)+'</b></div><div><span class="k">Comparator</span><b>'+esc(q.Comparator)+'</b></div></div><p style="margin:18px 0 0">Expert label &nbsp; <b>'+labels[r.gold]+'</b></p></section><div class="trio">'+choices+'</div><section class="panel path"><div class="row"><b>'+arms[arm]+' · Evidence path</b><div class="modes">'+a.docs.map((d,i)=>'<button data-rank="'+i+'" class="'+(i===rank?'active':'')+'">['+(i+1)+']</button>').join('')+'</div></div><div class="chain">'+path.map(([k,v])=>'<div class="node"><span class="k">'+k+'</span><b>'+esc(v)+'</b></div>').join('<span class="arrow">→</span>')+'</div>'+(links.length?'<p class="muted">Graph links · '+links.join(' &nbsp; / &nbsp; ')+'</p>':'')+'<div class="row"><small>Characters '+p.start+'–'+p.end+'</small><small>'+ (marked(p).includes('<mark>')?'Underlined text overlaps expert evidence':'No expert overlap in this excerpt')+'</small></div><div class="quote">'+marked(p)+'</div><button class="action" id="open">Read in context ↗</button></section>'
 $('open').onclick=()=>{$('doc').textContent=citation+' · Passage '+p.index;$('paperTitle').textContent=r.source.split('\n')[0];$('article').innerHTML=esc(Array.from(r.source).slice(0,p.start).join(''))+'<span id="anchor">'+marked(p)+'</span>'+esc(Array.from(r.source).slice(p.end).join(''));$('modal').showModal();$('anchor').scrollIntoView({block:'center'})}
}
function metrics(){
 let m=report
 if(!m.pairs){$('metrics').textContent='Evaluation in progress. '+cases.length+' saved comparisons available for inspection. Refresh when complete.';return}
 let chart=Object.keys(arms).map(k=>'<div class="row"><b>'+arms[k]+'</b><b>'+pct(m[k].accuracy)+'</b></div><div class="track"><div class="'+k+'" style="width:'+pct(m[k].accuracy)+'"></div></div>').join('')
 const methods=Object.keys(arms)
 const points=x=>(100*x).toFixed(2)
 const interval=x=>points(x.delta)+' pp (95% CI '+x.ci95.map(points).join(' to ')+')'
 function table(columns){
   return '<div class="metrics-scroll"><table><thead><tr><th>Method</th>'+columns.map(([label])=>'<th>'+label+'</th>').join('')+'</tr></thead><tbody>'+methods.map(k=>'<tr><td>'+arms[k]+'</td>'+columns.map(([label,format])=>'<td data-label="'+label+'">'+format(m[k])+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
 }
 const accuracy=table([['Accuracy',a=>points(a.accuracy)+'%'],['Macro F1',a=>a.macro_f1.toFixed(3)],['Any hit @3',a=>pct(a.evidence_hit_at_3)],['Half span @3',a=>pct(a.majority_span_at_3)],['Correct + hit',a=>pct(a.correct_with_overlap)]])
 const latency=table([['Retrieval',a=>(a.mean_retrieval_seconds*1000).toFixed(1)+' ms'],['Median',a=>a.median_seconds?sec(a.median_seconds):'—'],['Mean',a=>sec(a.mean_seconds)],['P95',a=>sec(a.p95_seconds)],['Max',a=>a.max_seconds?sec(a.max_seconds):'—'],['With setup¹',a=>sec(a.amortized_seconds)],['API / query',a=>'$'+a.api_usd_per_question]])
 const c=m.ablation
 $('metrics').innerHTML='<span class="k">Evidence Inference · '+(m.complete?'Official test':'Validation sample')+' · '+m.model+'</span><h2>'+m.pairs.toLocaleString('en-US')+' questions across '+m.papers+' papers</h2><div class="chart">'+chart+'</div>'+accuracy+
 '<p>TrialTrace was correct and vector RAG was wrong on '+m.graph_only+' questions. Vector RAG was correct and TrialTrace was wrong on '+m.vector_only+'. The paired accuracy difference was <b>'+interval(m.graph_minus_vector.accuracy)+'</b>. The difference against the section control was '+interval(m.graph_minus_flat.accuracy)+'. Intervals resample whole papers.</p>'+
 '<p class="muted">Evidence metrics cover '+m.graph.scorable+' questions with valid annotations. Any hit requires one overlapping character. Half span requires a passage covering at least half of one annotated span. Correct + hit requires the right label and any overlap. Review the text to assess support.</p>'+
 (c?'<h3>What did the graph links change?</h3><p>Holding section and text scores fixed, turning on entity and arm links changed '+c.changed_context+' of '+c.pairs+' ordered contexts. Without links, accuracy was '+points(c.nolinks.accuracy)+'% and evidence hit rate was '+points(c.nolinks.evidence_hit_at_3)+'%. The accuracy difference from enabling links was '+interval(c.graph_minus_nolinks.accuracy)+'.</p>':'')+
 '<h3>Timing and API fees</h3>'+latency+
 '<p class="muted">¹ Mean with indexing spread over all questions. Dense setup took '+sec(m.shared_index_s)+' and graph setup took '+sec(m.graph_index_s)+'. Other times exclude indexing. All predictions run locally. API fees exclude hardware and power.</p>'+
 (m.graph.max_seconds>30?'<p>The raw mean includes a '+sec(m.graph.max_seconds)+' outlier. Inspect the median and p95 for typical runs.</p>':'')+
 '<p>Both methods read the same paper and send three original passages to the same model. The section control adds headings and outcome matching to dense search. '+(m.reader?'All methods used the same revised reader on the selected split. Query times combine saved retrieval time and new generation time.':m.retriever?'This follow-up reuses the first run’s vector and section predictions and timings. The test split was previously evaluated.':'')+'</p><a class="action" download href="/ledger?run='+$('split').value+'">Download predictions ↓</a>'
}
let epoch=0,previous='',loaded=false
async function load(){
 const request=++epoch
 const prompt=new URLSearchParams(location.search).get('prompt')||'5228'
 version++
 $('progress').textContent='Loading…'
 const bench=$('review').hidden
 try{
   const data=await get(bench?'/report':'/cases')
   if(request!==epoch)return
   report=bench?data:data.report
   loaded=true
   if(bench){metrics()}
   else{
     cases=data.cases
     selected=cases.find(c=>c.q.PromptID===prompt)?.id??0
     $('search').value='';$('filter').value='all';queue()
     const sel=root.querySelector('.selected')
     if(sel)$('list').scrollTop=sel.offsetTop-$('list').offsetTop-65
   }
   $('progress').textContent=(report.pairs||cases.length).toLocaleString()+' questions'
 }catch{
   if(request===epoch){loaded=false;$('progress').textContent='Refresh to retry'}
 }
}
$('list').onclick=e=>{let b=e.target.closest('button');if(b)choose(+b.dataset.id)}
$('detail').onclick=e=>{let b=e.target.closest('button');if(!b)return;if(b.dataset.arm){arm=b.dataset.arm;rank=0;draw()}if(b.dataset.rank!==undefined){rank=+b.dataset.rank;draw()}}
$('close').onclick=()=>$('modal').close()
$('filter').onchange=$('search').oninput=()=>queue(true)
$('reload').onclick=load
$('split').onchange=()=>{const url=new URL(location.href);url.searchParams.set('run',$('split').value);url.searchParams.delete('prompt');history.replaceState(null,'',url);previous='';load()}
return async url=>{
 const bench=url.pathname==='/benchmark'
 $('review').hidden=bench
 $('metrics').hidden=!bench
 $('title').textContent=bench?'Benchmark':'Evidence library'
 if(loaded&&!url.search)return
 const split=url.searchParams.get('run')||(bench?'test':'dev')
 const prompt=url.searchParams.get('prompt')||''
 if(previous!==prompt||$('split').value!==split||!loaded){
  previous=prompt
  $('split').value=split
  await load()
 }
}

}

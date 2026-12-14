import {data} from './data.js'

// Short-lived demo origin. Never send questions to an expired temporary host.
const endpoint='https://ppc-marcus-austin-irc.trycloudflare.com'
const until=Date.parse('2026-12-16T00:00:00+05:30')
const fields=['Intervention','Comparator','Outcome']
const same=(a,b)=>fields.every(k=>a[k]?.trim()===b[k]?.trim())
const answer=x=>new Response(JSON.stringify(x))
async function live(path,options){
 if(Date.now()>=until)return
 const controller=new AbortController()
 const timer=setTimeout(()=>controller.abort(),18000)
 try{
  const r=await fetch(endpoint+path,{...options,credentials:'omit',redirect:'error',referrerPolicy:'no-referrer',signal:controller.signal})
  if(!r.ok)return
  const text=await r.text()
  if(!text.startsWith('{'))return
  if(path==='/compare'){
   const events=text.trim().split('\n').map(s=>JSON.parse(s))
   if(events.at(-1)?.arms)return new Response(text)
  }else{
   const result=JSON.parse(text)
   if(result.fields)return answer({...result,mode:'Live inference'})
  }
 }catch{}finally{clearTimeout(timer)}
}
function restore(d,text){
 const chars=Array.from(text)
 for(const p of [d,...d.definitions||[]])p.text=chars.slice(p.start,p.end).join('')
}
async function papers(){
 const r=await data('review.json')
 return Promise.all(r.sources.map(async p=>{
  const text=await data('/paper/'+p.pmc)
  const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text))
  if(Array.from(new Uint8Array(bytes),v=>v.toString(16).padStart(2,'0')).join('')!==p.id)throw Error('Source mismatch')
  return {pmc:p.pmc,text}
 }))
}
export async function request(path,opts){
 if(path==='/collection')return answer(await papers())
 if(path==='/sample'){
  const queries=await data('desk-traces.json')
  return answer({source:await data('/paper/4815882'),questions:queries.map(({id,query})=>({id,query})).reverse()})
 }
 if(!opts)return answer(await data(path))
 if(!['/research','/compare'].includes(path))throw Error('File uploads are available locally.')
 const body=JSON.parse(opts.body)
 const response=await live(path,opts)
 if(response)return response
 if(path==='/compare'){
  const trace=(await data('desk-traces.json')).find(c=>same(c.query,body))
  if(!trace)throw Error('Live server unavailable. Choose Sample trial to replay a recorded comparison.')
  const events=structuredClone(trace.events)
  const source=await data('/paper/4815882')
  for(const arm of Object.values(events.at(-1).arms))for(const d of arm.docs)restore(d,source)
  return new Response(events.map(e=>JSON.stringify({...e,replay:true})).join('\n')+'\n')
 }
 const report=structuredClone(await data('review.json'))
 report.mode='Recorded replay'
 if(body.action==='parse'&&body.question.trim()===report.question)return answer({fields:report.fields,mode:report.mode})
 if(!body.fields||!same(body.fields,report.fields)||body.ids?.join()!==report.sources.map(p=>p.pmc).join())
  throw Error('Live server unavailable. Load the three sample trials to replay the film question.')
 const sources=await papers()
 for(const [i,row] of report.rows.entries())for(const d of row.docs)restore(d,sources[i].text)
 return answer(report)
}

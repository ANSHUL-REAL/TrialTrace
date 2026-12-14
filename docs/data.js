const base='https://raw.githubusercontent.com/jayded/evidence-inference/a661e8c14f973398380c8865cf2f27a535aaaf6d/annotations/'
const memo=new Map()
export async function data(path){
 if(memo.has(path))return memo.get(path)
 const url=new URL(path,location.origin),split=url.searchParams.get('run')==='test'?'test':'dev'
 let value
 if(path.startsWith('/paper/')){
  const id=path.slice(7)
  if(!/^\d+$/.test(id))throw Error('Invalid paper')
  const file=id==='2206488'?'abstracts/PMC2206488.abst':'txt_files/PMC'+id+'.txt'
  const res=await fetch(base+file)
  if(!res.ok)throw Error('Paper unavailable')
  value=(await res.text()).replace(/\r\n?/g,'\n')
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

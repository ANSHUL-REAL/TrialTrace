"""Export a small display graph from the validation paper. No gold data needed."""
import asyncio,json,logging
logging.getLogger('selfgraph').setLevel(logging.ERROR)
from pathlib import Path
from engine import passages,connect,build,traverse
from dataset import fetch

async def export():
    pmc='4815882'
    ps=passages(fetch('txt_files/PMC'+pmc+'.txt').read_text(encoding='utf8'))
    db=connect()
    try:
        ns=await build(db,pmc,ps)
        graph=await traverse(db,ns)
    finally:
        await db.close()
    export={k:sorted(items) for k,items in sorted(graph.items())}
    export['paper:PMC'+pmc]=list(range(len(ps)))
    Path('assets/figure.json').write_text(json.dumps(export,ensure_ascii=True))
    Path('assets/offsets.json').write_text(json.dumps([[p['start'],p['end']] for p in ps]))
    print(len(ps),len(graph))
    print([(k,v) for k,v in export.items() if 36 in v and not k.startswith('paper')])

if __name__=='__main__':asyncio.run(export())

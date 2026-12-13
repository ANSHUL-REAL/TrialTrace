"""Extract only graph-node from HydraDB's official Linux image for WSL."""
import hashlib, json, tarfile, urllib.request as web, io
from pathlib import Path
repo = 'hydra-db/hydradb'
token = json.load(web.urlopen('https://ghcr.io/token?service=ghcr.io&scope=repository:'+repo+':pull'))['token']
def read(path):
    req=web.Request('https://ghcr.io/v2/'+repo+'/'+path,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.oci.image.index.v1+json,application/vnd.oci.image.manifest.v1+json,application/vnd.docker.distribution.manifest.v2+json'})
    raw=web.urlopen(req,timeout=120).read()
    if 'sha256:' in path and hashlib.sha256(raw).hexdigest()!=path.split(':')[-1]:
        raise ValueError('OCI checksum mismatch')
    return raw
idx=json.loads(read('manifests/0.5.0'))
if 'manifests' in idx:
    idx=json.loads(read('manifests/'+next(x['digest'] for x in idx['manifests'] if x['platform']['architecture']=='amd64')))
print([x['size'] for x in idx['layers']],flush=True)
for x in reversed(idx['layers']):
    if x['size']==47254051 and Path('bin/graph-node').exists():
        continue
    with tarfile.open(fileobj=io.BytesIO(read('blobs/'+x['digest']))) as tar:
        for f in tar:
            if f.isfile() and (Path(f.name).name=='graph-node' or Path(f.name).name.startswith('libgraphblas.so.7')):
                dest=Path('bin/graph-node' if f.name.endswith('graph-node') else 'bin/libgraphblas.so.7')
                dest.parent.mkdir(exist_ok=True)
                dest.write_bytes(tar.extractfile(f).read())
                dest.chmod(0o755)
                print(f.name, f.size)
                if Path('bin/libgraphblas.so.7').exists() and Path('bin/graph-node').exists():
                    raise SystemExit
raise RuntimeError('Missing graph-node')

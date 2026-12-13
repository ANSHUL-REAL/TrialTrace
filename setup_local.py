"""Bootstrap a Windows x64 bench host with WSL2 and uv."""
import hashlib, io, subprocess, sys, urllib.request, zipfile, os, time, json
from pathlib import Path
from dataset import load

BIN=Path("bin")
PY=Path(".venv/Scripts/python.exe")
MINILM="https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main/"
QWEN="https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf"
LLAMA="https://github.com/ggml-org/llama.cpp/releases/download/b13171/llama-b13171-bin-win-vulkan-x64.zip"

def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def download(url,name,digest):
    p=BIN/name
    if not p.exists() or sha(p)!=digest:
        tmp=p.with_suffix('.partial')
        urllib.request.urlretrieve(url,tmp)
        if sha(tmp)!=digest:
            raise ValueError("Checksum failed for "+name)
        tmp.replace(p)
    return p

def setup():
    BIN.mkdir(exist_ok=True)
    if not PY.exists():
        subprocess.run(["uv","venv",".venv","--python","3.12"],check=True)
    subprocess.run(["uv","pip","install","--python",str(PY),"-r","requirements.txt"],check=True)
    download(MINILM+"onnx/model_quint8_avx2.onnx","encoder.onnx","b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21")
    download(MINILM+"tokenizer.json","tokenizer.json","be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037")
    download(QWEN,"qwen15.gguf","6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e")
    if not (BIN/"vk/llama-server.exe").exists():
        archive=download(LLAMA,"llama.zip","71436f810fce3195ce5f90603184cc14da31f5401c60d1624ef8c723ff74a0cd")
        with zipfile.ZipFile(archive) as z:
            for name in z.namelist():
                if name.endswith(('.dll','llama-server.exe')):
                    z.extract(name,BIN/'vk')
    if not all((BIN/p).exists() for p in ("graph-node","libgraphblas.so.7")):
        subprocess.run([sys.executable,"hydra_binary.py"],check=True)
    for split in ['validation','test']:
        print(split,len(load(split)[1]))

def healthy(port,path):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/{path}",timeout=2) as r:
            return r.status==200
    except OSError:
        return False

def start():
    Path("data").mkdir(exist_ok=True)
    for port,path,cmd in [(9090,"readyz",["wsl.exe","--","sh","node.sh"]),
        (8092,"health",["bin/vk/llama-server.exe","-m","bin/qwen15.gguf","-c","4096","-np","1","--host","127.0.0.1","--port","8092","--device",os.getenv("TRIAL_DEVICE","Vulkan1"),"-ngl","99"])]:
        if healthy(port,path): continue
        log=Path(f"data/service-{port}.log")
        with log.open('w') as f:
            proc=subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(90):
            if healthy(port,path): break
            if proc.poll() is not None: raise RuntimeError(log.read_text(errors="replace")[-800:])
            time.sleep(1)
        else: raise TimeoutError(str(log))

if __name__=="__main__":
    if "start" not in sys.argv: setup()
    start()

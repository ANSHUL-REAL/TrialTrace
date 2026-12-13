"""Bootstrap an x64 Windows/WSL2 or Ubuntu benchmark host with uv."""
import hashlib, subprocess, sys, urllib.request, zipfile, os, time, tarfile
from pathlib import Path
from dataset import load

BIN=Path("bin")
WIN=os.name=="nt"
PY=Path(".venv/Scripts/python.exe" if WIN else ".venv-linux/bin/python")
MINILM="https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main/"
QWEN="https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf"
LLAMA="https://github.com/ggml-org/llama.cpp/releases/download/b13171/llama-b13171-bin-win-vulkan-x64.zip"
LINUX=LLAMA.replace("win-vulkan-x64.zip","ubuntu-x64.tar.gz")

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
        subprocess.run(["uv","venv",str(PY.parent.parent),"--python","3.12"],check=True)
    subprocess.run(["uv","pip","install","--python",str(PY),"-r","requirements.txt"],check=True)
    download(MINILM+"onnx/model_quint8_avx2.onnx","encoder.onnx","b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21")
    download(MINILM+"tokenizer.json","tokenizer.json","be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037")
    download(QWEN,"qwen3.gguf","7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5")
    if not WIN:
        linux_runtime()
    elif not (BIN/"vk/llama-server.exe").exists():
        archive=download(LLAMA,"llama.zip","71436f810fce3195ce5f90603184cc14da31f5401c60d1624ef8c723ff74a0cd")
        with zipfile.ZipFile(archive) as z:
            for name in z.namelist():
                if name.endswith(('.dll','llama-server.exe')):
                    z.extract(name,BIN/'vk')
    if not all((BIN/p).exists() for p in ("graph-node","libgraphblas.so.7")):
        subprocess.run([sys.executable,"hydra_binary.py"],check=True)
    for split in ['validation','test']:
        print(split,len(load(split)[1]))

def linux_runtime():
    if (BIN/"llama-b13171/llama-server").exists():
        return
    archive=download(LINUX,"linux.tar.gz","9dfd06783e12d2d03db426fa77497f380acea847b8b3ce1c24b9d6b11b401e9b")
    with tarfile.open(archive) as tar:
        tar.extractall(BIN,filter="data")

def healthy(port,path):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/{path}",timeout=2) as r:
            return r.status==200
    except OSError:
        return False

def start():
    Path("data").mkdir(exist_ok=True)
    node=(["wsl.exe","--"] if WIN else [])+["sh","node.sh"]
    runtime="bin/vk/llama-server.exe" if WIN else "bin/llama-b13171/llama-server"
    llm=[runtime,"-m","bin/qwen3.gguf","-c","3072","-b","512","-ub","256","-np","1","--host","127.0.0.1","--port","8092"]
    if WIN and os.getenv("TRIAL_DEVICE")!="cpu":
        llm+=["--device",os.getenv("TRIAL_DEVICE","Vulkan1"),"-ngl","99"]
    else:
        llm+=["-ngl","0"]
    for port,path,cmd in [(9090,"readyz",node),(8092,"health",llm)]:
        if healthy(port,path): continue
        log=Path(f"data/service-{port}.log")
        with log.open('w') as f:
            proc=subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW if WIN else 0,start_new_session=not WIN)
        for _ in range(90):
            if healthy(port,path): break
            if proc.poll() is not None: raise RuntimeError(log.read_text(errors="replace")[-800:])
            time.sleep(1)
        else: raise TimeoutError(str(log))

if __name__=="__main__":
    if "start" not in sys.argv: setup()
    start()

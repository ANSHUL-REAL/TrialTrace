"""Official Evidence Inference combined splits. No gold data in retrieval inputs."""
import csv, collections, urllib.request, time
from pathlib import Path

DATA = Path("data")
REV = "a661e8c14f973398380c8865cf2f27a535aaaf6d"
BASE = f"https://raw.githubusercontent.com/jayded/evidence-inference/{REV}/annotations/"

def fetch(name):
    # Upstream's sole zero-byte TXT. The full article is in abstracts/.
    if name=="txt_files/PMC2206488.txt":
        name="abstracts/PMC2206488.abst"
    path = DATA / Path(name).name
    DATA.mkdir(exist_ok=True)
    if not path.exists():
        for attempt in range(4):
            try:
                with urllib.request.urlopen(BASE+name,timeout=40) as res:
                    content = res.read()
                if not content:
                    raise ValueError(name)
                tmp = path.with_suffix(".tmp")
                tmp.write_bytes(content)
                tmp.replace(path)
                break
            except OSError:
                if attempt == 3:
                    raise
                time.sleep(2**attempt)
    return path

def rows(name):
    with fetch(name).open(encoding="utf8", newline="") as f:
        yield from csv.DictReader(f)

def load(split):
    ids = fetch(f"splits/{split}_article_ids.txt").read_text().split()
    assert len(ids)==len(set(ids))
    questions = {p: [] for p in ids}
    labels = collections.defaultdict(list)
    for r in rows("annotations_merged.csv"):
        if r["PMCID"] in questions and r["Valid Label"]=="True":
            labels[r["PromptID"]].append(r)
    gold = {}
    for q in rows("prompts_merged.csv"):
        k=q["PromptID"]
        if k not in labels:
            continue
        votes=collections.Counter(int(a["Label Code"]) for a in labels[k])
        # Deterministic majority, neutral then lower code to resolve ties.
        label=max((0,-1,1),key=lambda x:votes[x])
        spans=[(int(float(a["Evidence Start"])), int(float(a["Evidence End"]))) for a in labels[k]
               if a["Valid Reasoning"]=="True" and a["Evidence Start"] not in ("","-1") and a["Evidence End"]]
        gold[k]=(label,[(l,h) for l,h in spans if 0<=l<h])
        questions[q["PMCID"]].append(q)
    return questions,gold

if __name__=="__main__":
    for s in ["validation","test"]:
        qs,g=load(s)
        print(s,len(qs),len(g),sum(bool(v[1]) for v in g.values()))

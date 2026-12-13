"""Download the papers only, keeping annotations out of indexing."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataset import fetch, load
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("split",choices=['validation','test'])
    p.add_argument("--papers",type=int)
    args=p.parse_args()
    qs,_=load(args.split)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i,path in enumerate(pool.map(fetch,[f'txt_files/PMC{x}.txt' for x in list(qs)[:args.papers] if qs[x]]),1):
            if i%25==0: print(i,path,flush=True)

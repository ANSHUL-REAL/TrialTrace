# TrialTrace

[Open the local homepage](http://127.0.0.1:8765/) · [Test results](results/test2/report.json) · [Prediction ledger](results/test2/ledger.csv)

TrialTrace helps systematic reviewers check a reported comparison against its paper. Choose an intervention, comparator and outcome. Two retrieval methods independently supply the same local model with passages. Inspect the prediction, jump to its source and follow abbreviations back to their definitions. Use this for research review only. No significant difference does not establish equivalence.

[Architecture and verification](ARCHITECTURE.md)

## Measured results

The official Evidence Inference test split yielded 1,224 eligible questions across 334 papers, including 1,218 with usable evidence annotations. All three methods used the same article, three passages and Qwen3 4B. On a Windows laptop with an RTX 3050, all inference ran locally for $0 in API fees per question. Power and hardware costs are excluded.

| Method | Accuracy | Macro F1 | Hit@3 | Half span@3 | Correct + hit | Median | Mean | P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Vector RAG | 57.76% | .578 | 34.65% | 31.77% | 23.07% | 487 ms | 500 ms | 702 ms |
| Section control | 66.99% | .670 | 65.60% | 61.41% | 44.83% | 505 ms | 529 ms | 762 ms |
| TrialTrace | 66.09% | .661 | 83.83% | 79.89% | 57.47% | 633 ms | 1,220 ms | 832 ms |

TrialTrace answered 809 correctly versus 707 for vector RAG. The paired accuracy gain was 8.33 percentage points (95% paper bootstrap interval 5.35 to 11.38). The difference against the section control was −0.90 points (−3.54 to 1.76). TrialTrace retrieved overlapping evidence more often than both controls. Its advantage over the section control was 18.23 points (14.56 to 21.92).

The [matched control](results/test2/ablation.csv) disabled entity and arm links while retaining the other scoring terms. It reached 67.40% accuracy and 83.99% Hit@3. Links changed the ordered context on 235 questions. They fixed 12 answers and broke 28, a net −1.31 percentage points (95% interval −2.31 to −0.26). The evidence difference was −0.16 points (−0.90 to 0.54). The full pipeline beats dense retrieval. These data attribute no aggregate accuracy gain to entity and arm links. Their demonstrated use here is navigating from a result to its definition.

Mean query time includes a 704.99-second outlier. The cause was not verified. Most time was model inference. Mean retrieval took 4.22 ms for the indexed graph and 8.20 ms for MiniLM. Indexing took 218.69 s for the graph and 614.12 s for vector search. Including setup, raw means were 1.399 s and 1.002 s per query. Background work on the laptop and separate measurement windows limit speed comparisons. The source audit checked 11,016 excerpts, and replaying the paper graphs reproduced all 1,224 ordered rankings and their paths.

This follow-up used the same published test split after the first run had been evaluated. Development used 50 validation prompts. The second run reused the first run's vector and section predictions and timings, then ran the revised graph method on every question. The [first graph version](results/test/report.json) scored 65.85% accuracy and 64.53% evidence Hit@3. There is no fresh held-out replication. The 50-question [development run](results/dev2/report.json) and historical Qwen2.5 pilot are separate.

## Demo

1. Open [Study desk](http://127.0.0.1:8765/). Select **Compare document** for the time-to-progression question. The trace receives real events over NDJSON. The two methods run in sequence. Inspect the numbered passages and the retrieval log.
2. Follow **See TTP defined in P24** to read the abbreviation in context. Return to the result in P35. Check the expert annotation, then try disease control rate on the same report. The reader normalizes the sample drug spelling for display. Edit fields shows the original dataset spelling. The expert label is fetched only after the live predictions for a matching example.
3. Open [Evidence library](http://127.0.0.1:8765/review?run=test), choose **Vector wins vs graph**, and show a failure. Open [Benchmark](http://127.0.0.1:8765/review?run=test#benchmark) for both controls, source offsets, cost and latency.
4. Open [Atlas](http://127.0.0.1:8765/atlas) to explore the 64 passages in PMC4815882. The shape is illustrative. Each strand is one passage. Arrow keys navigate and Enter opens the text. The cover engraving on the desk is decorative.

## Reproduce on Windows x64

Prerequisites are Python 3.12, uv, Ubuntu under WSL2 with OpenSSL, and a Vulkan GPU. Allow about 5 GB of free space. The local scripts use PowerShell. Use this repository on a Windows drive visible to WSL.

    python setup_local.py
    .\.venv\Scripts\Activate.ps1
    make test
    make validate
    make eval
    make serve

Open the desk to try a public PDF with selectable text (up to 12 MB and 80 pages), UTF-8 TXT or pasted text. The processed text must have 200–100,000 characters and at most 600 passages. PDF text order may be imperfect, especially in tables or multi-column papers. Check the extracted text. Positions refer to that text. The live service reuses only the last index, keyed by the exact text SHA-256. It retains graph anchors locally. Use public reports only. Leave inference idle during timed runs.

For saved results alone run python viewer.py with the standard library. First access to each paper needs the internet. Live inference requires setup. The atlas uses figure.py with SelfGraph anchors and HydraDB passage links, and illustrative node positions. Geist and Newsreader are bundled with licenses in assets.

The sample opens a case where the methods disagree. Choose Vector wins vs graph to inspect failures too. Click a method, then an excerpt number, then Read in context. Highlighting and expert labels are available only in benchmark review, after inference.

If script activation is disabled, run .venv/Scripts/make.exe directly. The bundled setup installs GNU Make inside the virtual environment. The default GPU is Vulkan1 on the development laptop. Use bin/vk/llama-server.exe --list-devices and set $env:TRIAL_DEVICE='Vulkan0' before setup if the discrete GPU is device 0. Startup downloads versioned dependencies and checksum-checked model files. It extracts graph-node and GraphBLAS from the official linux/amd64 HydraDB 0.5.0 image, without Docker. Do not expose the local plaintext services to the network. Ports 7687, 8443, 9090 and 8092 must be available. The graph store lives in WSL /dev/shm and is rebuilt from the text. No external API key is needed.

make validate runs the first 50 eligible validation prompts in release order. make eval scores all eligible official test prompts and runs both graph versions, both controls and matched link removal. It writes local paired.jsonl files to results/test and results/test2. The latter includes report.json, ablation.json, ledgers, sources.json and a compressed trace without excerpt text. Allow time for thousands of local generations. Each pair is flushed immediately. For an interrupted run on unchanged code and inputs:

    python setup_local.py start
    .venv/Scripts/python.exe evaluate.py --name test --split test --ablate --resume
    .venv/Scripts/python.exe report.py test
    .venv/Scripts/python.exe audit.py test
    .venv/Scripts/python.exe candidate.py test2 test --resume
    .venv/Scripts/python.exe verify_trace.py test2 --graph
    .venv/Scripts/python.exe ablate.py test2

Use `verify_trace.py test2` without `--graph` to check the shipped trace against the pinned corpus and recompute metrics without generating answers. The optional graph replay needs the populated database from the run.

## Data contract

For Ubuntu 24.04 x86-64, install GNU Make, uv, OpenSSL and Python 3.12, then run make setup, make test, make validate and make eval. The Linux route uses a CPU build of llama.cpp and will be slower. Its binary was checked in WSL. Reported timings are Windows Vulkan timings. Windows can select CPU fallback with $env:TRIAL_DEVICE='cpu'. The Python-based runner writes a text-free ledger.csv with one row per prediction, passage offsets and timing. Run audit.py with the run name to check saved outputs against source characters.

[Evidence Inference](https://github.com/jayded/evidence-inference/tree/a661e8c14f973398380c8865cf2f27a535aaaf6d/annotations) by Lehman et al. and DeYoung et al. [Paper](https://arxiv.org/abs/2005.04177). The combined article splits are train_article_ids.txt, validation_article_ids.txt and test_article_ids.txt. We use the merged prompts and annotations, not the v2-only subset. Neither annotations nor question labels enter the index. The benchmark supplies the article identity for each question. This is within-paper evidence selection, not open-corpus retrieval.

Our scoring convention keeps prompts with at least one validated label. Majority vote among valid annotations determines direction, with ties resolved in the order neutral, decreased, increased. This yields 1,237 validation and 1,224 test questions. Of the 449 test article IDs, 334 contain eligible prompts. These are project filtering and scoring rules, not a claim of identity to all third-party conversions. For evidence, use validated reasoning spans with nonempty offsets clipped to text length. The original PMC2206488.txt is empty. Its full text is in the upstream abstracts/PMC2206488.abst file, checked against the annotated offsets. Downloaded papers stay local. Respect each article's terms.

## Retrieval and scoring

* Shared input is original plaintext split by heading and paragraph with SelfGraph chunk_text (105 tokens, 14 overlap). Both search arms see section headings. Quantized MiniLM-L6-v2 encodes each chunk and question using attention-masked mean pooling and cosine similarity. Exact search is practical within a single article.
* Vector takes the three nearest chunks. Flat adds outcome-word overlap and fixed section weights, without a graph.
* SelfGraph NERExtractor (deterministic regex tier) extracts capitalized entities. TrialTrace adds heading and explicit arm anchors and writes passage-to-anchor edges via SelfGraph HydraDBStore. A live Bolt MATCH reads the article's connections. The original graph method expanded six dense seeds. The revised PaperIndex reads adjacency once per paper. It matches long forms to abbreviation anchors, follows them across passages, and combines these links with arm identifiers, inverse-frequency weighted question matching, section scores and statistical language. The graph arm needs no dense embeddings. The matched ablation rebuilds the same ranker from plaintext headings and disables entity and arm links. It reuses answers only for identical ordered passages and measures accuracy and evidence alone. The graph is a mention index. It does not establish causal relationships or automatically verify all comparators.
* All arms supply three original chunks, ordered by score, to one local Qwen3-4B Q4_K_M server with the same prompt, constrained three-way decoding, temperature 0 and a 3,072-token context. Actual input lengths vary. The first run alternates method order. All runs warm up the model.
* Accuracy and macro F1 use all eligible questions. Evidence Hit@3 needs at least one character of overlap with any valid span in any retrieved chunk. Half-span coverage requires one excerpt covering at least half of a valid span. Correct with overlap requires both accuracy and any overlap. Neither proves entailment. The paired 95% percentile intervals resample whole articles 5,000 times with seed 17.
* Query time covers retrieval and local generation, including embedding for vector methods. PaperIndex graph reads count toward index setup. Indexing is reported separately and amortized by question. Downloads and warmup are excluded. API spend is zero for local inference. Electricity and hardware depreciation are unpriced. Timings vary by machine.
* A positive difference versus vectors alone does not prove the value of graph expansion. Inspect the comparison against flat as well.

## Intended buyer

A systematic review consultancy double-checking extractions before delivering a report. Pilot one review with two reviewers, then compare minutes per verified finding, corrections and missed outcomes with their usual workflow. An initial $99 per review is a pricing hypothesis. There is no claim of customer validation.

The development WSL node reported a background compaction cleanup warning for the local filesystem store. It returned the requested query results and the source audit passed. Treat this configuration as a disposable benchmark node, not durable production storage.

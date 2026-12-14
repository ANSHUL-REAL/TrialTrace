# TrialTrace

**Check a clinical trial finding against the exact passage that supports it.**

[Open the interactive demo](https://anshul-real.github.io/TrialTrace/) · [Watch the 1:58 film](https://anshul-real.github.io/TrialTrace/#/film) · [Explore the benchmark](https://anshul-real.github.io/TrialTrace/#/benchmark) · [Architecture](ARCHITECTURE.md)

[![Three trials. One drug. Do the findings disagree? Watch the TrialTrace demo.](docs/cover.jpg)](https://anshul-real.github.io/TrialTrace/#/film)

## The problem

A systematic reviewer sees three papers that mention the same drug. One measures nerve pain, another compares nasal sprays, and a third studies a respiratory outcome. A search can find all three. The reviewer still needs to establish whether the papers answer the same question.

TrialTrace helps the reviewer make that decision. Start with the intervention, comparator and outcome. Follow shared terms to the passages behind each prediction. Check the comparison in context, mark exclusions and export a report with citations and reviewer notes.

### Follow the film in your browser

1. Open the [workspace](https://anshul-real.github.io/TrialTrace/#/workspace). Choose **Load the film question**, **Extract fields**, then **Compare studies**.
2. Follow **pain** to a study. Choose **Read in context**. Check whether discomfort from a spray and pain during a procedure are the same outcome.
3. Select **Needs checking**, add a note and export the report. Notes and saved reports stay in your browser.
4. Open the [study desk](https://anshul-real.github.io/TrialTrace/#/live) and choose **Compare document**. Check disease control against the expert label. Follow the numbered citations and open the [benchmark](https://anshul-real.github.io/TrialTrace/#/benchmark).

**Live inference** uses the temporary demo server. When it is unavailable, **Recorded replay** restores the film examples with original timings. New questions require a running server. The browser fetches the original papers from the pinned Evidence Inference release. Only use public questions. Run locally to upload documents.

## What changes for a reviewer

| Review task | How TrialTrace handles it |
| --- | --- |
| Check which groups were compared | Edit the extracted comparison before running inference. |
| Follow a term across studies | SelfGraph extracts passages and named entities. HydraDB stores links to terms, sections and trial groups. Open linked passages even when they fall outside the model’s top three. |
| Investigate opposite predictions | Inspect differences in procedure, population and endpoint. Missing evidence and mixed significance get distinct flags. |
| Hand off a decision | Export HTML or JSON with source offsets, review decisions, notes and document hashes. |

## Measured against vector RAG

On 1,224 eligible questions from 334 papers, TrialTrace answered **206 more questions correctly** than MiniLM vector retrieval. Both methods supplied three passages from the same paper to the same local Qwen3 4B model.

| Metric | TrialTrace | Vector RAG |
| --- | ---: | ---: |
| Answer accuracy | **76.88%** | 60.05% |
| Evidence Hit@3 | **83.83%** | 34.65% |
| Correct with evidence overlap | **67.16%** | 25.70% |
| Mean query time | 562 ms | 512 ms |
| API fees per question | $0 | $0 |

Evidence Hit@3 counts any overlap with an expert annotation on the 1,218 scorable questions. The test measures within-paper evidence retrieval and direction classification. Cross-paper comparison remains a review aid. The full pipeline beat both vector search and the section-aware control. Disabling entity and group links alone yielded 76.96% accuracy, so their independent accuracy benefit is unproven. The revised reader was evaluated on an already used split. Timings combine saved retrieval and new generation, excluding indexing. Power and hardware are unpriced.

[Full report](results/test3/report.json) · [Prediction ledger](results/test3/ledger.csv) · [Link removal experiment](results/test3/ablation.json) · [Source verification](results/test3/sources.json) · [Captions](docs/demo.srt)

## Who would use it

A systematic review consultancy can use TrialTrace as a second check before delivering an evidence table. A pilot would compare review time per verified finding, missed outcomes and corrections against the team's current workflow. Clinical interpretation stays with the reviewer.

Built for the **HydraDB Prove It Hackathon** with [HydraDB](https://github.com/hydra-db/hydradb) and [SelfGraph](https://github.com/hydra-db/selfgraph). Research use only.

## Run TrialTrace

For a quick look at saved results, run `python viewer.py` from the project directory with Python 3.12. Open [localhost:8765](http://127.0.0.1:8765/). For live inference, follow the [Windows setup](#reproduce-on-windows-x64) or [Linux setup](#data-contract) below.

### Multi-paper workspace

Open [Workspace](http://127.0.0.1:8765/workspace) with the local server, HydraDB and Qwen3 running. Choose **Load 3 sample trials** or add public PDF and TXT files. Each comparison accepts up to eight selected studies, with at most 100,000 extracted characters and 600 passages per study. Name a project to keep reviews separate.

1. Ask a comparison question, for example “Did lidocaine reduce pain compared with placebo?” Choose **Extract fields** and correct the intervention, comparator and outcome as needed. The sample pre-fills all three. The reader supports comparison questions, not unrestricted clinical advice.
2. Choose **Compare studies**. Inspect the shared terms and click a study to expand its linked passages. Select a passage to see the exact text in context. Look for missing outcomes, other arms, and differences in route, setting and population.
3. Mark each finding as supported, excluded or needing a check. Add reviewer notes. The saved reports list reopens the question, evidence and decisions. Export a standalone HTML report for printing to PDF, or JSON with source hashes, offsets and graph references.

The sample contains three distinct trial settings. Opposing model predictions flag a pair for inspection. They do not establish that the papers disagree about the same clinical question. The measured accuracy below is for within-paper retrieval and direction classification only. Cross-study screening, free-text parsing and review flags have not been benchmarked.

The app stores project text and reports in IndexedDB for this browser profile and origin. Use the same hostname when returning. Clearing site data removes local projects. The server receives selected texts during analysis. HydraDB retains graph terms and relationships. Export important reviews and use public documents only.

## Measured results

The official Evidence Inference test split yielded 1,224 eligible questions across 334 papers, including 1,218 with usable evidence annotations. All three methods used the same article, three passages and Qwen3 4B. On a Windows laptop with an RTX 3050, all inference ran locally for $0 in API fees per question. Power and hardware costs are excluded.

| Method | Accuracy | Macro F1 | Hit@3 | Half span@3 | Correct + hit | Median | Mean | P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Vector RAG | 60.05% | .591 | 34.65% | 31.77% | 25.70% | 486 ms | 512 ms | 759 ms |
| Section control | 72.71% | .724 | 65.60% | 61.41% | 50.25% | 510 ms | 535 ms | 775 ms |
| TrialTrace | 76.88% | .764 | 83.83% | 79.89% | 67.16% | 524 ms | 562 ms | 836 ms |

TrialTrace answered 941 correctly versus 735 for vector RAG. The paired accuracy gain was 16.83 percentage points (95% paper bootstrap interval 13.34 to 20.54). The difference against the section control was +4.17 points (+1.73 to +6.66). TrialTrace retrieved overlapping evidence more often than both controls. Its advantage over the section control was 18.23 points (14.56 to 21.92).

The [matched control](results/test3/ablation.csv) used the same scoring weights with entity and trial-group links disabled. Accuracy was 76.96% and Hit@3 was 83.99%. Links changed the ordered context on 235 questions, correcting 12 answers and losing 13. The paired accuracy difference was −0.08 percentage points (95% interval −0.88 to +0.74). The graph provides navigable source paths. The data do not establish a separate accuracy advantage from the links.

The revised reader asks the model to check the endpoint, time point, direction and between-group significance explicitly. On the same 50 validation questions used for development, graph accuracy rose from 64% to 84%. The full follow-up revisited an already evaluated official test split. It used the same ordered passages as [version two](results/test2/report.json) and fresh generations for all three methods. The earlier reader scored 66.09% graph accuracy and 57.47% correct with overlap. No fresh held-out replication is claimed. The original [version one](results/test/report.json) graph scored 65.85% accuracy and 64.53% evidence Hit@3.

Each query time adds the saved retrieval measurement to the revised generation measurement. Mean retrieval was 4.22 ms for the indexed graph and 8.20 ms for MiniLM. Indexing took 218.69 s for the graph and 614.12 s for vector search. Including setup, means were 0.741 s and 1.014 s per question. Interrupted questions were retried from the last complete row. Times describe successful attempts and exclude downtime. Occasional browser tests also used the model. The [source manifest](results/test3/sources.json) covers 11,016 excerpts.

## Demo

1. Start on [Overview](http://127.0.0.1:8765/) and explore the three source quotations. Open [Study desk](http://127.0.0.1:8765/live). Select **Compare document** for the time-to-progression question. The trace receives real events over NDJSON. The two methods run in sequence. Inspect the numbered passages and the retrieval log.
2. The revised reader can miss this time-to-progression question even with the relevant passage. Inspect the expert label. Follow **See TTP defined in P24** to read the abbreviation in context. Return to the result in P35. Check the expert annotation, then try disease control rate on the same report for a graph win over vector RAG. The reader normalizes the sample drug spelling for display. Edit fields shows the original dataset spelling. The expert label is fetched only after the live predictions for a matching example.
3. Open [Evidence library](http://127.0.0.1:8765/review?run=test), choose **Vector wins vs graph**, and show a failure. Open [Benchmark](http://127.0.0.1:8765/benchmark) for both controls, source offsets, cost and latency.
4. Open [Atlas](http://127.0.0.1:8765/atlas) to explore the 64 passages in PMC4815882. The shape is illustrative. Each strand is one passage. Arrow keys navigate and Enter opens the text. The cover engraving on the desk is decorative.

## Live demo server

For a supervised demo, run HydraDB and Qwen3 as described below. Start a temporary HTTPS tunnel with `cloudflared tunnel --url http://127.0.0.1:8766`. In a second terminal run `python public_server.py HOSTNAME` with the assigned hostname only, without the scheme or path. Wait for the model, graph indexes and encoder to warm up, then open the HTTPS address in a browser. The address expires when the tunnel ends. Keep the host awake and stop both processes after the demo.

The workspace accepts new questions about three published studies. The study desk compares retrieval methods on PMC4815882. Each request sends paper IDs or uses the fixed desk article. The server reuses indexes and runs fresh predictions. The evidence library and benchmark display archived runs. Use public research questions only. The host and tunnel process requests, and the browser stores projects. Run the local version on port 8765 to import papers.

The public process binds to loopback on 8766 and limits request size, connections and inference requests. It handles one inference job at a time. Keep the local viewer, model and database ports private. For unattended hosting, use a dedicated machine with managed access and per-client quotas.

The Pages client uses a time-limited endpoint in `assets/showcase.js`. To rotate it, update the endpoint and expiry, run `python build_demo.py`, and publish the generated docs. The public server allows the Pages origin for inference. To refresh the desk replays, run `python capture_desk.py` while the local viewer is running. It records both comparisons without copying article text.

## MacBook and browser access

From the extracted project directory, run `python3 viewer.py` with Python 3.12 and open [TrialTrace](http://127.0.0.1:8765/). This works as a saved-results viewer with the standard library. Internet access is needed for first-time article retrieval. The native model and database bootstrap currently targets Windows with WSL or Linux x64. For a live Mac browser demo, run the full stack on a configured host and forward port 8765 over an authorized SSH connection (`ssh -N -L 8765:127.0.0.1:8765 user@host`). Keep the model and database private. The Mac then uses the same localhost URL. No hosted service is included.

Browser checks used Chrome, Firefox and Playwright WebKit on Windows, including 1280 × 800 and 1440 × 900 layouts. Native Safari on macOS remains unverified.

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

make validate runs the first 50 eligible validation prompts in release order. make eval scores all eligible official test prompts and runs both graph versions, both controls and matched link removal. It writes local paired.jsonl files to results/test, results/test2 and results/test3. The latter includes report.json, ablation.json, ledgers, sources.json and a compressed trace without excerpt text. Allow time for thousands of local generations. Each pair is flushed immediately. For an interrupted run on unchanged code and inputs:

    python setup_local.py start
    .venv/Scripts/python.exe evaluate.py --name test --split test --ablate --resume
    .venv/Scripts/python.exe report.py test
    .venv/Scripts/python.exe audit.py test
    .venv/Scripts/python.exe candidate.py test2 test --resume
    .venv/Scripts/python.exe verify_trace.py test2 --graph
    .venv/Scripts/python.exe ablate.py test2
    .venv/Scripts/python.exe reader_eval.py --resume
    .venv/Scripts/python.exe verify_trace.py test3 --graph
    .venv/Scripts/python.exe ablate.py test3

Use `verify_trace.py test3` without `--graph` to check the shipped trace against the pinned corpus and recompute metrics without generating answers. The optional graph replay needs the populated database from the run.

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

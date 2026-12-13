# TrialTrace

Compare published trial results against their source paragraphs. This is a literature review prototype, not a treatment recommendation. It classifies the direction of a reported difference. Review evidence before using a result. "No significant difference" does not establish equivalence.

## Reproduce on Windows x64

Prerequisites are Python 3.12, uv, Ubuntu under WSL2 with OpenSSL, and a Vulkan GPU. Allow about 5 GB of free space. The local scripts use PowerShell. Use this repository on a Windows drive visible to WSL.

    python setup_local.py
    .\.venv\Scripts\Activate.ps1
    make test
    make validate
    make eval
    make serve

Open [Evidence review](http://127.0.0.1:8765/) for the saved comparison workspace or [New review](http://127.0.0.1:8765/live) to paste a published trial or load a UTF-8 text file. The local server does not parse PDFs. The example uses validation prompt 5228 after make validate. To inspect results while a run is underway, start make serve in another terminal and refresh the selected split. For clean latency measurements, leave the live model idle during evaluation. The host keeps the most recent inference context in memory and local graph anchors in WSL. Use only public research reports.

The sample opens a case where the methods disagree. Choose Vector wins vs graph to inspect failures too. Click a method, then an excerpt number, then Read in context. Highlighting and expert labels are available only in benchmark review, after inference.

If script activation is disabled, run .venv/Scripts/make.exe directly. The bundled setup installs GNU Make inside the virtual environment. The default GPU is Vulkan1 on the development laptop. Use bin/vk/llama-server.exe --list-devices and set $env:TRIAL_DEVICE='Vulkan0' before setup if the discrete GPU is device 0. Startup downloads versioned dependencies and checksum-checked model files. It extracts graph-node and GraphBLAS from the official linux/amd64 HydraDB 0.5.0 image, without Docker. Do not expose the local plaintext services to the network. Ports 7687, 8443, 9090 and 8092 must be available. The graph store lives in WSL /dev/shm and is rebuilt from the text. No external API key is needed.

make validate runs the first 50 eligible validation prompts in release order. make eval scores all eligible official test prompts and writes results/test/paired.jsonl, metrics.json and report.json. Each pair is flushed immediately. For an interrupted run on unchanged code and inputs:

    python setup_local.py start
    .venv/Scripts/python.exe evaluate.py --name test --split test --ablate --resume
    .venv/Scripts/python.exe report.py test

## Data contract

For Ubuntu 24.04 x86-64, install GNU Make, uv, OpenSSL and Python 3.12, then run make setup, make test, make validate and make eval. The Linux route uses a CPU build of llama.cpp and will be slower. Its binary was checked in WSL. Reported timings are Windows Vulkan timings. Windows can select CPU fallback with $env:TRIAL_DEVICE='cpu'. The Python-based runner writes a text-free ledger.csv with one row per prediction, passage offsets and timing. Run audit.py with the run name to check saved outputs against source characters.

[Evidence Inference](https://github.com/jayded/evidence-inference/tree/a661e8c14f973398380c8865cf2f27a535aaaf6d/annotations) by Lehman et al. and DeYoung et al. [Paper](https://arxiv.org/abs/2005.04177). The combined article splits are train_article_ids.txt, validation_article_ids.txt and test_article_ids.txt. We use the merged prompts and annotations, not the v2-only subset. Neither annotations nor question labels enter the index. The benchmark supplies the article identity for each question. This is within-paper evidence selection, not open-corpus retrieval.

Our scoring convention keeps prompts with at least one validated label. Majority vote among valid annotations determines direction, with ties resolved in the order neutral, decreased, increased. This yields 1,237 validation and 1,224 test questions. Of the 449 test article IDs, 334 contain eligible prompts. These are project filtering and scoring rules, not a claim of identity to all third-party conversions. For evidence, use validated reasoning spans with nonempty offsets clipped to text length. The original PMC2206488.txt is empty. Its full text is in the upstream abstracts/PMC2206488.abst file, checked against the annotated offsets. Downloaded papers stay local. Respect each article's terms.

## Retrieval and scoring

* Shared input is original plaintext split by heading and paragraph with SelfGraph chunk_text (105 tokens, 14 overlap). Both search arms see section headings. Quantized MiniLM-L6-v2 encodes each chunk and question using attention-masked mean pooling and cosine similarity. Exact search is practical within a single article.
* Vector takes the three nearest chunks. Flat adds outcome-word overlap and fixed section weights, without a graph.
* SelfGraph NERExtractor (deterministic regex tier) extracts capitalized entities. TrialTrace adds heading and explicit arm anchors and writes passage-to-anchor edges via SelfGraph HydraDBStore. A live Bolt MATCH reads the article's connections. Python expands from six semantic seeds through shared named entities, with acronym, arm and section weights. The graph is a mention index. It does not establish causal relationships or automatically verify all comparators.
* All arms supply three original chunks, ordered by score, to one local Qwen3-4B Q4_K_M server with the same prompt, constrained three-way decoding, temperature 0 and a 3,072-token context. Actual input lengths vary. Alternating arm order and a warmup reduce timing bias.
* Accuracy and macro F1 use all eligible questions. Evidence Hit@3 needs at least one character of overlap with any valid span in any retrieved chunk. Correct with overlap requires both accuracy and that overlap. Neither proves entailment. The paired 95% percentile intervals resample whole articles 5,000 times with seed 17.
* Time covers query embedding, retrieval, graph read where applicable and local generation. Indexing is reported separately and amortized by question. Downloads and warmup are excluded. API spend is zero for local inference. Electricity and hardware depreciation are unpriced. Timings vary by machine.
* A positive difference versus vectors alone does not prove the value of graph expansion. Inspect the comparison against flat as well.

## Intended buyer

A systematic review consultancy double-checking extractions before delivering a report. Pilot one review with two reviewers, then compare minutes per verified finding, corrections and missed outcomes with their usual workflow. An initial $99 per review is a pricing hypothesis. There is no claim of customer validation.

# TrialTrace data flow

The user supplies a paper and a comparison. Each method returns a predicted direction and the three excerpts it used. The reviewer's job is to check which comparison the authors actually reported.

```mermaid
flowchart TD
    A[Public paper text] --> B[SelfGraph passages with offsets]
    B --> C[SelfGraph regex entities and trial anchors]
    C --> D[(HydraDB via Bolt)]
    D -->|Read each paper once| E[PaperIndex]
    B --> F[MiniLM normalized passage vectors]
    Q[Intervention, comparator, outcome] --> E
    Q --> F
    E -->|Section, arm, entity and abbreviation paths| G[Top three original excerpts]
    F -->|Cosine ranking| H[Top three original excerpts]
    G --> I[Local Qwen3 4B]
    H --> I
    I --> J[Predictions, citations and timings]
    J --> K[Scoring and source audit]
    L[Validated labels and evidence spans] --> K
```

## Where the graph helps

In validation prompt 5226, P24 connects the long form “time to progression” to TTP. HydraDB supplies the passage memberships for that anchor. PaperIndex follows it to P35 and P36, which describe the endpoint using the short form. The source reader lets the reviewer open the definition and the results. Another prompt, 5228, can be retrieved using section and outcome terms alone. A graph improvement on one example does not establish an aggregate gain. See the [matched experiment](results/test3/ablation.json).

## Boundaries

| Responsibility | Implementation | Check |
| --- | --- | --- |
| Fix the input | dataset.py | Pinned release, article IDs and validated labels |
| Build graph | engine.py | One article namespace, stable passage and anchor IDs |
| Read graph | pipeline.py | Reject missing sections and unknown passage IDs |
| Rank | ranking.py | Query fields, section scores, term weights, statistics and links |
| Read excerpts | pilot.py and reader_eval.py | Same Qwen prompt, seed, decoding grammar and three-way vocabulary |
| Compare | candidate.py and ablate.py | Reuse controls, then remove links with text weights fixed |
| Audit | audit.py and verify_trace.py | Match labels, offsets, content hashes, aggregate scores and optional graph replay |
| Review | live.py and viewer.py | Local event stream, one active comparison and last-paper cache |

The graph stores passage identifiers and anchors. A mention link is evidence of co-occurrence only. Article text is resolved by offsets. In the study desk, SHA-256 identifies each exact input and the live model is invoked for every comparison, including a cache hit. API fees are zero for local inference. Indexing, model processing and retrieval have separate timers.

## Review constraints

The revised prompt asks Qwen to identify the endpoint and between-group significance before choosing the direction. The model must choose one of three directions. It can choose a label even if evidence is missing. Prediction agreement is not a confidence score. An evidence hit can be incidental. Human reviewers should check the intervention, comparator, time point, outcome and reported significance before recording a finding. The benchmark assumes the question's article is known. It does not measure literature search, patient decisions, or the reliability of arbitrary PDF extraction.

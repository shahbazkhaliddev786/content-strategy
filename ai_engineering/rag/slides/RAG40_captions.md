Status: draft (24 Dec: two revise verdicts, fixes applied; 25 Dec: fresh review passed, optional fixes applied to the Facebook caption and a tweet count label)

## LinkedIn

For choosing an ANN index: start from HNSW when the index fits in RAM, and move to IVF-PQ with re-scoring when memory is the limit.
A benchmark of all five on the same 341,918 vectors points that way.

All five were tuned toward recall@10 of 0.9, and IVF-PQ stopped at 0.85 (Faiss 1.16.1, scann 1.4.2, one CPU thread). Time per query landed between 0.22 ms for ScaNN and 2.5 ms for LSH. Memory spread wider: 43 bytes a vector in the IVF-PQ index (full vectors kept in another store for re-scoring), about 1,470 in HNSW.

From the cheat sheet:
→ Fits in RAM: HNSW, tune ef_search
→ Fast rebuilds and deletes: IVF (11 s to build here; HNSW took 109 s)
→ RAM is the limit: IVF-PQ, re-score the top 100 with the full vectors

The Faiss wiki says the same about memory: "If memory is a concern, then compressed vectors can be used (with IndexIVFPQ)."

Word vectors stand in for chunk embeddings here, so run the same test on your own vectors at your target scale.

If you moved off HNSW, what pushed you: memory, build time or deletes?

Tomorrow: the knobs, build-time vs. query-time tuning

#AIEngineering #RAG #VectorSearch

## Instagram

For choosing an ANN index: start from HNSW when the index fits in RAM, and move to IVF-PQ with re-scoring when memory is the limit.
A benchmark of all five on the same 341,918 vectors points that way.

All five were tuned toward recall@10 of 0.9, and IVF-PQ stopped at 0.85 (Faiss 1.16.1, scann 1.4.2, one CPU thread). Time per query landed between 0.22 ms for ScaNN and 2.5 ms for LSH. Memory spread wider: 43 bytes a vector in the IVF-PQ index (full vectors kept in another store for re-scoring), about 1,470 in HNSW.

From the cheat sheet:
→ Fits in RAM: HNSW, tune ef_search
→ Fast rebuilds and deletes: IVF (11 s to build here; HNSW took 109 s)
→ RAM is the limit: IVF-PQ, re-score the top 100 with the full vectors

The Faiss wiki says the same about memory: "If memory is a concern, then compressed vectors can be used (with IndexIVFPQ)."

Word vectors stand in for chunk embeddings here, so run the same test on your own vectors at your target scale.

If you moved off HNSW, what pushed you: memory, build time or deletes?

Tomorrow: the knobs, build-time vs. query-time tuning

#AIEngineering #RAG #VectorSearch #VectorDatabase #HNSW

## Facebook

For choosing an ANN index: start from HNSW if the index fits in RAM, and move to IVF-PQ with re-scoring when memory is the limit.
On 341,918 vectors, the IVF-PQ index used 43 bytes a vector at recall@10 of 0.85 (full vectors kept elsewhere for re-scoring), and HNSW about 1,470 at 0.91.

If you moved off HNSW, what pushed you: memory, build time or deletes?

#RAG #VectorSearch

## X thread

Tweet 1 (238 chars):
Choosing an ANN index: start from HNSW when it fits in RAM. Move to IVF-PQ with re-scoring when memory is the limit.

At recall@10 near 0.9 on 341,918 vectors, all five ran 0.22 to 2.5 ms a query. Index memory: 43 to 1,472 bytes a vector.

Tweet 2 (215 chars):
Time per query near that recall, one CPU thread:
ScaNN 0.22 ms
HNSW 0.42
IVF-PQ 0.82 (recall 0.85)
IVF 1.56
LSH 2.53
Full scan 2.80

Faiss IndexLSH compares the query with every code, so it ran close to a full scan.

Tweet 3 (221 chars):
IVF-PQ, LSH and ScaNN re-score a top 100 with the full vectors. IVF-PQ codes alone gave recall@10 of 0.49; with re-scoring, 0.85.

The 43 bytes a vector leave out those full vectors. Keep them on disk or in another store.

Tweet 4 (229 chars):
Build time on one thread: LSH 4 s, IVF 11 s, ScaNN 38 s, IVF-PQ 97 s, HNSW 109 s. Faiss's HNSW index raises "remove_ids not implemented".

If you moved off HNSW, what pushed you: memory, build time or deletes?

#RAG #VectorSearch

## Document title

Which ANN index, when? HNSW vs IVF vs PQ vs LSH vs ScaNN | RAG series

## hooks_log row

| RAG #40 | Five ANN indexes tuned to recall@10 near 0.9 took 0.22 to 2.5 ms a query. Memory split them: 43 bytes a vector in the IVF-PQ index, about 1,470 in HNSW. | For choosing an ANN index: start from HNSW when the index fits in RAM, and move to IVF-PQ with re-scoring when memory is the limit. | C (checklist preview) |

## Caption shape

C (checklist preview): the problem → 3 lines from the decision rule → question.

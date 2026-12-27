Status: draft (26 Dec and 27 Dec: two revise verdicts each day, fixes from all four applied; not posted)

## LinkedIn

Tuning the index (HNSW): ef_search is the only main setting you can change per query, with no rebuild.
M and ef_construction are baked in when the graph is built.

On 341,918 vectors in Faiss 1.16.1, raising ef_search on one graph (M=32) took recall@10 from 0.79 to 0.98, while time per query went from 0.11 ms to 1.80 ms.

The build knobs decide how much recall each ef_search buys. A graph built with M=8 reached 0.86 at ef_search 512. At M=16, raising ef_construction from 40 to 200 lifted recall at ef_search 64 from 0.82 to 0.91, at the same memory and about 5× the build time.

Settle M and ef_construction once, then sweep ef_search on held-out queries until recall meets your target.

Which HNSW setting did you end up changing first in production, and what pushed you to it?

Tomorrow: choosing a vector database

#AIEngineering #RAG #HNSW

## Instagram

Tuning the index (HNSW): ef_search is the only main setting you can change per query, with no rebuild.
M and ef_construction are baked in when the graph is built.

On 341,918 vectors in Faiss 1.16.1, raising ef_search on one graph (M=32) took recall@10 from 0.79 to 0.98, while time per query went from 0.11 ms to 1.80 ms.

The build knobs decide how much recall each ef_search buys. A graph built with M=8 reached 0.86 at ef_search 512. At M=16, raising ef_construction from 40 to 200 lifted recall at ef_search 64 from 0.82 to 0.91, at the same memory and about 5× the build time.

Settle M and ef_construction once, then sweep ef_search on held-out queries until recall meets your target.

Which HNSW setting did you end up changing first in production, and what pushed you to it?

Tomorrow: choosing a vector database

#AIEngineering #RAG #HNSW #VectorSearch #VectorDatabase

## Facebook

Tuning the index: ef_search is the one HNSW knob you can change per query without a rebuild. On one graph it took recall@10 from 0.79 to 0.98.
M and ef_construction are fixed at build time and decide how much recall each ef_search buys.

Which HNSW setting did you change first?

#RAG #HNSW

## X thread

Tweet 1 (219 chars):
Tuning the index (HNSW): of its three main settings, only ef_search changes per query, with no rebuild. On 341,918 vectors it took recall@10 from 0.79 to 0.98 on one graph. M and ef_construction are fixed at build time.

Tweet 2 (187 chars):
Query time paid for it: 0.11 ms at ef_search 16, 0.30 ms at 64, 1.80 ms at 512 (Faiss 1.16.1, one thread). Each doubling added 60–90% to the time; recall gains shrank from +0.07 to +0.02.

Tweet 3 (247 chars):
Build knobs decide what each ef_search buys. A graph with M=8 reached only 0.86 at ef_search 512, the highest tested. At M=16, ef_construction 200 instead of 40 lifted recall at ef_search 64 from 0.82 to 0.91: same memory, about 5× the build time.

Tweet 4 (213 chars):
Tuning order: pick M from your memory budget, raise ef_construction as far as build time allows, then sweep ef_search on held-out queries to your recall target.

Which HNSW setting did you change first? #RAG #HNSW

## Document title

Tuning an HNSW index: build-time vs. query-time knobs | RAG series

## hooks_log row

| RAG #41 | Of HNSW's three main settings, only ef_search changes without a rebuild. On one graph it moved recall@10 from 0.79 to 0.98; an M=8 graph reached only 0.86 by ef_search 512. | Tuning the index (HNSW): ef_search is the only main setting you can change per query, with no rebuild. | B (claim) |

## Caption shape

B (claim): one verified claim (ef_search moved recall@10 from 0.79 to 0.98 with no rebuild) → the build knobs in 2 lines → question.

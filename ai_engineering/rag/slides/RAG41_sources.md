# RAG #41 sources: Tuning the index (HNSW build-time vs. query-time knobs)

- **Data:** same as RAG #34–#40: 342,918 word vectors (300 numbers) from spaCy `en_core_web_lg` 3.8.0, L2-normalized, inner product; 1,000 held out as queries with numpy `default_rng(0)`, 341,918 indexed. They stand in for chunk embeddings.
- **Library:** faiss-cpu 1.16.1, `IndexHNSWFlat(300, M, METRIC_INNER_PRODUCT)`; four graphs: M=8/16/32 at `efConstruction` 40, and M=16 at `efConstruction` 200. Built with 2 OpenMP threads (build seconds); searched with 1 thread, 1,000 queries in one batch, `SearchParametersHNSW(efSearch=16…512)` passed per call (total seconds = ms per query). Recall@10 against `IndexFlatIP` full-scan top 10.
- **Measured (run 26 Dec 2026, re-run by RAG41_verify.py):**
  - M=32/ef_c 40: ef_search 16→512 gave recall@10 0.79, 0.86, 0.91, 0.94, 0.96, 0.98 at 0.11, 0.18, 0.30, 0.52, 0.98, 1.80 ms.
  - At ef_search 512: M=8 0.86 (0.94 ms), M=16 0.94 (1.18 ms), M=32 0.98 (1.80 ms). M=8 at ef_search 64: 0.71.
  - Bytes per vector (saved index size / 341,918): 1,281 / 1,344 / 1,472 for M=8/16/32; build 15 / 19 / 33 s.
  - M=16 at ef_search 64: ef_c 40 → 0.82 (19 s build), ef_c 200 → 0.91 (99 s build), both 1,344 bytes a vector.
  - Lowest ef_search tested reaching 0.9: M=16/40 → 256 (0.60 ms); M=32/40 → 64 (0.30 ms); M=16/200 → 64 (0.23 ms); M=8 not reached by 512.
- **Faiss facts checked in the installed library:** `IndexHNSWFlat` defaults `efConstruction` 40, `efSearch` 16; `hnsw.nb_neighbors(0)` = 2×M, upper levels M; links stored as int32 (`storage_idx_t`, 4 bytes); a per-call `SearchParametersHNSW` leaves the index's `efSearch` unchanged.
- **pgvector:** docs 0.8.3 (https://access.crunchydata.com/documentation/pgvector/0.8.3/pdf/pgvector.pdf), quoted in RAG35_sources.md: "Results are limited by the size of the dynamic candidate list (hnsw.ef_search), which is 40 by default"; iterative scans (0.8.0+) are off by default. `SET LOCAL` scope (current transaction) is standard PostgreSQL GUC behavior. The pgvector GitHub README could not be fetched this run (page fetch needed approval).
- **Teaser engines:** pgvector (m, ef_construction, hnsw.ef_search), Qdrant (m, ef_construct, hnsw_ef), Weaviate (maxConnections, efConstruction, ef), Milvus (M, efConstruction, ef): from each project's documentation as known; re-check before posting.
- **Review, 26 Dec:** 1st review revise ("only one knob" overclaim, pgvector iterative-scan caveat, Inside item promised an Instagram-hidden slide); 2nd review revise ("Every HNSW engine exposes these knobs" overclaim, hook wording "stayed at 0.86", caption line 1 contradicted the tuning order). Fixes from both applied; not posted.

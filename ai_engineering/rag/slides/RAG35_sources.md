# RAG #35 (format v3): sources (not posted)

Every example output on the slides is real. `RAG35_verify.py` re-runs each one and checks the slide and caption text against it.

- **Data:** same as RAG #34: 342,918 word vectors (300 numbers) from spaCy `en_core_web_lg` 3.8.0, L2-normalized, inner product; 1,000 held out as queries with numpy `default_rng(0)`, 341,918 indexed. They stand in for chunk embeddings.
- **Faiss 1.16.1** (faiss-cpu), one thread: `IndexHNSWFlat(300, 32, METRIC_INNER_PRODUCT)`, `efConstruction` 40 and `efSearch` 16 read from a fresh index. Comparisons: `hnsw_stats.ndis`. IVF: `IVF1024,Flat`, `nprobe` 32, same as RAG #34.
- **Recall@10 / comparisons:** ef 16: 0.7936 / 762; 40: 0.8808 / 1,311; 64: 0.9075 / 1,801; 128: 0.9406 / 3,008; 256: 0.9642 / 5,241.
- **Walks ("zebra", "truthful", 384 of 1,000):** a greedy one-candidate search re-implemented in the verify script over the links Faiss stored. Faiss itself searches layer 0 with a candidate list.
- **Layers, link lengths:** read from the built index (`levels`, `neighbors`). Mean link similarity falls with each layer up.
- **Memory:** serialized index size minus vector bytes: about 272 bytes per vector at 300, 768 and 1,536 dimensions (M = 32). 768 and 1,536 use 3,000 random vectors.
- **Timings** (median per query, vary by run): HNSW at 64 0.4 to 0.5 ms, IVF 1 to 1.9 ms, exact about 30 ms; builds about 100 s and 10 s.
- **pgvector 0.6.0** on PostgreSQL 16 (Ubuntu apt): first 50,000 vectors, default HNSW index, `vector_cosine_ops`. `LIMIT 100` gave 40 rows; with `hnsw.ef_search = 100`, 100 rows; `WHERE id % 10 = 0 ... LIMIT 10` gave 1 row for this query.
- **pgvector docs, 0.8.3** (https://access.crunchydata.com/documentation/pgvector/0.8.3/pdf/pgvector.pdf): "Results are limited by the size of the dynamic candidate list (hnsw.ef_search), which is 40 by default"; "With approximate indexes, filtering is applied after the index is scanned"; iterative scans added in 0.8.0 and scan until enough results are found or `hnsw.max_scan_tuples` is reached; "there isn't a training step like IVFFlat"; HNSW "has slower build times and uses more memory".
- **EDB, Using pgvector** (https://www.enterprisedb.com/docs/pg_extensions/pgvector/using/): "More than 2 million rows with frequent inserts or deletes: Start with IVFFlat."
- **HNSW paper:** Malkov and Yashunin (https://arxiv.org/abs/1603.09320): multi-layer proximity graphs, random level with exponentially decaying probability, search starts from the upper layer, logarithmic complexity scaling.

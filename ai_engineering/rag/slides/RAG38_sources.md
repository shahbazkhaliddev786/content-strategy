# RAG #38 (format v3): sources

Every example output on the slides is real. `RAG38_verify.py` re-runs each one and checks the slide and caption text against it.

- **Data:** same as RAG #34–37: 342,918 word vectors (300 numbers) from spaCy `en_core_web_lg` 3.8.0, L2-normalized; 1,000 held out as queries with numpy `default_rng(0)`, 341,918 indexed. They stand in for chunk embeddings.
- **LSH:** random hyperplanes through the origin, `default_rng(0)`, 12 bits, 16 tables, exact scoring of the union of the query's buckets. Recall@10 at 1 / 4 / 8 / 16 tables: 0.023 / 0.085 / 0.153 / 0.268; vectors compared: 183 / 911 / 2,141 / 4,610 (excluding 192 plane dot products). Two other plane seeds gave 0.262 and 0.257 at 16 tables.
- **By similarity** (16 tables): 0.959 above 0.9 (147 pairs), 0.752, 0.491, 0.302, 0.1646 for 0.5–0.6 (3,037 pairs), 0.095 below 0.5. Other seeds: 0.96–0.98 and 0.15–0.16. 57.9% of true top-10 neighbors scored below 0.6.
- **"Monday" / "Tuesday":** cosine 0.903, 1 bit apart in table 1, same bucket in tables 10 and 14.
- **Collision probability** 1 − θ/π per hyperplane: M. Charikar, "Similarity Estimation Techniques from Rounding Algorithms" (STOC 2002), https://www.cs.princeton.edu/courses/archive/spr04/cos598B/bib/CharikarEstim.pdf. Also checked by simulation in the verify script. 12 bits: 27.8% at 0.95, 15.6% at 0.90, 6.4% at 0.80, 0.8% at 0.50.
- **Multi-probe:** Lv, Josephson, Wang, Charikar, Li, "Multi-Probe LSH: Efficient Indexing for High-Dimensional Similarity Search" (VLDB 2007), https://www.cs.princeton.edu/cass/papers/mplsh_vldb07.pdf. Run here: the 4 bits with the smallest margin flipped one at a time. 4 tables × 5 buckets: 0.251 at 4,260 compared.
- **IVF:** Faiss 1.16.1 `IVF1024,Flat`, trained on 100,000, nprobe 8: recall@10 0.793, 3,463 vectors + 1,024 centroids = 4,487 compared.
- **Faiss `IndexLSH`:** subclass of `IndexFlatCodes`, `is_trained` True by default; results equal a brute-force Hamming scan of its codes. 256 bits = 32 bytes; recall@10 0.377, 0.689 after re-scoring the top 100.
- **MinHash LSH:** datasketch 2.0.0, threshold 0.8, num_perm 128, 5-character shingles. v1 = the API key help text ("... The old key keeps working for 24 hours ..."), v2 = the same with 48 hours, sso = a single sign-on text. Jaccard v1/v2 0.92.
- **How papers were checked:** titles, authors and venues from web search results on 21 Dec; the PDFs could not be opened in the run (page fetch needed approval), so the formula was confirmed by simulation.
- **Review:** 1st rubric review: revise (slide 2 and caption line 1 overstated how often similar vectors share a bucket; question-then-answer checklist lines; "can't" on the fits card). Fixed with its optional fixes. 2nd review: pass; optional fixes applied after it: test setup in the cover hook, streaming-dedup card item, below-0.5 bar, "1 time in 6", "how" in the LinkedIn caption.

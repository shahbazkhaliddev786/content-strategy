Status: draft

## LinkedIn

Product Quantization stores each vector in a few bytes, and its top 10 drifts. Over-fetch 100 candidates and re-score them with the full vectors.

On 341,918 spaCy word vectors in Faiss, PQ30 cut each vector from 1,200 bytes to 30: about 410 MB down to 10 MB. Its own top 10 held 47% of the true top 10. Re-scoring its top 100 with the full vectors raised that to 84%.

PQ splits each vector into slices and stores, for each slice, the ID of the nearest of 256 learned centroids. Scores come from a lookup table, so close calls get reordered. The true neighbors mostly stay inside the top 100, which is why a re-scoring step brings most of them back.

Jégou, Douze and Schmid's 2011 paper "Product quantization for nearest neighbor search" also pairs PQ with an inverted file. In Faiss, IVF1024,PQ30 plus the same re-scoring gave recall@10 0.84 at 0.39 ms a query on one thread.

The slides cover how a vector becomes 30 bytes, how many bytes buy how much recall, and a starting Faiss config.

Where do you keep the full vectors for re-scoring: in RAM, on disk, or in your database?

Tomorrow: LSH, hash similar vectors into the same bucket

#AIEngineering #RAG #VectorSearch

## Instagram

Product Quantization stores each vector in a few bytes, and its top 10 drifts. Over-fetch 100 candidates and re-score them with the full vectors.

On 341,918 spaCy word vectors in Faiss, PQ30 cut each vector from 1,200 bytes to 30: about 410 MB down to 10 MB. Its own top 10 held 47% of the true top 10. Re-scoring its top 100 with the full vectors raised that to 84%.

PQ splits each vector into slices and stores, for each slice, the ID of the nearest of 256 learned centroids. Scores come from a lookup table, so close calls get reordered. The true neighbors mostly stay inside the top 100, which is why a re-scoring step brings most of them back.

Jégou, Douze and Schmid's 2011 paper "Product quantization for nearest neighbor search" also pairs PQ with an inverted file. In Faiss, IVF1024,PQ30 plus the same re-scoring gave recall@10 0.84 at 0.39 ms a query on one thread.

The slides cover how a vector becomes 30 bytes, why the compressed top 10 drifts, and when PQ fits.

Where do you keep the full vectors for re-scoring: in RAM, on disk, or in your database?

Tomorrow: LSH, hash similar vectors into the same bucket

#AIEngineering #RAG #VectorSearch #VectorDatabase #Faiss

## Facebook

Product Quantization shrinks each vector to a few bytes, and its top 10 drifts.
On 341,918 word vectors, 30-byte codes kept 47% of the true top 10. Re-scoring the top 100 with the full vectors raised that to 84%.

Where do you keep the full vectors for re-scoring?

#RAG #VectorSearch

## X thread

Tweet 1 (225 chars):
Product Quantization stores each vector in a few bytes, and its top 10 drifts.

On 341,918 word vectors in Faiss, 30-byte codes (down from 1,200) kept 47% of the true top 10. Re-scoring the top 100 with the full vectors: 84%.

Tweet 2 (239 chars):
How PQ works:
1. Split each vector into 30 slices
2. k-means learns 256 centroids per slice position
3. Store each slice as its nearest centroid's ID, 1 byte

A query scores codes with a 30 × 256 lookup table, so close calls get reordered.

Tweet 3 (219 chars):
Ask PQ for 100 candidates, re-score them with the full vectors, keep the best 10.

Recall@10 by candidates re-scored: 10 → 0.47, 20 → 0.62, 50 → 0.76, 100 → 0.84.

The full vectors can sit on disk; each query reads 100.

Tweet 4 (223 chars):
Paired with IVF (IVF1024,PQ30, nprobe 32), the same re-scoring gave recall@10 0.84 at 0.39 ms a query, 43 bytes per vector.

Where do you keep the full vectors for re-scoring: RAM, disk or your database?

#RAG #VectorSearch

## Document title

Product Quantization for vector search | RAG series

## hooks_log row

| RAG #37 | At 30 bytes a vector instead of 1,200, PQ's top 10 held 47% of the true top 10 across 1,000 queries. Re-scoring its top 100 with the full vectors raised that to 84%. | Product Quantization stores each vector in a few bytes, and its top 10 drifts. Over-fetch 100 candidates and re-score them with the full vectors. | B (claim) |

## Caption shape

B (claim)

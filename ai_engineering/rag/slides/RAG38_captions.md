Status: draft

## LinkedIn

LSH uses random planes to make similar vectors more likely to share a bucket, with no training. It finds close copies well and misses looser matches.

In a test on 341,918 spaCy word vectors (16 hash tables, 12 bits each), LSH found 96% of true neighbors above 0.9 cosine similarity, and 16% of those between 0.5 and 0.6. Overall recall@10 was 0.27. IVF reached 0.79 with about the same number of comparisons per query.

The reason is in the hash. One random plane puts two vectors on the same side with probability 1 − angle/180° (Charikar, 2002). A 12-bit bucket needs 12 matches in a row, so a pair at 0.90 shares a given table's bucket about 1 time in 6.

Before you use it:
→ Check how similar your true top 10 are to the query. LSH suits high thresholds.
→ Count the tables you can afford. Each one stores another ID per vector.
→ For deduplication, try MinHash LSH. It catches near-copy chunks before you embed them.

The slides also cover multi-probe LSH, a NumPy version, and how Faiss's IndexLSH scans every code.

Do you dedupe chunks before embedding, and what similarity threshold do you use?

Tomorrow: ScaNN, quantization tuned for ranking

#AIEngineering #RAG #VectorSearch

## Instagram

LSH uses random planes to make similar vectors more likely to share a bucket, with no training. It finds close copies well and misses looser matches.

In a test on 341,918 spaCy word vectors (16 hash tables, 12 bits each), LSH found 96% of true neighbors above 0.9 cosine similarity, and 16% of those between 0.5 and 0.6. Overall recall@10 was 0.27. IVF reached 0.79 with about the same number of comparisons per query.

The reason is in the hash. One random plane puts two vectors on the same side with probability 1 − angle/180° (Charikar, 2002). A 12-bit bucket needs 12 matches in a row, so a pair at 0.90 shares a given table's bucket about 1 time in 6.

Before you use it:
→ Check how similar your true top 10 are to the query. LSH suits high thresholds.
→ Count the tables you can afford. Each one stores another ID per vector.
→ For deduplication, try MinHash LSH. It catches near-copy chunks before you embed them.

The slides show how the planes make a bucket code, why one table misses neighbors, and a MinHash example.

Do you dedupe chunks before embedding, and what similarity threshold do you use?

Tomorrow: ScaNN, quantization tuned for ranking

#AIEngineering #RAG #VectorSearch #VectorDatabase #LSH

## Facebook

LSH sorts vectors into buckets with random planes, no training needed.
In a test on 341,918 word vectors it found 96% of neighbors above 0.9 cosine similarity, and 16% of those between 0.5 and 0.6. That makes it a better fit for deduping chunks than for top-k search.

Do you dedupe your chunks before embedding them?

#RAG #VectorSearch

## X thread

Tweet 1 (226 chars):
LSH uses random planes to make similar vectors more likely to share a bucket, with no training.

On 341,918 word vectors, 16 tables found 96% of true neighbors above 0.9 cosine similarity, and 16% of those between 0.5 and 0.6.

Tweet 2 (242 chars):
How it works:
1. Draw 12 random planes
2. Record which side of each a vector is on: 12 bits
3. Those bits are its bucket
4. Score only the query's bucket, in every table

"Monday" and "Tuesday" (cosine 0.90) shared a bucket in 2 of 16 tables.

Tweet 3 (218 chars):
At similar work per query, recall@10 on the same vectors:

LSH, 16 tables: 0.27 (4,610 comparisons)
IVF, nprobe 8: 0.79 (4,487 comparisons)

IVF fits its buckets to the data with k-means, while LSH draws random planes.

Tweet 4 (219 chars):
LSH does well on near-copies. MinHash LSH matched two help docs that differ only in "24 hours" vs "48 hours", before any embedding call.

Do you dedupe chunks before embedding, and at what threshold?

#RAG #VectorSearch

## Document title

LSH for vector search | RAG series

## hooks_log row

| RAG #38 | In a 16-table test, locality-sensitive hashing found 96% of true neighbors above 0.9 cosine similarity and 16% of those between 0.5 and 0.6. Its random planes need no training. | LSH uses random planes to make similar vectors more likely to share a bucket, with no training. It finds close copies well and misses looser matches. | C (checklist preview) |

## Caption shape

C (checklist preview)

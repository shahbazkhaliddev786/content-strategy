Status: draft (not posted 18 Dec: both rubric reviews returned revise; second review's fixes applied, needs a fresh review)

## LinkedIn

pgvector's IVF index learns its buckets once, from the rows in the table at CREATE INDEX. Build it after your data is in.

In pgvector 0.6.0, an IVF index created on an empty table and then loaded with 50,000 rows kept about half of the true top 10. The same index created after the load kept about 90%. pgvector's docs put it first in their recall advice: "Create the index after the table has some data."

IVF runs k-means on a sample of the rows present when you build it, and each later row joins the nearest existing bucket, good fit or not.

Faiss shows the same effect. On 341,918 word vectors, training on capitalized words only and then adding everything dropped recall@10 at nprobe 32 from 0.91 to 0.86, and each query compared more than twice as many vectors.

The slides walk through how the buckets are built and searched, why a close match near a bucket border gets missed, and a starting config for Faiss and pgvector.

When do you rebuild your IVF index: on a schedule, or after a data change?

Tomorrow: Product Quantization, shrink every vector to a few bytes

#AIEngineering #RAG #VectorSearch

## Instagram

pgvector's IVF index learns its buckets once, from the rows in the table at CREATE INDEX. Build it after your data is in.

In pgvector 0.6.0, an IVF index created on an empty table and then loaded with 50,000 rows kept about half of the true top 10. The same index created after the load kept about 90%. pgvector's docs put it first in their recall advice: "Create the index after the table has some data."

IVF runs k-means on a sample of the rows present when you build it, and each later row joins the nearest existing bucket, good fit or not.

Faiss shows the same effect. On 341,918 word vectors, training on capitalized words only and then adding everything dropped recall@10 at nprobe 32 from 0.91 to 0.86, and each query compared more than twice as many vectors.

The slides walk through how the buckets are built and searched, why a close match near a bucket border gets missed, and when IVF fits.

When do you rebuild your IVF index: on a schedule, or after a data change?

Tomorrow: Product Quantization, shrink every vector to a few bytes

#AIEngineering #RAG #VectorSearch #VectorDatabase #Faiss

## Facebook

IVF vector search opens only the buckets nearest your query, and it learns those buckets when the index is built.
In pgvector, an IVF index built on an empty table and then filled kept about half of the true top 10. Built after loading, it kept about 90%.

Do you rebuild your vector index when your data changes?

#RAG #VectorSearch

## X thread

Tweet 1 (265 chars):
IVF vector search opens only the buckets nearest your query, and it learns those buckets once, at build time.

In pgvector 0.6.0, an IVF index built on an empty table, then loaded with 50,000 rows, kept about half of the true top 10. Built after loading: about 90%.

Tweet 2 (246 chars):
How IVF works:
1. k-means learns centroids from the rows present at build
2. Each vector joins its nearest centroid's bucket
3. A query opens the nprobe nearest buckets and scans only those

Rows added later join the old buckets, good fit or not.

Tweet 3 (234 chars):
It also misses matches near bucket borders. On 341,918 word vectors, the closest word to "unionisation" is "unionization" (0.67), in the query's 72nd-nearest bucket.

At nprobe 32 it drops out of the top 10. nprobe 128 brings it back.

Tweet 4 (216 chars):
Two habits:
→ Train on a random sample of the data you'll search
→ In pgvector, run CREATE INDEX after the load, and REINDEX when new data looks unlike the old

When do you rebuild your IVF index?

#RAG #VectorSearch

## Document title

IVF vector search | RAG series

## hooks_log row

| RAG #36 | pgvector's IVF index learns its buckets once, from the rows in the table at CREATE INDEX. Built on an empty table and then loaded with 50,000 rows, it reached recall@10 of about 0.5; built after the load, about 0.9. | pgvector's IVF index learns its buckets once, from the rows in the table at CREATE INDEX. | A (story) |

## Caption shape

A (story)

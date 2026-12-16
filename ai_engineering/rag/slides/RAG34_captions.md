Status: posted 16 Dec 2026 (review passed after revision)

## LinkedIn

Exact vs approximate search: approximate indexes are fast because they skip most vectors, and they don't report what they missed.

Take "invoice". In an index of 341,918 English word vectors (stand-ins for your chunks), exact search puts "invoices" first. A Faiss IVF index with 1,024 buckets, left at its default of opening 1 bucket, returned 10 results without it. Only 2 of the true 10 came back.

Across 1,000 test queries, that default kept 48% of the true top 10. Opening 32 buckets kept 91% while comparing about 4% of the vectors.

That kept share is recall@k, and the average hides a tail: at 91%, 44 of 1,000 queries still lost half or more of their true neighbors.

The slides have the code to measure recall@k on your own index, the pgvector version, and when a plain exact scan is enough. EDB's pgvector docs say that's often the case under 1 million rows.

What recall@k do you accept in production, and how did you pick the number?

Tomorrow: HNSW, search by walking a graph

#AIEngineering #RAG #VectorSearch

## Instagram

Exact vs approximate search: approximate indexes are fast because they skip most vectors, and they don't report what they missed.

Take "invoice". In an index of 341,918 English word vectors (stand-ins for your chunks), exact search puts "invoices" first. A Faiss IVF index with 1,024 buckets, left at its default of opening 1 bucket, returned 10 results without it. Only 2 of the true 10 came back.

Across 1,000 test queries, that default kept 48% of the true top 10. Opening 32 buckets kept 91% while comparing about 4% of the vectors.

That kept share is recall@k, and the average hides a tail: at 91%, 44 of 1,000 queries still lost half or more of their true neighbors.

The slides have the code to measure recall@k on your own index, and when a plain exact scan is enough. EDB's pgvector docs say that's often the case under 1 million rows.

What recall@k do you accept in production, and how did you pick the number?

Tomorrow: HNSW, search by walking a graph

#AIEngineering #RAG #VectorSearch #VectorDatabase #Embeddings

## Facebook

Exact vs approximate search: approximate indexes are fast because they skip most vectors, and they don't report what they missed.
On 341,918 word vectors, a Faiss IVF index at its default setting kept 48% of the true top 10. Opening 32 of its 1,024 buckets kept 91%, comparing about 4% of the vectors.

Have you measured recall on your own vector index?

#RAG #VectorSearch

## X thread

Tweet 1 (225 chars):
Exact vs approximate search: approximate indexes are fast because they skip most vectors, and they don't report what they missed.

On 341,918 word vectors, a Faiss IVF index at its default setting kept 48% of the true top 10.

Tweet 2 (224 chars):
Nearest words to "invoice":

Exact: invoices, invoicing, payment, receipt, billing…
IVF, default nprobe = 1: receipt, billing, shipment, fee, paperwork…

The closest match is missing, and the query still returned 10 results.

Tweet 3 (234 chars):
That kept share is recall@k. On 1,000 queries:

nprobe 1: 0.48
nprobe 8: 0.79
nprobe 32: 0.91, comparing 4% of the vectors
nprobe 128: 0.97

The 0.91 average hides a tail: 44 of 1,000 queries lost half or more of their true neighbors.

Tweet 4 (221 chars):
To measure yours, run a sample of real queries through exact search and your index, then count the overlap. Look at the worst queries as well as the average.

What recall@k do you accept in production?

#RAG #VectorSearch

## Document title

Exact vs approximate vector search | RAG series

## hooks_log row

| RAG #34 | Approximate search is fast because it skips most of your vectors, and it doesn't report what it missed. On 341,918 word vectors, one Faiss default kept 48% of the true top 10. | Exact vs approximate search: approximate indexes are fast because they skip most vectors, and they don't report what they missed. | A (story) |

## Caption shape

A (story)

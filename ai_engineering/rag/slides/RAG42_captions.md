Status: draft, posted 30 Dec 2026 after a fresh rubric review passed (29 Dec: two revise verdicts, fixes from both applied; not posted that day)

## LinkedIn

Choosing a vector database: start from the filters, deletes and dimensions your app needs, and compare speed last.
In a pgvector test, the default tenant filter came back empty on 131 of 200 queries.

The test used 100,000 vectors, each tagged with one of 100 tenants, and an HNSW index in pgvector 0.8.1. The query asked for tenant 7's top 10.

With default settings it took 1.5 ms and returned 0.4 rows on average. 131 of 200 queries came back empty. pgvector's docs say why: with approximate indexes, "filtering is applied after the index is scanned."

Setting hnsw.iterative_scan = relaxed_order returned 10 rows every time, with recall@10 of 0.91, at about 20 ms a query.

Two more checks before you pick: pgvector's HNSW index takes vector columns up to 2,000 dimensions (halfvec up to 4,000), and a Faiss HNSW index raises an error on remove_ids.

Which constraint ended up deciding your vector database: filters, deletes, dimensions or what your team could operate?

Tomorrow: pre-filtering

#AIEngineering #RAG #VectorDatabase

## Instagram

Choosing a vector database: start from the filters, deletes and dimensions your app needs, and compare speed last.
In a pgvector test, the default tenant filter came back empty on 131 of 200 queries.

The test used 100,000 vectors, each tagged with one of 100 tenants, and an HNSW index in pgvector 0.8.1. The query asked for tenant 7's top 10.

With default settings it took 1.5 ms and returned 0.4 rows on average. 131 of 200 queries came back empty. pgvector's docs say why: with approximate indexes, "filtering is applied after the index is scanned."

Setting hnsw.iterative_scan = relaxed_order returned 10 rows every time, with recall@10 of 0.91, at about 20 ms a query.

Two more checks before you pick: pgvector's HNSW index takes vector columns up to 2,000 dimensions (halfvec up to 4,000), and a Faiss HNSW index raises an error on remove_ids.

Which constraint ended up deciding your vector database: filters, deletes, dimensions or what your team could operate?

Tomorrow: pre-filtering

#AIEngineering #RAG #VectorDatabase #pgvector #VectorSearch

## Facebook

Choosing a vector database: check filters, deletes and dimension limits before speed. In one pgvector test, the default tenant filter (1.5 ms) came back empty on 131 of 200 queries.
Turning on iterative scans returned all 10 rows, at about 20 ms.

Which constraint decided your vector database?

#RAG #VectorDatabase

## X thread

Tweet 1 (173 chars):
Choosing a vector database: check filters, deletes and dimensions before speed. In a pgvector test, the default tenant filter (1.5 ms) came back empty on 131 of 200 queries.

Tweet 2 (262 chars):
100,000 vectors, 100 tenants, HNSW in pgvector 0.8.1. The default scan keeps 40 candidates, then filters, so with 1% of rows matching it returned 0.4 rows of 10 on average. SET hnsw.iterative_scan = relaxed_order: 10 rows every time, recall@10 0.91, about 20 ms.

Tweet 3 (181 chars):
Post-filtering a library's results: Faiss HNSW top 10, then keep tenant 7, kept 0.11 rows on average. Fetching 1,000 kept 8.6. Faiss's HNSW index also raises an error on remove_ids.

Tweet 4 (213 chars):
pgvector's HNSW index takes vector columns up to 2,000 dimensions; a 3,072-number embedding can be indexed through a halfvec cast (up to 4,000).

Which constraint decided your vector database? #RAG #VectorDatabase

## Document title

Choosing a vector database by filters, deletes and dimensions | RAG series

## hooks_log row

| RAG #42 | Choose a vector database by filters, deletes and dimensions, then by speed. In this test, pgvector's default tenant filter ran in 1.5 ms and came back empty on 131 of 200 queries. | Choosing a vector database: start from the filters, deletes and dimensions your app needs, and compare speed last. | A (story) |

## Caption shape

A (story): the concrete failure (a tenant filter came back empty on 131 of 200 queries at 1.5 ms) → why (filtering after the index scan) → what the slides give (iterative scans, dimension and delete checks) → question.

Status: draft, posted 1 Jan 2027 after two rubric reviews (1st: revise, top fixes applied; 2nd: pass)

## LinkedIn

Post-filtering runs the vector search first and applies the metadata filter after, so narrow filters come back short.
In pgvector: 0.44 rows of the 10 asked for.

In a test with 100,000 vectors, 100 tenants and pgvector 0.8.1 (one HNSW index), the query asked for tenant 7's top 10 (1% of rows). 128 of 200 queries came back empty, with no error.

The HNSW walk hands over 40 candidates (hnsw.ef_search), and the filter keeps about 1% of them. pgvector's README gives the same arithmetic: at 10% of rows, "only 4 rows will match on average." Measured here: 3.94.

Over-fetching helps and stays a guess. At ef_search 1000, the maximum, tenant 7 averaged 8.62 rows and 98 of 200 queries were still short.

Iterative scans (pgvector 0.8.0+) keep scanning until enough rows pass or hnsw.max_scan_tuples is reached. With hnsw.iterative_scan = relaxed_order: 10 rows every time, recall@10 0.92, 26.4 ms (re-sort the rows: relaxed order can slip).

Broad filters are where post-filtering fits. With half the rows passing, the defaults returned 10 rows in 1.7 ms at recall 0.84, close to the unfiltered search.

How many rows do your filtered queries return, and do you log it?

Tomorrow: filtered ANN

#AIEngineering #RAG #MetadataFiltering

## Instagram

Post-filtering runs the vector search first and applies the metadata filter after, so narrow filters come back short.
In pgvector: 0.44 rows of the 10 asked for.

In a test with 100,000 vectors, 100 tenants and pgvector 0.8.1 (one HNSW index), the query asked for tenant 7's top 10 (1% of rows). 128 of 200 queries came back empty, with no error.

The HNSW walk hands over 40 candidates (hnsw.ef_search), and the filter keeps about 1% of them. pgvector's README gives the same arithmetic: at 10% of rows, "only 4 rows will match on average." Measured here: 3.94.

Over-fetching helps and stays a guess. At ef_search 1000, the maximum, tenant 7 averaged 8.62 rows and 98 of 200 queries were still short.

Iterative scans (pgvector 0.8.0+) keep scanning until enough rows pass or hnsw.max_scan_tuples is reached. With hnsw.iterative_scan = relaxed_order: 10 rows every time, recall@10 0.92, 26.4 ms (re-sort the rows: relaxed order can slip).

Broad filters are where post-filtering fits. With half the rows passing, the defaults returned 10 rows in 1.7 ms at recall 0.84, close to the unfiltered search.

How many rows do your filtered queries return, and do you log it?

Tomorrow: filtered ANN

#AIEngineering #RAG #MetadataFiltering #pgvector #VectorSearch

## Facebook

Post-filtering: run the vector search, then drop the rows that fail the filter. In a pgvector test, a filter that kept 1% of rows returned 0.44 of the 10 rows asked for; with half the rows passing, it returned 10 every time in 1.7 ms.

How many rows do your filtered queries return?

#RAG #VectorSearch

## X thread

Tweet 1 (230 chars):
Post-filtering: run the vector search, then drop rows that fail the metadata filter. In pgvector 0.8.1, a query for one tenant's top 10 (1% of 100,000 rows) returned 0.44 rows on average. 128 of 200 came back empty, with no error.

Tweet 2 (196 chars):
The HNSW walk hands over 40 candidates (hnsw.ef_search default), and the filter keeps about 1% of them. pgvector's README: at 10% of rows, "only 4 rows will match on average." Measured here: 3.94.

Tweet 3 (217 chars):
Over-fetching is a guess: ef_search 1000 (the max) averaged 8.62 rows, 98 of 200 still short. Iterative scans (pgvector 0.8.0+, hnsw.iterative_scan = relaxed_order) gave 10 rows every time, recall@10 0.92, in 26.4 ms.

Tweet 4 (202 chars):
Broad filters are where it fits: with half the rows passing, the defaults returned 10 rows in 1.7 ms at recall 0.84.

How many rows do your filtered queries return, and do you log it? #RAG #VectorSearch

## Document title

Post-filtering for vector search | RAG series

## hooks_log row

| RAG #44 | Post-filtering runs the vector index as built and checks the filter after. With a filter that keeps 1% of rows, pgvector returned 0.44 rows on average of the 10 asked for. | Post-filtering runs the vector search first and applies the metadata filter after, so narrow filters come back short. | A (story) |

## Caption shape

A (story): the concrete failure (a 1% tenant filter returned 0.44 of 10 rows, 128 of 200 queries empty) → why (40 candidates × the filter's share) → what the slides give (over-fetching, iterative scans, where broad filters win) → question.

Status: draft, posted 31 Dec 2026 after a fresh rubric review passed first time (top fixes applied)

## LinkedIn

Pre-filtering runs the metadata filter first and scores only the rows that pass, so every result matches.
In pgvector, a WHERE clause next to an HNSW index didn't do that by itself.

The test: 100,000 vectors, 100 tenants, pgvector 0.8.1 with an HNSW index and a B-tree on tenant_id. The query asked for tenant 7's top 10 (1% of rows).

The planner chose the HNSW scan and filtered after it: 0.42 rows on average, 131 of 200 queries empty.

Wrapping the filter in a MATERIALIZED CTE made it pre-filter: a B-tree lookup, then scoring all 979 of tenant 7's rows. 10 rows every time, recall@10 1.00, 0.93 ms.

The cost follows the share of rows that pass: 13.7 ms at 10%, 55.8 ms at 50%, against 1.2 ms for an unfiltered HNSW search. pgvector's README says exact indexes "work well for conditions that match a low percentage of rows."

For a few hot tenants, a partial HNSW index answered in 0.29 ms; for many, partition the table by tenant_id.

What share of rows does your most common filter keep, and do you filter before or after the vector search?

Tomorrow: post-filtering

#AIEngineering #RAG #MetadataFiltering

## Instagram

Pre-filtering runs the metadata filter first and scores only the rows that pass, so every result matches.
In pgvector, a WHERE clause next to an HNSW index didn't do that by itself.

The test: 100,000 vectors, 100 tenants, pgvector 0.8.1 with an HNSW index and a B-tree on tenant_id. The query asked for tenant 7's top 10 (1% of rows).

The planner chose the HNSW scan and filtered after it: 0.42 rows on average, 131 of 200 queries empty.

Wrapping the filter in a MATERIALIZED CTE made it pre-filter: a B-tree lookup, then scoring all 979 of tenant 7's rows. 10 rows every time, recall@10 1.00, 0.93 ms.

The cost follows the share of rows that pass: 13.7 ms at 10%, 55.8 ms at 50%, against 1.2 ms for an unfiltered HNSW search. pgvector's README says exact indexes "work well for conditions that match a low percentage of rows."

For a few hot tenants, a partial HNSW index answered in 0.29 ms; for many, partition the table by tenant_id.

What share of rows does your most common filter keep, and do you filter before or after the vector search?

Tomorrow: post-filtering

#AIEngineering #RAG #MetadataFiltering #pgvector #VectorSearch

## Facebook

Pre-filtering: filter to the matching rows first, then score only those. In a pgvector test, a filter that kept 1% of 100,000 rows gave the true top 10 in 0.93 ms; when half the rows passed, it took 55.8 ms.

What share of rows does your most common filter keep?

#RAG #VectorSearch

## X thread

Tweet 1 (228 chars):
Pre-filtering: run the metadata filter first, then score only the rows that pass. In pgvector, a B-tree on tenant_id next to an HNSW index didn't do that by itself: the planner chose HNSW, and 131 of 200 queries came back empty.

Tweet 2 (197 chars):
Wrapping the filter in a MATERIALIZED CTE changed the plan to a B-tree lookup and scoring all 979 of tenant 7's rows: 10 rows every time, recall@10 1.00, 0.93 ms. (100,000 vectors, pgvector 0.8.1.)

Tweet 3 (214 chars):
The cost follows the matches: 13.7 ms when 10% of rows pass, 55.8 ms at 50%, against 1.2 ms for unfiltered HNSW. For a few hot tenants, a partial HNSW index took 0.29 ms; for many, partition by tenant_id (0.34 ms).

Tweet 4 (125 chars):
What share of rows does your most common filter keep, and do you filter before or after the vector search? #RAG #VectorSearch

## Document title

Pre-filtering for vector search | RAG series

## hooks_log row

| RAG #43 | Score only the rows that pass the filter, and every result matches. For 1% of 100,000 rows that took 0.93 ms in pgvector; for half the rows, 55.8 ms. | Pre-filtering runs the metadata filter first and scores only the rows that pass, so every result matches. | B (claim) |

## Caption shape

B (claim): one verified claim (a WHERE clause next to an HNSW index didn't pre-filter; a MATERIALIZED CTE did, exact in 0.93 ms) → the reasoning (cost follows the share of matching rows) → question.

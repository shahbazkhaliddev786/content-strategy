Status: draft (not posted 2 Jan 2027: both rubric reviews returned revise; second review's fixes applied, needs a fresh review)

## LinkedIn

Filtered ANN checks the metadata filter during the HNSW walk. In hnswlib, a 1% filter still returned 10 matching rows every time.
Matching rows barely link, so the walk detours through rows that fail.

In a test with 100,000 vectors and hnswlib 0.8.0, each row in the graph's bottom layer links to 17.2 others on average. Keep only the links that land on tenant 7's rows (1% of the data) and 0.16 are left: 85% of those rows have no matching neighbor.

A Python sketch of a walk that may step only on matching rows reached 1.2 rows on average and stopped. hnswlib walks through rows that fail the filter instead: 10 rows every time and recall@10 of 0.98, after checking 8,613 rows to return 10 of 979.

Three lines from the checklist:
→ Measure the share of rows each filter keeps, and log rows checked per query along with latency.
→ Below a size threshold, score the matching rows directly. Qdrant's planner does this: its source reads "if cardinality is small - use plain index", with full_scan_threshold_kb at 10,000 by default.
→ Check recall@10 against a full scan of the rows that pass.

Which filters in your app keep under 1% of rows, and what does your engine do with them?

Tomorrow: pre vs. post vs. filtered ANN

#AIEngineering #RAG #MetadataFiltering

## Instagram

Filtered ANN checks the metadata filter during the HNSW walk. In hnswlib, a 1% filter still returned 10 matching rows every time.
Matching rows barely link, so the walk detours through rows that fail.

In a test with 100,000 vectors and hnswlib 0.8.0, each row in the graph's bottom layer links to 17.2 others on average. Keep only the links that land on tenant 7's rows (1% of the data) and 0.16 are left: 85% of those rows have no matching neighbor.

A Python sketch of a walk that may step only on matching rows reached 1.2 rows on average and stopped. hnswlib walks through rows that fail the filter instead: 10 rows every time and recall@10 of 0.98, after checking 8,613 rows to return 10 of 979.

Three lines from the checklist:
→ Measure the share of rows each filter keeps, and log rows checked per query along with latency.
→ Below a size threshold, score the matching rows directly. Qdrant's planner does this: its source reads "if cardinality is small - use plain index", with full_scan_threshold_kb at 10,000 by default.
→ Check recall@10 against a full scan of the rows that pass.

Which filters in your app keep under 1% of rows, and what does your engine do with them?

Tomorrow: pre vs. post vs. filtered ANN

#AIEngineering #RAG #MetadataFiltering #VectorSearch #HNSW

## Facebook

Filtered ANN checks the metadata filter during the HNSW walk. In an hnswlib test, a filter that kept 1% of rows returned 10 matching rows every time, after checking 8,613 rows per query to find 10 of 979.

Which filters in your app keep under 1% of rows?

#RAG #VectorSearch

## X thread

Tweet 1 (237 chars):
Filtered ANN checks the metadata filter during the HNSW walk, so only matching rows come back. In an hnswlib graph of 100,000 vectors, 85% of the rows passing a 1% filter had no matching neighbor, so a walk on matches only gets stranded.

Tweet 2 (210 chars):
A Python sketch that steps only on matching rows reached 1.2 rows on average, then ran out of links. hnswlib walks through non-matching rows instead: 10 rows every time, recall@10 0.98, with 8,613 rows checked.

Tweet 3 (201 chars):
That cost grows as the filter narrows: 257 rows checked per query at 50%, 993 at 10%, 8,613 at 1%, 60,223 at 0.1%. Qdrant's planner switches to a plain scan when few rows pass (full_scan_threshold_kb).

Tweet 4 (178 chars):
At 1%, scoring all 979 matching rows took 0.12 ms; the walk took 11.7 ms, partly a Python filter call per row. Which filters in your app keep under 1% of rows? #RAG #VectorSearch

## Document title

Filtered ANN for vector search | RAG series

## hooks_log row

| RAG #45 | 85% of the rows passing a 1% filter had no matching neighbor in the hnswlib graph. Its filtered search still returned 10 rows per query, after 8,613 checks on average. | Filtered ANN checks the metadata filter during the HNSW walk. In hnswlib, a 1% filter still returned 10 matching rows every time. | C (checklist preview) |

## Caption shape

C (checklist preview): the problem (a 1% filter returned 10 rows every time; 85% of a 1% filter's rows have no matching neighbor; a matches-only walk strands, hnswlib's detours cost 8,613 checks) → three lines from the checklist → question.

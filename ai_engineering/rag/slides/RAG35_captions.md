Status: posted 17 Dec 2026 (review passed after revision)

## LinkedIn

HNSW vector search is fast because it walks a graph, and that walk has a default worth checking: in pgvector 0.6.0, a LIMIT 100 query returned 40 rows.

HNSW links each vector to some of its near neighbors. A search hops to whichever linked vector is closer to the query, through layers that go from a few vectors down to all of them. On 341,918 word vectors (stand-ins for your chunks), it compared about 1,800 per query and kept 91% of the true top 10.

A single path can get stuck, so HNSW keeps a list of candidates. Its length is ef_search.

Three things to check on your own index:
→ ef_search against your LIMIT. By default, pgvector returns at most ef_search rows, and it starts at 40.
→ Recall. Going from 16 candidates to 64 moved recall@10 from 0.79 to 0.91 in this test.
→ Memory. In Faiss at M = 32, the links add about 270 bytes to each full vector.

The slides follow one real search, hop by hop, from the graph's entry point to the nearest match.

What ef_search do you run in production, and what made you change it?

Tomorrow: IVF, search only the nearest buckets

#AIEngineering #RAG #HNSW

## Instagram

HNSW vector search is fast because it walks a graph, and that walk has a default worth checking: in pgvector 0.6.0, a LIMIT 100 query returned 40 rows.

HNSW links each vector to some of its near neighbors. A search hops to whichever linked vector is closer to the query, through layers that go from a few vectors down to all of them. On 341,918 word vectors (stand-ins for your chunks), it compared about 1,800 per query and kept 91% of the true top 10.

A single path can get stuck, so HNSW keeps a list of candidates. Its length is ef_search.

Three things to check on your own index:
→ ef_search against your LIMIT. By default, pgvector returns at most ef_search rows, and it starts at 40.
→ Recall. Going from 16 candidates to 64 moved recall@10 from 0.79 to 0.91 in this test.
→ Memory. In Faiss at M = 32, the links add about 270 bytes to each full vector.

The slides follow one real search, hop by hop, from the graph's entry point to the nearest match.

What ef_search do you run in production, and what made you change it?

Tomorrow: IVF, search only the nearest buckets

#AIEngineering #RAG #HNSW #VectorSearch #VectorDatabase

## Facebook

HNSW vector search is fast because it walks a graph of near neighbors. It also has a default worth checking: in pgvector 0.6.0, a LIMIT 100 query returned 40 rows.
In pgvector, ef_search (the length of the candidate list) caps the result count by default and starts at 40.

Have you changed ef_search from its default?

#RAG #HNSW

## X thread

Tweet 1 (218 chars):
HNSW vector search is fast because it walks a graph of near neighbors.

It also keeps a short list of candidates, and pgvector caps your results at that list by default. With 0.6.0 defaults, LIMIT 100 returned 40 rows.

Tweet 2 (222 chars):
One real walk through 341,918 word vectors. Query: "zebra"

Layer 4: 3730 (entry point)
3: Pacers
2: Memphis → favors → leash
1: coat → goose → gorilla
0: elephant → giraffe

241 comparisons to reach the true nearest word.

Tweet 3 (184 chars):
A single path can stop too early. For "truthful", it ended on "insightful", because none of its links was closer.

Keeping 16 candidates found "honest" and the rest of the true top 10.

Tweet 4 (202 chars):
That list length is ef_search. On 1,000 queries in Faiss, recall@10 went from 0.79 at 16 to 0.91 at 64.

In pgvector, set it to at least your LIMIT.

What ef_search do you run in production?

#RAG #HNSW

## Document title

HNSW vector search | RAG series

## hooks_log row

| RAG #35 | LIMIT 100 on an HNSW vector index can return 40 rows. The search walks a graph of near neighbors and keeps a short list of candidates, 40 by default in pgvector. | HNSW vector search is fast because it walks a graph, and that walk has a default worth checking: in pgvector 0.6.0, a LIMIT 100 query returned 40 rows. | C (checklist preview) |

## Caption shape

C (checklist preview)

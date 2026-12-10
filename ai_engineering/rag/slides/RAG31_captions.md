Status: draft (carried over from 9 Dec; 10 Dec fresh rubric review passed, optional PCA-wording fix applied)

## LinkedIn

Matryoshka embeddings can be cut to their first numbers and still work for search.
Per OpenAI's docs, text-embedding-3-large cut to 256 dims beat the full 1536-dim ada-002 on MTEB.

Matryoshka Representation Learning (MRL) applies the training loss to prefixes too (64, 128, 256…), so each prefix works as an embedding on its own. At 4 bytes a number, one million 3072-dim vectors take 12.29 GB; cut to 256, 1.02 GB.

Without MRL, training gives the first dims no special role. In this post's stand-in (spaCy vectors, 10,000 sentences), a 64-dim cut kept 34% of the full-length top 10, averaged over 200 queries. The same vectors reordered by PCA (highest-variance directions first, a rough stand-in for MRL's front-loading, with no MRL training) kept 64%.

Two habits for any cut:
→ Normalize after cutting by hand. OpenAI's docs: "you need to be sure to normalize".
→ Shortlist with the short vectors, rerank with the full ones. In the ordered stand-in, 64 dims, top 100, then 300 dims found 99.6% of the full top 10.

What vector size does your index run at, and did you measure the recall drop before choosing it?

Tomorrow: cross-modal embeddings, text and images in one space

#AIEngineering #RAG #Embeddings

## Instagram

Matryoshka embeddings can be cut to their first numbers and still work for search.
Per OpenAI's docs, text-embedding-3-large cut to 256 dims beat the full 1536-dim ada-002 on MTEB.

Matryoshka Representation Learning (MRL) applies the training loss to prefixes too (64, 128, 256…), so each prefix works as an embedding on its own. At 4 bytes a number, one million 3072-dim vectors take 12.29 GB; cut to 256, 1.02 GB.

Without MRL, training gives the first dims no special role. In this post's stand-in (spaCy vectors, 10,000 sentences), a 64-dim cut kept 34% of the full-length top 10, averaged over 200 queries. The same vectors reordered by PCA (highest-variance directions first, a rough stand-in for MRL's front-loading, with no MRL training) kept 64%.

Two habits for any cut:
→ Normalize after cutting by hand. OpenAI's docs: "you need to be sure to normalize".
→ Shortlist with the short vectors, rerank with the full ones. In the ordered stand-in, 64 dims, top 100, then 300 dims found 99.6% of the full top 10.

What vector size does your index run at, and did you measure the recall drop before choosing it?

Tomorrow: cross-modal embeddings, text and images in one space

#AIEngineering #RAG #Embeddings #VectorSearch #SemanticSearch

## Facebook

Matryoshka embeddings can be cut to their first numbers and still work for search: 1536 dims cut to 256 is 6× less storage.
In a stand-in test (spaCy vectors), a 64-dim cut of ordinary vectors kept 34% of the full-length top 10; the same vectors front-loaded by PCA kept 64%.

What vector size does your index run at?

#RAG #AIEngineering

## X thread

Tweet 1 (245 chars):
Matryoshka embeddings: cut a vector to its first numbers and it still works for search.

Per OpenAI's docs, text-embedding-3-large cut from 3072 dims to 256 beat the full 1536-dim ada-002 on MTEB. For 1M vectors, 256 dims is 1.02 GB vs 12.29 GB.

Tweet 2 (254 chars):
How: Matryoshka Representation Learning (MRL) applies the loss to prefixes too.

Sentence Transformers:
MatryoshkaLoss(model, loss, [768, 512, 256, 128, 64])

Their docs: at 8.3% of the size, an MRL model kept 98.37% of its score; a standard one, 96.46%.

Tweet 3 (261 chars):
Without MRL, training gives the first dims no special role. Stand-in test (spaCy vectors, 10,000 sentences): a 64-dim cut kept 34% of the full-length top 10 on average.

Same vectors reordered by PCA (highest-variance dims first, a rough stand-in for MRL): 64%.

Tweet 4 (247 chars):
Two habits for any cut: normalize again after cutting by hand, and shortlist with short vectors, then rerank with full ones (stand-in: 64 dims, top 100, rerank: 99.6% of the full top 10).

What vector size does your index run at?

#RAG #Embeddings

## Document title

Matryoshka embeddings and vector size trade-offs | RAG series

## hooks_log row

| RAG #31 | OpenAI's text-embedding-3-large, cut from 3072 numbers to 256, still beat the full 1536-number ada-002 on MTEB. OpenAI's docs credit Matryoshka training. | Matryoshka embeddings can be cut to their first numbers and still work for search. | B (claim) |

## Caption shape

B (claim)

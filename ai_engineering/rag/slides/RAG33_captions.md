Status: draft (written 13 Dec 2026; not posted 13 or 14 Dec: both rubric reviews returned revise each day; 14 Dec second review's fixes applied (stand-in scope on X tweet 1 and Facebook, cosine line scoped to one doc, shorter cover hook), needs a fresh review)

## LinkedIn

Embedding drift: upgrade to an embedding model with the same vector size but keep the old index, and search breaks without an error.
In a 20-question test, right answers ranked 1st fell from 9 of 20 to 3.

Vectors from two models sit in different spaces. One help doc, embedded by both, gave two vectors with a cosine of 0.023. A new-model query against old-model vectors lands near chance (3 of 20 right; chance is 1.25): "Can we move our data to Europe after signing up?" put the data residency doc 16th of 16.

A dimension check misses it when the sizes match. OpenAI's text-embedding-ada-002 and text-embedding-3-small both return 1536 numbers by default, so that swap passes every dimension check.

Stand-ins: two OpenCLIP text encoders, same architecture, different training data.

From the slides:
→ Half-migrated index: with 8 of 16 docs re-embedded, every top hit (20 of 20) came from the new half
→ Re-embed everything into a second index, compare both on your eval questions, then switch
→ Log each query's top score: here, the best mixed-model score (0.087) sat below the worst same-model one (0.247)

The last time you changed embedding models, did you re-index alongside the old index or in place?

Tomorrow: exact vs approximate nearest-neighbor search

#AIEngineering #RAG #Embeddings

## Instagram

Embedding drift: upgrade to an embedding model with the same vector size but keep the old index, and search breaks without an error.
In a 20-question test, right answers ranked 1st fell from 9 of 20 to 3.

Vectors from two models sit in different spaces. One help doc, embedded by both, gave two vectors with a cosine of 0.023. A new-model query against old-model vectors lands near chance (3 of 20 right; chance is 1.25): "Can we move our data to Europe after signing up?" put the data residency doc 16th of 16.

A dimension check misses it when the sizes match. OpenAI's text-embedding-ada-002 and text-embedding-3-small both return 1536 numbers by default, so that swap passes every dimension check.

Stand-ins: two OpenCLIP text encoders, same architecture, different training data.

From the slides:
→ Half-migrated index: with 8 of 16 docs re-embedded, every top hit (20 of 20) came from the new half
→ Re-embed everything into a second index, compare both on your eval questions, then switch
→ Log each query's top score: here, the best mixed-model score (0.087) sat below the worst same-model one (0.247)

The last time you changed embedding models, did you re-index alongside the old index or in place?

Tomorrow: exact vs approximate nearest-neighbor search

#AIEngineering #RAG #Embeddings #VectorSearch #VectorDatabase

## Facebook

Embedding drift: upgrade to an embedding model with the same vector size but keep the old index, and search breaks without an error.
In a 20-question test on two open stand-in models, right answers ranked 1st fell from 9 of 20 to 3, and one question's right doc went from 1st to 16th of 16. Re-embed everything into a second index, test it, then switch.

Did your last model upgrade re-index alongside or in place?

#RAG #Embeddings

## X thread

Tweet 1 (260 chars):
Embedding drift: upgrade to an embedding model with the same vector size but keep the old index, and search breaks without an error.

In a 20-question test on two open stand-in models, right answers ranked 1st fell from 9 of 20 to 3. Random picks average 1.25.

Tweet 2 (260 chars):
Two models put the same text in different spaces. One help doc, embedded by both, gave two vectors with a cosine of 0.023.

"Can we move our data to Europe after signing up?"
Old model, old index: data residency doc 1st (0.484)
New query, old index: 16th of 16

Tweet 3 (251 chars):
Matching sizes hide it. OpenAI's text-embedding-ada-002 and text-embedding-3-small both return 1536 numbers by default, so the index accepts either.

Re-embedding in place is risky too: with 8 of 16 docs done, 20 of 20 top hits came from the new half.

Tweet 4 (214 chars):
Re-embed the whole corpus into a second index, compare both on your eval questions, then switch reads. Keep the old index for rollback.

Did your last model upgrade re-index alongside or in place?

#RAG #Embeddings

## Document title

Embedding drift and re-indexing on a model upgrade | RAG series

## hooks_log row

| RAG #33 | Upgrade to a same-size embedding model and the old index raises no error. Over 20 test questions, new-model queries put the right doc 1st 3 times; old ones managed 9. | Embedding drift: upgrade to an embedding model with the same vector size but keep the old index, and search breaks without an error. | B (claim) |

## Caption shape

B (claim)

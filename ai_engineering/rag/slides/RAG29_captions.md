Status: posted 7 Dec 2026 (carried over from 6 Dec; 7 Dec: 1st fresh review revise (slide 3 zero-shot bullet), fixed; 2nd review passed)

## LinkedIn

Choosing embeddings off the MTEB leaderboard skips the deciding test: retrieval on your docs with your users' questions.
In a 20-question test, doc-worded questions tied three retrievers at 10 of 10.

The MTEB paper (EACL 2023) found "no particular text embedding method dominates across all tasks", and the overall score averages in classification and clustering, which a RAG retriever doesn't run. Use the leaderboard to shortlist: sort by the Retrieval column and check the zero-shot %. Then score the shortlist on your own chunks.

This post's test used stand-ins (BM25 and two spaCy word-vector models) on 16 help-center docs. The 10 questions in everyday words split them: the answer ranked 1st for BM25 on 2, spaCy md on 5, spaCy lg on 4. Across all 20, md led at top 1 (15 to 14) and lg led at top 3 (18 to 15). The two disagreed at top 1 on 5 questions, so a one-question gap settles little.

So compare at the k you send to the LLM, and match the mix of wording your users actually send.

How many labeled questions does your embedding eval have, and where did they come from?

Tomorrow: fine-tuning embeddings when general models miss your jargon

#AIEngineering #RAG #Embeddings

## Instagram

Choosing embeddings off the MTEB leaderboard skips the deciding test: retrieval on your docs with your users' questions.
In a 20-question test, doc-worded questions tied three retrievers at 10 of 10.

The MTEB paper (EACL 2023) found "no particular text embedding method dominates across all tasks", and the overall score averages in classification and clustering, which a RAG retriever doesn't run. Use the leaderboard to shortlist: sort by the Retrieval column and check the zero-shot %. Then score the shortlist on your own chunks.

This post's test used stand-ins (BM25 and two spaCy word-vector models) on 16 help-center docs. The 10 questions in everyday words split them: the answer ranked 1st for BM25 on 2, spaCy md on 5, spaCy lg on 4. Across all 20, md led at top 1 (15 to 14) and lg led at top 3 (18 to 15). The two disagreed at top 1 on 5 questions, so a one-question gap settles little.

So compare at the k you send to the LLM, and match the mix of wording your users actually send.

How many labeled questions does your embedding eval have, and where did they come from?

Tomorrow: fine-tuning embeddings when general models miss your jargon

#AIEngineering #RAG #Embeddings #SemanticSearch #VectorSearch

## Facebook

Choosing embeddings: MTEB makes a good shortlist, and the test that decides is retrieval on your own docs with your users' questions.
In a 20-question test, questions that reused the docs' words tied three retrievers; everyday wording split them.

How many labeled questions does your embedding eval have?

#RAG #AIEngineering

## X thread

Tweet 1 (232 chars):
Choosing embeddings: the MTEB leaderboard is a shortlist. The score that decides is retrieval on your own docs with your users' questions.

In a 20-question test, the 10 that reused the docs' words tied three retrievers at 10 of 10.

Tweet 2 (253 chars):
MTEB paper (EACL 2023): "no particular text embedding method dominates across all tasks".

Its overall score mixes in classification and clustering. Sort by Retrieval and check the zero-shot %: MTEB's maintainers say top models train on benchmark tasks.

Tweet 3 (238 chars):
Stand-ins on 16 help-center docs (BM25, spaCy md and lg word vectors), 10 questions in everyday words, answer ranked 1st: BM25 2, md 5, lg 4.

All 20: md led at top 1 (15 vs 14), lg at top 3 (18 vs 15). Score at the k you send to the LLM.

Tweet 4 (198 chars):
With 20 questions, one question is 5 points, and md and lg disagreed at top 1 on 5 of them.

How many labeled questions does your embedding eval have, and where did they come from?

#RAG #Embeddings

## Document title

Choosing embeddings: benchmark on your own queries | RAG series

## hooks_log row

| RAG #29 | Which retriever wins depends on your test questions. Ten in the docs' own words put the answer 1st for BM25 and two vector models, 10 of 10 each. In everyday words: 2, 5 and 4. | Choosing embeddings off the MTEB leaderboard skips the deciding test: retrieval on your docs with your users' questions. | B (claim) |

## Caption shape

B (claim)

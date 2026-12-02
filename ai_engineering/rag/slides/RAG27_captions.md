Status: draft (2 Dec 2026: not posted; both rubric reviews returned revise; second review's blocking fixes applied, needs a fresh review)

## LinkedIn

Bi-encoders are what let dense retrieval scale: docs are embedded once, offline; each search embeds only the question.
1M docs, 1,000 questions: 1,001,000 model calls. A cross-encoder needs 1 billion.

A cross-encoder reads the question and the doc together, so there is no per-doc score to compute ahead of time. The Sentence Transformers docs put numbers on it: clustering 10,000 sentences takes about 65 hours with a cross-encoder and 5 seconds with a bi-encoder.

Encoding each doc without the question means one vector has to cover everything the doc says. In a small test (spaCy word vectors, averaged), "Can I get a refund on my card?" scored 0.779 against the refund sentence alone and 0.583 once that sentence sat on a 4-topic FAQ page. Its lead over the next doc fell from 0.249 to 0.053.

Three things that help:
- Keep chunks to one topic, so each vector stays close to what it says.
- Encode docs and questions with the same model (or its paired query encoder) and version. A model change means re-encoding the corpus.
- When the right doc lands in the top 100 but not the top 3, re-rank that shortlist with a cross-encoder.

What runs your retrieval today: a bi-encoder alone, or a bi-encoder plus a reranker?

Tomorrow: symmetric vs asymmetric embeddings

#AIEngineering #RAG #Embeddings

## Instagram

Bi-encoders are what let dense retrieval scale: docs are embedded once, offline; each search embeds only the question.
1M docs, 1,000 questions: 1,001,000 model calls. A cross-encoder needs 1 billion.

A cross-encoder reads the question and the doc together, so there is no per-doc score to compute ahead of time. The Sentence Transformers docs put numbers on it: clustering 10,000 sentences takes about 65 hours with a cross-encoder and 5 seconds with a bi-encoder.

Encoding each doc without the question means one vector has to cover everything the doc says. In a small test (spaCy word vectors, averaged), "Can I get a refund on my card?" scored 0.779 against the refund sentence alone and 0.583 once that sentence sat on a 4-topic FAQ page. Its lead over the next doc fell from 0.249 to 0.053.

Three things that help:
- Keep chunks to one topic, so each vector stays close to what it says.
- Encode docs and questions with the same model (or its paired query encoder) and version. A model change means re-encoding the corpus.
- When the right doc lands in the top 100 but not the top 3, re-rank that shortlist with a cross-encoder.

What runs your retrieval today: a bi-encoder alone, or a bi-encoder plus a reranker?

Tomorrow: symmetric vs asymmetric embeddings

#AIEngineering #RAG #Embeddings #SemanticSearch #VectorSearch

## Facebook

Bi-encoders are what let dense retrieval scale: docs are embedded once, offline; each search embeds only the question.
1M docs, 1,000 questions: 1,001,000 model calls. A cross-encoder needs 1 billion.

What runs your retrieval today: a bi-encoder alone, or a bi-encoder plus a reranker?

#RAG #AIEngineering

## X thread

Tweet 1 (244 chars):
Bi-encoders are what let dense retrieval scale: docs are embedded once, offline; each search embeds only the question.

1M docs and 1,000 questions: 1,001,000 model calls. A cross-encoder, which reads question and doc together, needs 1 billion.

Tweet 2 (256 chars):
The Sentence Transformers docs put numbers on it: clustering 10,000 sentences takes about 65 hours with a cross-encoder and 5 seconds with a bi-encoder.

A cross-encoder "does not produce a sentence embedding", so there is no doc vector to store and index.

Tweet 3 (213 chars):
One vector has to cover the whole doc. In a small test, "Can I get a refund on my card?" scored 0.779 against the refund sentence alone, 0.583 inside a 4-topic FAQ page. Its lead over 2nd fell from 0.249 to 0.053.

Tweet 4 (254 chars):
Keep chunks single-topic, use one model (or encoder pair) for docs and questions, and re-rank the top 100 with a cross-encoder when top-3 precision matters.

What runs your retrieval today: bi-encoder alone, or bi-encoder plus reranker?

#RAG #Embeddings

## Document title

Bi-encoders: embed docs once, search fast | RAG series

## hooks_log row

| RAG #27 | Your docs get embedded once, offline, so each search runs the model on the question alone. Each doc's vector is fixed before any question arrives. | Bi-encoders are what let dense retrieval scale: docs are embedded once, offline; each search embeds only the question. | B (claim) |

## Caption shape

B (claim)

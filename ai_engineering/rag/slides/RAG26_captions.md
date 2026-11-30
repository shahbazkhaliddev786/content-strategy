Status: draft (not posted 30 Nov after two revise verdicts: 1st review accuracy (dot-product length claim needed positive cosine, Sentence Transformers version), 2nd review (slide 9 'each model card' overclaim, mirrored line on slide 3, hook pattern too close to RAG #25); second review's fixes applied, needs a fresh review)

## LinkedIn

Cosine vs dot product vs L2: on raw embeddings, they can pick different docs for the same question.
Normalize the vectors to length 1 and all three give one ranking.

In a small test with 5 made-up help-centre docs (spaCy en_core_web_md word vectors, averaged), "How do I invite a colleague?" went to the Seats doc under cosine and L2. Dot product picked Invoices, because the Invoices vector is longer: 4.35 against 3.61.

Three takeaways:
- Unit-length vectors: one ranking for all three. Squared L2 equals 2 − 2 × cosine.
- FAISS IndexFlatIP on raw vectors is dot product. For cosine, run faiss.normalize_L2 on docs and queries.
- FAISS IndexFlatL2 returns squared distances: 20.03 here is 4.475².

The pgvector README: for vectors "normalized to length 1 (like OpenAI embeddings), use inner product for best performance." And check the model card: Sentence Transformers lists models "tuned to be used with the dot-product similarity score".

Which metric is your vector index set to, and did you pick it or keep the default?

Tomorrow: bi-encoders

#AIEngineering #RAG #VectorSearch

## Instagram

Cosine vs dot product vs L2: on raw embeddings, they can pick different docs for the same question.
Normalize the vectors to length 1 and all three give one ranking.

In a small test with 5 made-up help-centre docs (spaCy en_core_web_md word vectors, averaged), "How do I invite a colleague?" went to the Seats doc under cosine and L2. Dot product picked Invoices, because the Invoices vector is longer: 4.35 against 3.61.

Three takeaways:
- Unit-length vectors: one ranking for all three. Squared L2 equals 2 − 2 × cosine.
- FAISS IndexFlatIP on raw vectors is dot product. For cosine, run faiss.normalize_L2 on docs and queries.
- FAISS IndexFlatL2 returns squared distances: 20.03 here is 4.475².

The pgvector README: for vectors "normalized to length 1 (like OpenAI embeddings), use inner product for best performance." And check the model card: Sentence Transformers lists models "tuned to be used with the dot-product similarity score".

Which metric is your vector index set to, and did you pick it or keep the default?

Tomorrow: bi-encoders

#AIEngineering #RAG #VectorSearch #Embeddings #SemanticSearch

## Facebook

Cosine vs dot product vs L2: on raw embeddings, they can pick different docs for the same question.
Normalize the vectors to length 1 and all three give one ranking.

Which metric is your vector index set to, and did you pick it or keep the default?

#RAG #AIEngineering

## X thread

Tweet 1 (227 chars):
Cosine vs dot product vs L2: on raw embeddings, dot product ranked the Invoices doc 1st for "How do I invite a colleague?". Cosine and L2 ranked Seats 1st.

Normalize the vectors to length 1 and all three give the same ranking.

Tweet 2 (248 chars):
Cosine is the angle only. Dot product is the cosine of the angle times both vectors' lengths. L2 is straight-line distance.

The Invoices vector was longer (4.35 vs 3.61 for Seats), so it won on dot product at a wider angle (cosine 0.413 vs 0.453).

Tweet 3 (234 chars):
Two FAISS gotchas from the same test:
- IndexFlatIP on raw vectors is dot product. For cosine, run faiss.normalize_L2 on docs and queries.
- IndexFlatL2 returns squared distances: 20.03 is 4.475². Take the root before an L2 threshold.

Tweet 4 (237 chars):
Use the metric the model card names. Sentence Transformers lists models "tuned to be used with the dot-product similarity score"; models with unit-length output work with all three.

Which metric is your index set to?

#RAG #VectorSearch

## Document title

Cosine vs dot product vs L2 | RAG series

## hooks_log row

| RAG #26 | Same question, three metrics: dot product put Invoices 1st for "How do I invite a colleague?" because its vector is longer. Normalize and all three agree. | Cosine vs dot product vs L2: on raw embeddings, they can pick different docs for the same question. | C (checklist preview) |

## Caption shape

C (checklist preview)

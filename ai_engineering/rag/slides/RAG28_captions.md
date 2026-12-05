Status: posted 5 Dec 2026 (carried over from 4 Dec; 5 Dec: caption reworked to shape C, fresh review passed)

## LinkedIn

Symmetric vs asymmetric embeddings: RAG over doc chunks is asymmetric search, a short question against a longer passage.
Pick a model trained for that pairing and feed it its prefixes.

The Sentence Transformers docs split semantic search in two. Symmetric: query and corpus entries "of about the same length", such as duplicate questions. Asymmetric: "a short query (like a question or some keywords)" against a longer paragraph.

In a stand-in test (averaged spaCy word vectors, no pair training), "How do I reset my password?" ranked "How do I reset my router?" 1st at 0.948 and the reset steps 3rd at 0.743. Shared words decided the order. No E5 or BGE model ran here.

Three lines from the cheat sheet:
- Prefixes: copy them from the model card. E5 uses "query: " and "passage: "; BGE v1.5 adds an instruction to queries only.
- Store the prefixes with the index. A missing one raises no error, and E5's card warns of "a performance degradation".
- A new doc prefix means re-embedding the corpus.

Symmetric still fits duplicate detection and matching a question to stored FAQ questions.

Where does your retrieval add its query prefix: in your own code, or from the model's saved prompts?

Tomorrow: choosing embeddings without trusting the leaderboard

#AIEngineering #RAG #Embeddings

## Instagram

Symmetric vs asymmetric embeddings: RAG over doc chunks is asymmetric search, a short question against a longer passage.
Pick a model trained for that pairing and feed it its prefixes.

The Sentence Transformers docs split semantic search in two. Symmetric: query and corpus entries "of about the same length", such as duplicate questions. Asymmetric: "a short query (like a question or some keywords)" against a longer paragraph.

In a stand-in test (averaged spaCy word vectors, no pair training), "How do I reset my password?" ranked "How do I reset my router?" 1st at 0.948 and the reset steps 3rd at 0.743. Shared words decided the order. No E5 or BGE model ran here.

Three lines from the cheat sheet:
- Prefixes: copy them from the model card. E5 uses "query: " and "passage: "; BGE v1.5 adds an instruction to queries only.
- Store the prefixes with the index. A missing one raises no error, and E5's card warns of "a performance degradation".
- A new doc prefix means re-embedding the corpus.

Symmetric still fits duplicate detection and matching a question to stored FAQ questions.

Where does your retrieval add its query prefix: in your own code, or from the model's saved prompts?

Tomorrow: choosing embeddings without trusting the leaderboard

#AIEngineering #RAG #Embeddings #SemanticSearch #VectorSearch

## Facebook

Symmetric vs asymmetric embeddings: RAG over doc chunks is asymmetric search, a short question against a longer passage.
Pick a model trained for that pairing, and copy its query and passage prefixes from the model card.

Which embedding model runs your retrieval, and do you set its query prefix yourself?

#RAG #AIEngineering

## X thread

Tweet 1 (196 chars):
Symmetric vs asymmetric embeddings: per the Sentence Transformers docs, RAG over doc chunks is asymmetric search, a short query against a longer passage.

Asymmetric models train for that pairing.

Tweet 2 (239 chars):
A stand-in (averaged word vectors, no pair training) for "How do I reset my password?": "How do I reset my router?" 0.948, "How do I change my username?" 0.860, the reset steps 0.743.

They follow shared words. No E5 or BGE model ran here.

Tweet 3 (231 chars):
Asymmetric models train on (query, passage) pairs such as MS MARCO. Many tag each side: E5 wants "query: " and "passage: ".

Its model card: "Yes, this is how the model is trained, otherwise you will see a performance degradation."

Tweet 4 (227 chars):
Copy prefixes from the model card (BGE v1.5: queries only), store them with the index, and re-embed when the doc prefix changes.

Where does your query prefix get added: your code or the model's saved prompts?

#RAG #Embeddings

## Document title

Symmetric vs asymmetric embeddings: query and passage prefixes | RAG series

## hooks_log row

| RAG #28 | A 6-word question and the 29-word chunk that answers it are different kinds of text. Asymmetric models, such as E5 with its query and passage prefixes, are trained for that pairing. | Symmetric vs asymmetric embeddings: RAG over doc chunks is asymmetric search, a short question against a longer passage. | C (checklist preview) |

## Caption shape

C (checklist preview)

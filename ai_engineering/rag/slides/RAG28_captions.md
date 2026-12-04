Status: draft (not posted 4 Dec 2026: two rubric reviews returned revise; the second review's fixes are applied, needs a fresh review; the caption now reads as shape B, the same as RAG #27, so rework it to A or C)

## LinkedIn

RAG over doc chunks is asymmetric search, per the Sentence Transformers docs: short query, longer passage.
Symmetric embedding models treat both inputs alike; asymmetric ones train for that pairing.

A stand-in shows the risk: spaCy word vectors, averaged, with no pair training, scored "How do I reset my router?" 0.948, "How do I change my username?" 0.860 and the reset steps 0.743 for "How do I reset my password?". They follow shared words. No E5 or BGE model ran in this test.

Asymmetric models train on (query, passage) pairs such as MS MARCO, and many mark each side with a prefix. E5's model card, on whether you need "query: " and "passage: ": "Yes, this is how the model is trained, otherwise you will see a performance degradation."

Check three things:
- Copy the prefixes from the model card. E5 prefixes both sides; BGE v1.5 adds an instruction to queries only.
- Store the prefixes with the index. A missing one raises no error.
- A new doc prefix means re-embedding the corpus.

Symmetric still fits duplicate detection and matching a question to stored FAQ questions.

Where does your retrieval add its query prefix: in your own code, or from the model's saved prompts?

Tomorrow: choosing embeddings without trusting the leaderboard

#AIEngineering #RAG #Embeddings

## Instagram

RAG over doc chunks is asymmetric search, per the Sentence Transformers docs: short query, longer passage.
Symmetric embedding models treat both inputs alike; asymmetric ones train for that pairing.

A stand-in shows the risk: spaCy word vectors, averaged, with no pair training, scored "How do I reset my router?" 0.948, "How do I change my username?" 0.860 and the reset steps 0.743 for "How do I reset my password?". They follow shared words. No E5 or BGE model ran in this test.

Asymmetric models train on (query, passage) pairs such as MS MARCO, and many mark each side with a prefix. E5's model card, on whether you need "query: " and "passage: ": "Yes, this is how the model is trained, otherwise you will see a performance degradation."

Check three things:
- Copy the prefixes from the model card. E5 prefixes both sides; BGE v1.5 adds an instruction to queries only.
- Store the prefixes with the index. A missing one raises no error.
- A new doc prefix means re-embedding the corpus.

Symmetric still fits duplicate detection and matching a question to stored FAQ questions.

Where does your retrieval add its query prefix: in your own code, or from the model's saved prompts?

Tomorrow: choosing embeddings without trusting the leaderboard

#AIEngineering #RAG #Embeddings #SemanticSearch #VectorSearch

## Facebook

RAG over doc chunks is asymmetric search, per the Sentence Transformers docs: short query, longer passage.
Symmetric embedding models treat both inputs alike; asymmetric ones train for that pairing.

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

| RAG #28 | A 6-word question and the 29-word chunk that answers it are different kinds of text. Asymmetric models, such as E5 with its query and passage prefixes, are trained for that pairing. | RAG over doc chunks is asymmetric search, per the Sentence Transformers docs: short query, longer passage. | B (claim) |

## Caption shape

B (claim)

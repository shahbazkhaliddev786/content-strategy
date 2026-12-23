Status: draft (22 Dec reviews returned revise; 23 Dec: 1st review revise, fixes applied, 2nd review passed; posted 23 Dec)

## LinkedIn

ScaNN can compress vectors so the scores that decide your top 10 stay accurate. Its anisotropic option is off unless you pass a threshold.

On 341,918 spaCy word vectors with 75-byte codes, ScaNN's anisotropic quantization carried 28% more squared error than plain codes. Its error on each query's true top-10 scores fell from 0.050 to 0.015.

The cause is in the codes. On average, plain codes pull a vector about 9% toward zero along its own direction, so close matches score too low. The anisotropic loss, from Google Research's ScaNN work, weighs that parallel error more for high-scoring pairs.

Two things to check in your own setup:
→ In scann 1.4.2, score_ah sets anisotropic_quantization_threshold to NaN unless you pass one. NaN trains plain codes.
→ Searching 50 buckets and re-scoring 100 candidates with full vectors, recall@10 was 0.90 with either setting. The gain was small: +0.01 recall@10 with a 10-item re-score, +0.03 with codes only.

The slides also cover bucket search, a full config and where ScaNN fits.

How many candidates do you re-score after an approximate search, and how did you pick that number?

Tomorrow: HNSW vs. IVF vs. PQ vs. LSH vs. ScaNN, which one when

#AIEngineering #RAG #VectorSearch

## Instagram

ScaNN can compress vectors so the scores that decide your top 10 stay accurate. Its anisotropic option is off unless you pass a threshold.

On 341,918 spaCy word vectors with 75-byte codes, ScaNN's anisotropic quantization carried 28% more squared error than plain codes. Its error on each query's true top-10 scores fell from 0.050 to 0.015.

The cause is in the codes. On average, plain codes pull a vector about 9% toward zero along its own direction, so close matches score too low. The anisotropic loss, from Google Research's ScaNN work, weighs that parallel error more for high-scoring pairs.

Two things to check in your own setup:
→ In scann 1.4.2, score_ah sets anisotropic_quantization_threshold to NaN unless you pass one. NaN trains plain codes.
→ Searching 50 buckets and re-scoring 100 candidates with full vectors, recall@10 was 0.90 with either setting. The gain was small: +0.01 recall@10 with a 10-item re-score, +0.03 with codes only.

The slides show the three stages, the error split and where ScaNN fits.

How many candidates do you re-score after an approximate search, and how did you pick that number?

Tomorrow: HNSW vs. IVF vs. PQ vs. LSH vs. ScaNN, which one when

#AIEngineering #RAG #VectorSearch #VectorDatabase #ScaNN

## Facebook

ScaNN trains its compressed vector codes to keep high scores accurate, accepting more error on low ones.
On 341,918 word vectors, its error on true top-10 scores fell from 0.050 to 0.015. In scann 1.4.2 that option is off until you pass anisotropic_quantization_threshold.

How many candidates do you re-score after a vector search?

#RAG #VectorSearch

## X thread

Tweet 1 (223 chars):
ScaNN can compress vectors so the scores that decide your top 10 stay accurate.

On 341,918 word vectors, its anisotropic codes carried 28% more squared error, and their error on true top-10 scores fell from 0.050 to 0.015.

Tweet 2 (220 chars):
On average, plain codes pull a vector about 9% toward zero along its own direction, so close matches score too low.

ScaNN's loss weighs that parallel error more for high-scoring pairs and lets the orthogonal error grow.

Tweet 3 (187 chars):
In scann 1.4.2, score_ah(2) sets anisotropic_quantization_threshold to NaN, which trains plain codes.

Pass 0.2 and recall@10 from the codes alone went from 0.72 to 0.75 on these vectors.

Tweet 4 (187 chars):
With 50 buckets and 100 candidates re-scored on full vectors, recall@10 was 0.90 with either setting.

How many candidates do you re-score after an approximate search?

#RAG #VectorSearch

## Document title

ScaNN anisotropic quantization | RAG series

## hooks_log row

| RAG #39 | With its anisotropic option on, ScaNN's codes carry 28% more squared error to keep top scores accurate. On 341,918 word vectors, error on true top-10 scores fell from 0.050 to 0.015. | ScaNN can compress vectors so the scores that decide your top 10 stay accurate. Its anisotropic option is off unless you pass a threshold. | B (claim) |

## Caption shape

B (claim)

Status: draft (11 Dec: not posted, both rubric reviews returned revise; second review's top fixes applied, needs a fresh review)

## LinkedIn

Cross-modal embeddings let a text query find a photo: in one shared CLIP space, 9 of 10 test queries ranked the right photo first.
Add 10 text chunks to the same index and only 2 of 10 did.

Measured with an OpenCLIP model (RN50, trained on YFCC-15M): for "a photo of a cup of coffee", the coffee photo scored 0.284. A help-doc chunk, "Invite a colleague from the Team page", scored 0.566. The photo came 5th.

CLIP trains an image encoder and a text encoder together (Radford et al., 2021: 400 million image–text pairs), so their outputs share one space. Text-to-text and text-to-image scores still sit on different scales, a result of what Liang et al. (NeurIPS 2022) call the modality gap. In this test, no photo scored above 0.303 for any query.

From the slides:
→ Keep photos and text chunks in separate indexes, each with its own score cutoff
→ Query the photo index with CLIP's text encoder; the chunk index can use your usual text model
→ Keep CLIP text short: its encoder reads 77 tokens, and two chunks that differed only after token 77 got identical vectors

If your RAG system retrieves images, do they share an index with your text chunks or have one of their own?

Tomorrow: embedding drift, when vectors from two models meet

#AIEngineering #RAG #MultimodalRAG

## Instagram

Cross-modal embeddings let a text query find a photo: in one shared CLIP space, 9 of 10 test queries ranked the right photo first.
Add 10 text chunks to the same index and only 2 of 10 did.

Measured with an OpenCLIP model (RN50, trained on YFCC-15M): for "a photo of a cup of coffee", the coffee photo scored 0.284. A help-doc chunk, "Invite a colleague from the Team page", scored 0.566. The photo came 5th.

CLIP trains an image encoder and a text encoder together (Radford et al., 2021: 400 million image–text pairs), so their outputs share one space. Text-to-text and text-to-image scores still sit on different scales, a result of what Liang et al. (NeurIPS 2022) call the modality gap. In this test, no photo scored above 0.303 for any query.

From the slides:
→ Keep photos and text chunks in separate indexes, each with its own score cutoff
→ Query the photo index with CLIP's text encoder; the chunk index can use your usual text model
→ Keep CLIP text short: its encoder reads 77 tokens, and two chunks that differed only after token 77 got identical vectors

If your RAG system retrieves images, do they share an index with your text chunks or have one of their own?

Tomorrow: embedding drift, when vectors from two models meet

#AIEngineering #RAG #MultimodalRAG #Embeddings #VectorSearch

## Facebook

Cross-modal embeddings put text and photos in one space: a CLIP model found the right photo for 9 of 10 text queries.
Mix 10 text chunks into the same index and the right photo came first for only 2 of 10. For "a photo of a cup of coffee", a chunk about inviting a colleague scored 0.566; the coffee photo, 0.284.

Do your images share an index with your text?

#RAG #MultimodalRAG

## X thread

Tweet 1 (190 chars):
Cross-modal embeddings let a text query find a photo. In one shared CLIP space, 9 of 10 test queries ranked the right photo first.

Put 10 text chunks in the same index and only 2 of 10 did.

Tweet 2 (204 chars):
Query: "a photo of a cup of coffee" (OpenCLIP RN50, trained on YFCC-15M)

Coffee photo: 0.284
"Invite a colleague from the Team page": 0.566

The photo came 5th. No photo scored above 0.303 for any query.

Tweet 3 (264 chars):
CLIP trains an image encoder and a text encoder together (Radford et al., 2021: 400M image–text pairs), so the outputs share one space.

Text-to-text and text-to-image scores still sit on different scales, a result of the modality gap (Liang et al., NeurIPS 2022).

Tweet 4 (243 chars):
Keep photos in their own index, with their own score cutoff.

Keep CLIP text short: it reads 77 tokens, and two chunks that differed only after token 77 got identical vectors.

Do your images share an index with your text?

#RAG #MultimodalRAG

## Document title

Cross-modal embeddings for text and image search | RAG series

## hooks_log row

| RAG #32 | In one CLIP index with text chunks, "a photo of a cup of coffee" ranks the coffee photo 5th, behind a help doc on inviting a colleague. Keep photos in their own index. | Cross-modal embeddings let a text query find a photo: in one shared CLIP space, 9 of 10 test queries ranked the right photo first. | A (story) |

## Caption shape

A (story)

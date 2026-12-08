Status: posted 8 Dec 2026 (1st fresh review revise: stand-in not disclosed on Facebook, X and the Instagram set; fixed; 2nd review passed)

## LinkedIn

Fine-tuning embeddings narrows the gap when your docs use internal codenames and your users ask in plain words.
"roll back a bad deploy" ranked the Kestrel deploy doc 5th of 12 with a general model.

A general model has no link between "Kestrel" and deploys. In spaCy's word vectors, kestrel's nearest neighbours are sparrowhawk and peregrine.

Fine-tuning trains the space on pairs: a question and the doc that answers it, often with a wrong doc as the negative. Triplet loss, as Sentence Transformers writes it: max(||anchor − positive|| − ||anchor − negative|| + margin, 0).

This post's stand-in: a linear layer on spaCy vectors, trained on 24 pairs from 12 wiki docs. On 24 held-out questions, the answer ranked 1st for 17, up from 8. The training questions scored 24 of 24, so only held-out questions count. One held-out question got worse (1st to 4th), and a separate help-center set went from 14 to 15 of 20.

Reach for it after a good base model and your own eval show the gap, and budget for re-embedding the whole corpus.

Which internal term does your search keep missing?

Tomorrow: Matryoshka embeddings, one vector in many sizes

#AIEngineering #RAG #FineTuning

## Instagram

Fine-tuning embeddings narrows the gap when your docs use internal codenames and your users ask in plain words.
"roll back a bad deploy" ranked the Kestrel deploy doc 5th of 12 with a general model.

A general model has no link between "Kestrel" and deploys. In spaCy's word vectors, kestrel's nearest neighbours are sparrowhawk and peregrine.

Fine-tuning trains the space on pairs: a question and the doc that answers it, often with a wrong doc as the negative. Triplet loss, as Sentence Transformers writes it: max(||anchor − positive|| − ||anchor − negative|| + margin, 0).

This post's stand-in: a linear layer on spaCy vectors, trained on 24 pairs from 12 wiki docs. On 24 held-out questions, the answer ranked 1st for 17, up from 8. The training questions scored 24 of 24, so only held-out questions count. One held-out question got worse (1st to 4th), and a separate help-center set went from 14 to 15 of 20.

Reach for it after a good base model and your own eval show the gap, and budget for re-embedding the whole corpus.

Which internal term does your search keep missing?

Tomorrow: Matryoshka embeddings, one vector in many sizes

#AIEngineering #RAG #FineTuning #Embeddings #SemanticSearch

## Facebook

Fine-tuning embeddings helps when your docs use internal codenames and users ask in plain words.
In a small stand-in test (a linear layer trained on spaCy word vectors), 24 question–doc pairs took held-out questions answered 1st from 8 of 24 to 17.

Which internal term does your search keep missing?

#RAG #AIEngineering

## X thread

Tweet 1 (274 chars):
Fine-tuning embeddings: when your docs say "Kestrel" and users ask "roll back a bad deploy", a general model ranked the right doc 5th of 12.

Stand-in test (a linear layer on spaCy word vectors): 24 question–doc pairs took held-out questions answered 1st from 8 of 24 to 17.

Tweet 2 (272 chars):
Triplet loss, as Sentence Transformers writes it:
max(||anchor − positive|| − ||anchor − negative|| + margin, 0)

Anchor: the question. Positive: its doc. Negative: a wrong doc. The stand-in used margin 0.5. For a real model, MultipleNegativesRankingLoss needs only pairs.

Tweet 3 (243 chars):
The training questions scored 24 of 24. Only held-out questions say what carries over.

Read every question too: one held-out question went from 1st to 4th. And recheck a general set: help-center questions went from 14 to 15 of 20 in this run.

Tweet 4 (182 chars):
Fine-tune after a good base model and your own eval prove the gap, and budget for re-embedding the whole corpus.

Which internal term does your search keep missing?

#RAG #FineTuning

## Document title

Fine-tuning embeddings for your own jargon | RAG series

## hooks_log row

| RAG #30 | Kestrel, your deploy doc, ranked 5th for "roll back a bad deploy" on a general model. In a small stand-in test, 24 training pairs lifted held-out questions answered 1st from 8 of 24 to 17. | Fine-tuning embeddings narrows the gap when your docs use internal codenames and your users ask in plain words. | A (story) |

## Caption shape

A (story)

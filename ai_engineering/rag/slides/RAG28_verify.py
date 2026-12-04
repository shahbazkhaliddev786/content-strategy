"""Re-run every example on the RAG #28 slides (symmetric vs asymmetric embeddings) and check the slide text against it.

Run: python3 ai_engineering/rag/slides/RAG28_verify.py
Installs what it needs on first run: spaCy, en_core_web_md 3.8.0 (from the spaCy models release on GitHub)
and the sentence-transformers 6.3.0 wheel (no dependencies; its source is read, no model is loaded).
Symmetric stand-in encoder: the mean of the word vectors of every token in a text (punctuation dropped),
applied the same way to the query and each corpus entry. Cosine is symmetric, so the inputs can swap places.
No asymmetric model runs here (Hugging Face is not reachable from the sandbox); the E5 and BGE prefixes on the
slides are quoted from their model cards (see RAG28_sources.md).
"""
import importlib, json, re, subprocess, sys
from pathlib import Path
REL = "https://github.com/explosion/spacy-models/releases/download/"
def ensure(mod, pkg, nodeps=False):
    try:
        importlib.import_module(mod)
    except ImportError:
        cmd = [sys.executable, "-m", "pip", "install", "-q", "--break-system-packages"] + (["--no-deps"] if nodeps else []) + [pkg]
        subprocess.run(cmd, check=True)
ensure("spacy", "spacy")
ensure("en_core_web_md", REL + "en_core_web_md-3.8.0/en_core_web_md-3.8.0-py3-none-any.whl")
import importlib.metadata as im
try:
    im.version("sentence-transformers")
except im.PackageNotFoundError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "--no-deps", "sentence-transformers==6.3.0"], check=True)

import numpy as np, spacy

HERE = Path(__file__).parent
POST = json.loads((HERE / "RAG28.json").read_text())
S = POST["slides"]
slide = lambda p: next(s for s in S if s.get("title", "").startswith(p))
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("!!", "")
alltext = lambda sl: plain(json.dumps(sl, ensure_ascii=False))
ok = []
def check(name, cond):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name)

check("en_core_web_md 3.8.0", im.version("en_core_web_md") == "3.8.0")
MD = spacy.load("en_core_web_md")
def embed(text):
    return np.mean([t.vector for t in MD(text) if not t.is_punct and t.has_vector], axis=0)
cos = lambda a, b: float(a @ b / np.linalg.norm(a) / np.linalg.norm(b))
f3 = lambda x: f"{x:.3f}"
nwords = lambda t: len([x for x in MD(t) if not x.is_punct])

Q = "How do I reset my password?"
ANSWER = ("Open Settings, choose Security and click Send reset link. We email a link that stays valid for 30 minutes, "
          "and the new password must have at least 12 characters.")
CORPUS = {
    "Answer": ANSWER,
    "Router": "How do I reset my router?",
    "Username": "How do I change my username?",
    "Billing": "Invoices are emailed on the first day of each month and list every seat on the plan.",
}

# Cover
cover = S[0]
check("cover title and no series", cover["title"] == "[Symmetric] vs / asymmetric" and POST["series"] is None)
check("cover hook: 6-word question, 29-word chunk", "6-word question" in cover["hook"] and "29-word chunk" in cover["hook"])

# Slide: two shapes of text
sl = slide("Two shapes")
o = sl["visuals"][0]["options"]
check("query is 6 words", nwords(Q) == 6 and o[0]["tag"] == "6 words" and o[0]["output"] == Q)
check("lead says 6-word question, 29-word chunk", "6-word question" in sl["text"] and "29-word chunk" in sl["text"])
check("answer is 29 words", nwords(ANSWER) == 29 and o[1]["tag"] == "29 words"
      and ANSWER.startswith(o[1]["output"].rstrip("…")))

# Slide: symmetric, either side
sl = slide("Symmetric: / either")
p = cos(embed("How to learn Python online?"), embed("How to learn Python on the web?"))
check(f"paraphrase cosine {f3(p)}", f3(p) in alltext(sl))
qv, av = embed(Q), embed(ANSWER)
check("cosine is symmetric (inputs can swap)", abs(cos(qv, av) - cos(av, qv)) < 1e-6)

# Slide: questions find questions
sl = slide("Questions find")
scores = {k: cos(qv, embed(v)) for k, v in CORPUS.items()}
rank = sorted(scores, key=lambda k: -scores[k])
print("  ranking:", [(k, f3(scores[k])) for k in rank])
check("ranking: router, username, answer, billing", rank == ["Router", "Username", "Answer", "Billing"])
opts = sl["visuals"][0]["options"]
for opt, k in zip(opts, rank):
    check(f"{opt['setting']} = {k} at {f3(scores[k])}", opt["tag"] == f3(scores[k])
          and CORPUS[k].startswith(opt["output"].rstrip("…")))
check("answer marked 3rd", opts[2]["note"] == "The answer")
words = lambda t: {x.lower_ for x in MD(t) if not x.is_punct}
check("shared words: how do i my (+ reset for router)", {"how", "do", "i", "my"} <= words(CORPUS["Username"]) & words(Q)
      and words(CORPUS["Router"]) & words(Q) == {"how", "do", "i", "my", "reset"})
check("answer shares only reset and password with the query", words(ANSWER) & words(Q) == {"reset", "password"})

# Slide: each model has its own prefix (stand-in with E5 prefixes)
sl = slide("Each model")
pre_q = {k: cos(embed("query: " + Q), embed("passage: " + v)) for k, v in CORPUS.items()}
rank_p = sorted(pre_q, key=lambda k: -pre_q[k])
print("  with prefixes:", [(k, f3(pre_q[k])) for k in rank_p])
check("prefixes move every score", all(f3(pre_q[k]) != f3(scores[k]) for k in CORPUS))
check("answer stays 3rd with prefixes", rank_p.index("Answer") == 2)
check("slide says every score moved, answer stayed 3rd", "Every score moved; the answer stayed 3rd" in alltext(sl))
check("BGE instruction text", "Represent this sentence for searching relevant passages: " in alltext(sl))

# Slide: Sentence Transformers prompts (source of 6.3.0)
check("sentence-transformers 6.3.0", im.version("sentence-transformers") == "6.3.0")
f = next(f for f in im.files("sentence-transformers") if str(f).replace("\\", "/") == "sentence_transformers/sentence_transformer/model.py")
src = Path(f.locate()).read_text()
check("ST: encode_document tries document, passage, corpus", 'for candidate_prompt_name in ["document", "passage", "corpus"]' in src)
check("ST: encode_query uses the query prompt", 'if prompt_name is None and prompt is None and "query" in self.prompts:' in src)
check("ST: no saved prompts -> identical embeddings", "then all three\n            methods will return identical embeddings" in src)
check("ST: constructor takes prompts", "prompts: dict[str, str] | None = None," in src)

# Instagram set and cover promises
ig = [s for s in S if s.get("instagram", True)]
check(f"Instagram has {len(ig)} slides (<= 10)", len(ig) <= 10)
check("LinkedIn 10-15 slides", 10 <= len(S) <= 15)
for title in ("Two shapes", "Questions find", "Prefixes name", "Each model", "Symmetric or"):
    check(f"promised slide on Instagram: {title}", slide(title).get("instagram", True))

print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

"""Re-run every example on the RAG #27 slides (bi-encoders) and check the slide text against it.

Run: python3 ai_engineering/rag/slides/RAG27_verify.py
Installs what it needs on first run: spaCy, en_core_web_md 3.8.0 (from the spaCy models release on GitHub),
faiss-cpu, and the sentence-transformers wheel (no dependencies; its source is read, no model is loaded).
The five help-centre docs are the made-up test set from RAG #25 and #26, built below.
Stand-in encoder: the average of the word vectors of a text's content words (spaCy stop words and
punctuation dropped), applied to the question and each doc separately, the way a bi-encoder works.
"""
import importlib, json, re, subprocess, sys, time, zipfile, glob, tempfile
from pathlib import Path
REL = "https://github.com/explosion/spacy-models/releases/download/"
def ensure(mod, pkg):
    try:
        importlib.import_module(mod)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", pkg], check=True)
for mod, pkg in (("spacy", "spacy"), ("faiss", "faiss-cpu"),
                 ("en_core_web_md", REL + "en_core_web_md-3.8.0/en_core_web_md-3.8.0-py3-none-any.whl")):
    ensure(mod, pkg)

import importlib.metadata as im
import numpy as np, spacy, faiss

HERE = Path(__file__).parent
POST = json.loads((HERE / "RAG27.json").read_text())
S = POST["slides"]
slide = lambda p: next(s for s in S if s.get("title", "").startswith(p))
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("!!", "").replace("‌", "")
alltext = lambda sl: plain(json.dumps(sl, ensure_ascii=False))
ok = []
def check(name, cond):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name)

check("en_core_web_md 3.8.0", im.version("en_core_web_md") == "3.8.0")
MD = spacy.load("en_core_web_md")
def embed(text):
    doc = MD(text)
    return np.mean([t.vector for t in doc if not t.is_stop and not t.is_punct and t.has_vector], axis=0).astype("float32")
cos = lambda a, b: float(a @ b / np.linalg.norm(a) / np.linalg.norm(b))
f3 = lambda x: f"{x:.3f}"

DOCS = {
    "Refunds": "Refunds are issued to the original card within 5 business days.",
    "Password": "Reset your password from the login page.",
    "Invoices": "Invoices are emailed on the first day of each month.",
    "Export": "Export your data as a CSV file from Settings.",
    "Seats": "Add team members from the Seats page.",
}
# The 4-topic FAQ page: the other three sentences first, the refund sentence last.
FAQ = " ".join([DOCS["Password"], DOCS["Export"], DOCS["Seats"], DOCS["Refunds"]])
Q = "Can I get a refund on my card?"
X = {k: embed(v) for k, v in DOCS.items()}
qv = embed(Q)

# Cover
cover = S[0]
check("cover: title [Bi-encoders], no series", cover["title"] == "[Bi-encoders]" and POST["series"] is None)

# Slide: two texts encoded apart
s = slide("Two texts"); code = plain(s["visuals"][0]["code"])
check("encoded apart: cos(refund question, Refunds doc) = 0.779", f3(cos(qv, X["Refunds"])) == "0.779" and "0.779" in code)
check("encoded apart: doc vector is the same whatever the question",
      np.array_equal(embed(DOCS["Refunds"]), X["Refunds"]))

# Slide: count the model calls (arithmetic)
s = slide("Count the"); t = alltext(s)
N, Qn = 1_000_000, 1_000
check("calls: bi-encoder 1,001,000", f"{N + Qn:,}" == "1,001,000" and "1,001,000" in t)
check("calls: cross-encoder 1,000,000,000", f"{N * Qn:,}" == "1,000,000,000" and "1,000,000,000" in t)
check("calls: ST docs 65 hours vs 5 seconds quoted", "65 hours" in t and "5 seconds" in t and "10,000 sentences" in t)

# Slide: search is a lookup (timing on this machine; see sources)
s = slide("Search becomes"); t = alltext(s)
faiss.omp_set_num_threads(1)
rng = np.random.default_rng(0)
V = rng.standard_normal((100_000, 300)).astype("float32"); faiss.normalize_L2(V)
idx = faiss.IndexFlatIP(300); idx.add(V)
qq = rng.standard_normal((1, 300)).astype("float32"); faiss.normalize_L2(qq)
ts = []
for _ in range(50):
    t0 = time.perf_counter(); idx.search(qq, 5); ts.append(time.perf_counter() - t0)
med = float(np.median(ts)) * 1000
print(f"     (median search {med:.2f} ms on this machine; slide says 4–11 ms, measured 2–3 Dec 2026)")
check("lookup: exact search over 100,000 x 300 in milliseconds (slide: 4–11 ms across runs)", med < 15 and "4–11 ms" in t)
check("lookup: 120 MB of float32", V.nbytes / 1e6 == 120.0 and "120 MB" in t)

# Slide: one vector has to cover it all
s = slide("One vector has"); t = alltext(s)
alone = sorted(X, key=lambda k: cos(qv, X[k]), reverse=True)
check("cover-all: alone 1st 0.779, Invoices 2nd 0.530",
      alone[:2] == ["Refunds", "Invoices"] and f3(cos(qv, X["Invoices"])) == "0.530" and "0.779" in t and "Invoices 2nd at 0.530" in t)
X2 = {k: v for k, v in X.items() if k != "Refunds"}; X2["FAQ"] = embed(FAQ)
inside = sorted(X2, key=lambda k: cos(qv, X2[k]), reverse=True)
check("cover-all: FAQ page 1st at 0.583, Invoices 2nd", inside[:2] == ["FAQ", "Invoices"] and f3(cos(qv, X2["FAQ"])) == "0.583" and "0.583" in t)
lead_a = cos(qv, X["Refunds"]) - cos(qv, X["Invoices"]); lead_b = cos(qv, X2["FAQ"]) - cos(qv, X2["Invoices"])
check(f"cover-all: lead {f3(lead_a)} -> {f3(lead_b)}", f3(lead_a) == "0.249" and f3(lead_b) == "0.053" and "0.249 → 0.053" in t)
check("cover-all: FAQ has 4 topics incl. password, export, seats", FAQ.count(".") == 4 and all(w in t for w in ("password", "export", "seats")))

# Sentence Transformers source and docs (6.3.0 wheel; docs quoted in sources)
whl_dir = Path(tempfile.mkdtemp())
subprocess.run([sys.executable, "-m", "pip", "download", "-q", "--no-deps", "sentence-transformers==6.3.0", "-d", str(whl_dir)], check=True)
src = zipfile.ZipFile(glob.glob(str(whl_dir / "sentence_transformers-6.3.0-*.whl"))[0]).read(
    "sentence_transformers/sentence_transformer/model.py").decode()
check("ST 6.3: encode_query and encode_document exist", "def encode_query(" in src and "def encode_document(" in src)
check("ST 6.3: encode_query uses the 'query' prompt if defined", 'if prompt_name is None and prompt is None and "query" in self.prompts:' in src)
check("ST 6.3: encode_document tries document, passage, corpus", '["document", "passage", "corpus"]' in src)
t = alltext(slide("Two calls"))
check("code slide names encode_query, encode_document, similarity, 6.3",
      all(w in t for w in ("encode_query", "encode_document", "model.similarity", "6.3")))
t = alltext(slide("What the vector"))
check("misses: quote 'does not produce a sentence embedding' and ~100 candidates", "does not produce a sentence embedding" in t and "about 100 candidates" in t)

# Structure
counts = {"linkedin": len(S), "instagram": sum(1 for s in S if s.get("instagram", True))}
check(f"slide counts {counts}", 10 <= counts["linkedin"] <= 15 and counts["instagram"] <= 10)
ig_titles = " ".join(s.get("title", "") for s in S if s.get("instagram", True))
check("inside list promises only Instagram slides",
      all(w in ig_titles for w in ("apart", "offline", "calls", "cover", "rerank")))

print(f"\n{sum(ok)}/{len(ok)} checks")
print("ALL PASS" if all(ok) else "SOME FAILED")
sys.exit(0 if all(ok) else 1)

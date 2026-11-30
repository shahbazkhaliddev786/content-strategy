"""Re-run every example on the RAG #26 slides (cosine vs dot product vs L2) and check the slide text against it.

Run: python3 ai_engineering/rag/slides/RAG26_verify.py
Installs what it needs on first run: spaCy, en_core_web_md 3.8.0 (from the spaCy models release on GitHub)
and faiss-cpu.
The five help-centre docs and the four questions are the made-up test set from RAG #25, built below.
Embedding: the average of the word vectors of a text's content words (spaCy stop words and punctuation
dropped). Vectors are not normalized unless a check says so.
"""
import importlib, json, re, subprocess, sys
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
POST = json.loads((HERE / "RAG26.json").read_text())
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

DOCS = {
    "Refunds": "Refunds are issued to the original card within 5 business days.",
    "Password": "Reset your password from the login page.",
    "Invoices": "Invoices are emailed on the first day of each month.",
    "Export": "Export your data as a CSV file from Settings.",
    "Seats": "Add team members from the Seats page.",
}
QS = ["How do I get my money back?", "Can I download everything as a spreadsheet?",
      "When will I be billed?", "How do I invite a colleague?"]
K = list(DOCS); X = np.stack([embed(DOCS[k]) for k in K])
norm = {k: float(np.linalg.norm(x)) for k, x in zip(K, X)}
def scores(q):
    qv = embed(q)
    cos = {k: float(qv @ x / np.linalg.norm(qv) / np.linalg.norm(x)) for k, x in zip(K, X)}
    dot = {k: float(qv @ x) for k, x in zip(K, X)}
    l2 = {k: float(np.linalg.norm(qv - x)) for k, x in zip(K, X)}
    return cos, dot, l2
rank = lambda d, rev=True: sorted(d, key=d.get, reverse=rev)
f2 = lambda x: f"{x:.2f}"; f3 = lambda x: f"{x:.3f}"

# Cover
cover = S[0]
cos, dot, l2 = scores("How do I invite a colleague?")
check("cover: colleague question -> dot picks Invoices, cosine and L2 pick Seats",
      rank(dot)[0] == "Invoices" and rank(cos)[0] == "Seats" and rank(l2, False)[0] == "Seats"
      and "Invoices 1st" in cover["hook"] and "all three agree" in cover["hook"])
check("cover: series line Embeddings 101 part 2 of 2", POST["series"] == {"name": "Embeddings 101", "part": 2, "of": 2})

# Slide: three ways (formulas)
a, b = embed("refund"), embed(DOCS["Seats"])
c = float(a @ b / np.linalg.norm(a) / np.linalg.norm(b))
check("formulas: cosine in [-1, 1], dot = cos * |a||b|",
      -1 <= c <= 1 and abs(float(a @ b) - c * np.linalg.norm(a) * np.linalg.norm(b)) < 1e-3)

# Slide: lengths
s = slide("Doc vectors have"); code = plain(s["visuals"][0]["code"])
for k in K:
    check(f"lengths: |{k}| = {f2(norm[k])}", re.search(rf"\|{k}\|\s*=\s*{re.escape(f2(norm[k]))}", code))
check("lengths: listed longest first", [m for m in re.findall(r"\|(\w+)\|", code)] == sorted(K, key=norm.get, reverse=True))

# Slide: dot picks wrong doc
s = slide("Dot product picks"); t = alltext(s)
check("wrong doc: cosine Seats 0.453", rank(cos)[0] == "Seats" and f3(cos["Seats"]) == "0.453" and "0.453" in t)
check("wrong doc: L2 Seats 4.475", rank(l2, False)[0] == "Seats" and f3(l2["Seats"]) == "4.475" and "4.475" in t)
check("wrong doc: dot Invoices 8.51, Seats 2nd 7.75",
      rank(dot)[:2] == ["Invoices", "Seats"] and f2(dot["Invoices"]) == "8.51" and f2(dot["Seats"]) == "7.75" and "Seats 2nd at 7.75" in t)
check("wrong doc: Invoices cosine 0.413, lengths 4.35 vs 3.61",
      f3(cos["Invoices"]) == "0.413" and "0.413" in t and f2(norm["Invoices"]) == "4.35" and f2(norm["Seats"]) == "3.61")

# Slide: length reorders the rest
s = slide("Length reorders"); t = alltext(s)
cs, ds, ls = scores("Can I download everything as a spreadsheet?")
check("spreadsheet: cosine top 3", "Export 0.670 · Invoices 0.454 · Password 0.394" in t and rank(cs)[:3] == ["Export", "Invoices", "Password"]
      and [f3(cs[k]) for k in rank(cs)[:3]] == ["0.670", "0.454", "0.394"])
check("spreadsheet: dot top 3", "Export 16.35 · Password 11.32 · Invoices 10.69" in t and rank(ds)[:3] == ["Export", "Password", "Invoices"]
      and [f2(ds[k]) for k in rank(ds)[:3]] == ["16.35", "11.32", "10.69"])
check("spreadsheet: L2 top 3", "Export 4.12 · Invoices 5.19 · Refunds 5.73" in t and rank(ls, False)[:3] == ["Export", "Invoices", "Refunds"]
      and [f2(ls[k]) for k in rank(ls, False)[:3]] == ["4.12", "5.19", "5.73"])
check("spreadsheet: Password is the longest vector", max(norm, key=norm.get) == "Password")
same_top, diff3 = 0, 0
for q in QS:
    c_, d_, l_ = scores(q)
    same_top += rank(c_)[0] == rank(l_, False)[0]
    diff3 += rank(c_)[:3] != rank(l_, False)[:3]
check("L2 matches cosine top doc 4/4, top 3 differs 3/4", same_top == 4 and diff3 == 3 and "4 questions in the test" in t and "each time" in t and "3 of them" in t)
dot_wrong_top = sum(rank(scores(q)[1])[0] != rank(scores(q)[0])[0] for q in QS)
check("dot changes the top doc for 1 of 4 questions (colleague)", dot_wrong_top == 1)

# Slide: normalize
s = slide("Normalize, and"); code = plain(s["visuals"][0]["code"])
qv = embed("How do I invite a colleague?")[None].copy(); Xn = X.copy()
faiss.normalize_L2(Xn); faiss.normalize_L2(qv)
ip = faiss.IndexFlatIP(300); ip.add(Xn); Dip, Iip = ip.search(qv, 5)
fl = faiss.IndexFlatL2(300); fl.add(Xn); Dl2, Il2 = fl.search(qv, 5)
check("normalized: IP Seats 0.453, Invoices 0.413",
      [K[i] for i in Iip[0][:2]] == ["Seats", "Invoices"] and [f3(x) for x in Dip[0][:2]] == ["0.453", "0.413"]
      and "IndexFlatIP  Seats 0.453  Invoices 0.413" in code)
check("normalized: L2 Seats 1.095, Invoices 1.175",
      [K[i] for i in Il2[0][:2]] == ["Seats", "Invoices"] and [f3(x) for x in Dl2[0][:2]] == ["1.095", "1.175"]
      and "IndexFlatL2  Seats 1.095  Invoices 1.175" in code)
check("normalized: squared L2 = 2 - 2 cos", np.allclose(Dl2[0], 2 - 2 * Dip[0], atol=1e-5) and "1.095 = 2 - 2 × 0.453" in code)
check("normalized: all 5 docs in one order from both indexes", list(Iip[0]) == list(Il2[0]))
check("normalized: IP equals cosine", np.allclose(Dip[0], [cos[K[i]] for i in Iip[0]], atol=1e-5))

# Slide: FAISS raw
s = slide("FAISS: check"); code = plain(s["visuals"][0]["code"]); t = alltext(s)
qr = embed("How do I invite a colleague?")[None]
ip = faiss.IndexFlatIP(300); ip.add(X); D, I = ip.search(qr, 2)
check("raw IP: Invoices 8.51, Seats 7.75", [K[i] for i in I[0]] == ["Invoices", "Seats"]
      and [f2(x) for x in D[0]] == ["8.51", "7.75"] and "Invoices 8.51, Seats 7.75" in code)
fl = faiss.IndexFlatL2(300); fl.add(X); D, I = fl.search(qr, 2)
check("raw L2: Seats 20.03, Invoices 24.38 (squared)", [K[i] for i in I[0]] == ["Seats", "Invoices"]
      and [f2(x) for x in D[0]] == ["20.03", "24.38"] and "Seats 20.03, Invoices 24.38" in code)
check("raw L2: 20.03 = 4.475^2", abs(float(D[0][0]) - l2["Seats"] ** 2) < 1e-2 and "20.03 is 4.475²" in t)
check("faiss version recorded", bool(faiss.__version__))

# Slide: pgvector (documented, quotes from the README; see RAG26_sources.md)
t = alltext(slide("pgvector"))
for frag in ("<->", "<#>", "<=>", "vector_l2_ops", "vector_ip_ops", "vector_cosine_ops",
             "Add an index for each distance function you want to use.",
             "normalized to length 1 (like OpenAI embeddings), use inner product for best performance."):
    check(f"pgvector text has {frag[:40]}", frag in t)

# Slide: model card quotes (Sentence Transformers docs; see sources)
t = alltext(slide("Use the metric"))
check("model card quotes present", "tuned to be used with the dot-product similarity score" in t
      and "can be used with dot-product, cosine-similarity and Euclidean distance" in t and "6.3" in t and "model.similarity" in t)

# Structure
counts = {"linkedin": len(S), "instagram": sum(1 for s in S if s.get("instagram", True))}
check(f"slide counts {counts}", 10 <= counts["linkedin"] <= 15 and counts["instagram"] <= 10)
ig_titles = " ".join(s.get("title", "") for s in S if s.get("instagram", True))
check("inside list promises only Instagram slides",
      all(w in ig_titles for w in ("near", "wrong", "agree", "trained")))

print(f"\n{sum(ok)}/{len(ok)} checks")
print("ALL PASS" if all(ok) else "SOME FAILED")
sys.exit(0 if all(ok) else 1)

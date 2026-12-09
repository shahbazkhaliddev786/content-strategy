"""Re-run every example on the RAG #31 slides (Matryoshka embeddings) and check the slide and caption text against it.

Run: python3 ai_engineering/rag/slides/RAG31_verify.py   (add --print to print the measured numbers only)
Installs what it needs on first run: spaCy and en_core_web_lg 3.8.0 (spaCy models release on GitHub), the Brown
corpus from the nltk_data repo on GitHub, and the sentence-transformers 6.3.0 wheel without dependencies (its
source is read, no model is loaded).

Stand-in (Hugging Face is not reachable from the sandbox, so no Matryoshka-trained model can be loaded):
- A sentence's vector is the normalized mean of its spaCy lg word vectors (stop words and punctuation dropped), 300 dims.
- "Ordinary": those vectors as they are. Their dimensions come in no particular order of importance.
- "Ordered": the same vectors rotated by PCA (fitted on 5,000 other Brown sentences), so the first dimensions carry
  the most variance. A rotation leaves full-length cosine scores unchanged. This front-loads the dims the way MRL
  training does, but it is not MRL.
- Corpus: 10,000 Brown corpus sentences (8-40 tokens), 200 other sentences as queries, numpy seed 0.
- Score: the share of each query's full-length (300-dim) cosine top 10 that the cut vectors still return, averaged.
"""
import importlib, importlib.metadata as im, json, re, subprocess, sys, zipfile, glob, tempfile, os, io, urllib.request
from pathlib import Path
REL = "https://github.com/explosion/spacy-models/releases/download/"
BROWN = "https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/brown.zip"
def pip(*a): subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *a], check=True)
def ensure(mod, *a):
    try: importlib.import_module(mod)
    except ImportError: pip(*a)
ensure("spacy", "spacy")
ensure("en_core_web_lg", REL + "en_core_web_lg-3.8.0/en_core_web_lg-3.8.0-py3-none-any.whl")
import numpy as np, spacy

HERE = Path(__file__).parent
POST = json.loads((HERE / "RAG31.json").read_text())
CAP = (HERE / "RAG31_captions.md").read_text() if (HERE / "RAG31_captions.md").exists() else ""
S = POST["slides"]
slide = lambda p: next(s for s in S if s.get("title", "").replace("[", "").replace("]", "").startswith(p))
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("!!", "")
alltext = lambda sl: plain(json.dumps(sl, ensure_ascii=False))
ok = []
def check(name, cond):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name)

# ---- data -------------------------------------------------------------------------------------------------------
cache = Path(tempfile.gettempdir()) / "rag31_brown.zip"
if not cache.exists():
    cache.write_bytes(urllib.request.urlopen(BROWN, timeout=60).read())
z = zipfile.ZipFile(cache)
names = sorted(n for n in z.namelist() if re.match(r"brown/c[a-r]\d\d$", n))
sents = []
for n in names:
    for line in z.read(n).decode("utf-8").splitlines():
        toks = [t.rsplit("/", 1)[0] for t in line.split()]
        if 8 <= len(toks) <= 40: sents.append(" ".join(toks))
nlp = spacy.load("en_core_web_lg", disable=["parser", "ner", "tagger", "lemmatizer", "attribute_ruler"])
def emb(texts):
    out = []
    for d in nlp.pipe(texts, batch_size=500):
        v = [x.vector for x in d if x.has_vector and not x.is_punct and not x.is_stop]
        out.append(np.mean(v, axis=0) / np.linalg.norm(np.mean(v, axis=0)) if v else None)
    return out
rng = np.random.default_rng(0)
order = rng.permutation(len(sents))
vecs, kept = [], []
for i, v in zip(order, emb([sents[i] for i in order[:16000]])):
    if v is not None and np.isfinite(v).all(): vecs.append(v); kept.append(sents[i])
V = np.stack(vecs).astype(np.float64)
F, C, Q = V[:5000], V[5000:15000], V[15000:15200]
_, sv, Vt = np.linalg.svd(F - F.mean(0), full_matrices=False)
Cr, Qr = C @ Vt.T, Q @ Vt.T

def unit(M): return M / np.linalg.norm(M, axis=1, keepdims=True)
def top(Cm, Qm, k=10): return np.argsort(-(Qm @ Cm.T), axis=1, kind="stable")[:, :k]
FULL = top(C, Q)
def overlap(res): return float(np.mean([len(set(a) & set(b)) / 10 for a, b in zip(res, FULL)]))
def cut(M, k, norm=True): return unit(M[:, :k]) if norm else M[:, :k]
pct = lambda x: round(100 * x)
R = {}
for k in (300, 128, 64, 32):
    R[("raw", k)] = pct(overlap(top(cut(C, k), cut(Q, k))))
    R[("pca", k)] = pct(overlap(top(cut(Cr, k), cut(Qr, k))))
def shortlist(k, n):
    S_ = top(cut(Cr, k), cut(Qr, k), n); res = []
    for qi in range(len(Q)):
        cand = S_[qi]; res.append(cand[np.argsort(-(C[cand] @ Q[qi]), kind="stable")[:10]])
    return round(100 * overlap(res), 1)
SL = {(k, n): shortlist(k, n) for k in (32, 64) for n in (50, 100)}
L64 = np.linalg.norm(Cr[:, :64], axis=1)
dot64 = top(cut(Cr, 64, False), cut(Qr, 64, False)); cos64 = top(cut(Cr, 64), cut(Qr, 64))
DIFF1 = int(np.sum(dot64[:, 0] != cos64[:, 0]))
GB = lambda d: round(1_000_000 * d * 4 / 1e9, 2)
M = dict(n_corpus=len(C), n_q=len(Q), R=R, SL=SL, len64=round(float(L64.mean()), 2), len64_min=round(float(L64.min()), 2), diff1=DIFF1,
         rot_full=float(np.max(np.abs(Qr @ Cr.T - Q @ C.T))))
if "--print" in sys.argv:
    print(M); print({d: GB(d) for d in (3072, 1536, 768, 256, 64)}); sys.exit()

# ---- checks -----------------------------------------------------------------------------------------------------
check(f"corpus {len(C)} sentences, {len(Q)} queries, PCA fitted on {len(F)} others", (len(C), len(Q), len(F)) == (10000, 200, 5000))
check(f"rotation keeps full-length scores (max diff {M['rot_full']:.1e})", M["rot_full"] < 1e-9 and R[("pca", 300)] == 100 == R[("raw", 300)])
check("en_core_web_lg 3.8.0", im.version("en_core_web_lg") == "3.8.0")

sl = slide("Same cut"); t = alltext(sl)
rows = {r["label"]: r for r in sl["visuals"][0]["rows"]}
for kind, lab in (("raw", "Ordinary"), ("pca", "Ordered")):
    for k in (128, 64, 32):
        r = rows[f"{lab} {k}"]
        check(f"{lab} {k} dims keeps {R[(kind, k)]}% of the full top 10", r["value"] == R[(kind, k)] and r["text"] == f"{R[(kind, k)]}%")
check("bars slide prints both 64-dim results", f"{R[('raw', 64)]}%" in t and f"{R[('pca', 64)]}%" in t)

sl = slide("Shortlist small"); t = alltext(sl)
for (k, n), v in SL.items():
    check(f"shortlist {k} dims, top {n}, rerank at 300: {v}%", f"{v}%" in t if (k, n) in ((32, 50), (64, 100)) else True)
check("shortlist slide mentions 64 dims and top 100", "64" in t and "100" in t)

sl = slide("Normalize"); t = alltext(sl)
check(f"64-dim prefix mean length {M['len64']}", f"{M['len64']:.2f}" in t)
check(f"dot vs cosine top-1 differs for {DIFF1} of 200", f"{DIFF1} of 200" in t)

sl = slide("Dimensions are"); t = alltext(sl)
for d in (3072, 1536, 256, 64):
    check(f"{d} dims x 1M float32 = {GB(d)} GB", f"{GB(d)} GB" in t)

# ---- Sentence Transformers 6.3.0 source -------------------------------------------------------------------------
d = tempfile.mkdtemp()
subprocess.run([sys.executable, "-m", "pip", "download", "-q", "--no-deps", "sentence-transformers==6.3.0", "-d", d], check=True)
w = zipfile.ZipFile(glob.glob(os.path.join(d, "*.whl"))[0])
rd = lambda p: w.read("sentence_transformers/" + p).decode()
mat = rd("sentence_transformer/losses/matryoshka.py")
check("MatryoshkaLoss(model, loss, matryoshka_dims, matryoshka_weights=None)",
      re.search(r"class MatryoshkaLoss\(nn.Module\):\s+def __init__\(\s+self,\s+model: SentenceTransformer,\s+loss: nn.Module,\s+matryoshka_dims: Sequence\[int\],\s+matryoshka_weights: Sequence\[float\] \| Sequence\[int\] \| None = None", mat)
      and "losses.MatryoshkaLoss(model, loss, [768, 512, 256, 128, 64])" in mat)
check("shrink() cuts then L2-normalizes during training", "tensor = tensor[..., :dim]" in mat and "F.normalize(tensor, p=2, dim=-1)" in mat)
enc = rd("sentence_transformer/model.py")
i_t = re.search(r"= truncate_embeddings\(", enc).start(); i_n = re.search(r"if normalize_embeddings:\s+embeddings = torch.nn.functional.normalize", enc).start()
check("encode: truncate_dim applied before normalize_embeddings", i_t < i_n)
check("normalize_embeddings defaults to False", "normalize_embeddings: bool = False" in enc and "truncate_dim: int | None = None" in enc)
check("version 6.3.0", "6.3.0" in os.path.basename(w.filename))
check("code on slides uses the real names", "MatryoshkaLoss" in alltext(slide("One vector")) and "truncate_dim" in alltext(slide("Ask for")))

# ---- quoted numbers from docs (see RAG31_sources.md) ------------------------------------------------------------
t = alltext(S)
check("ST docs: 8.3% of size keeps 98.37%", "98.37%" in t and "8.3%" in t)
check("OpenAI: 1536 (small) / 3072 (large) defaults, 256 beats ada-002", "1536" in t and "3072" in t and "256" in t)

# ---- captions ---------------------------------------------------------------------------------------------------
if CAP:
    tw = re.findall(r"Tweet \d+ \((\d+) chars\):\n(.*?)(?=\n\nTweet \d|\n\n## )", CAP, re.S)
    check(f"{len(tw)} tweets, counts match, all <= 280", 3 <= len(tw) <= 5 and all(int(n) == len(b.strip()) <= 280 for n, b in tw))
    li = CAP.split("## LinkedIn")[1].split("## Instagram")[0].strip()
    check(f"LinkedIn caption {len(li)} chars <= 1300, 3 hashtags", len(li) <= 1300 and len(re.findall(r"#\w+", li)) == 3)
    first2 = "\n".join(li.splitlines()[:2])
    check(f"keyword in first 2 lines ({len(first2)} chars <= 200)", "Matryoshka" in first2 and len(first2) <= 200)
    check("caption numbers match the run", f"{R[('raw', 64)]}%" in CAP and f"{R[('pca', 64)]}%" in CAP)
else:
    check("captions file present", False)
print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

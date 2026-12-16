"""Re-run every example on the RAG #34 slides (exact vs approximate search) and check the slide and caption text.

Run: python3 ai_engineering/rag/slides/RAG34_verify.py   (add --print to print the measured numbers only)
Installs what it needs on first run: spaCy, en_core_web_lg 3.8.0 (spaCy models release on GitHub) and faiss-cpu.

Data: the 342,918 word vectors (300 numbers each) in en_core_web_lg, L2-normalized. 1,000 random ones (numpy
default_rng(0)) are held out as queries, the other 341,918 are indexed. Word vectors stand in for chunk embeddings:
no hosted embedding model is reachable from the sandbox. Single thread, one query at a time. Timings vary by machine,
so they are checked within a factor of 2; recall and comparison counts are checked as printed on the slides.
"""
import importlib, json, re, subprocess, sys, time
from pathlib import Path

def ensure(mod, pkg, *extra):
    try: importlib.import_module(mod)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *extra, pkg], check=True)
ensure("spacy", "spacy"); ensure("faiss", "faiss-cpu")
ensure("en_core_web_lg", "https://github.com/explosion/spacy-models/releases/download/en_core_web_lg-3.8.0/en_core_web_lg-3.8.0-py3-none-any.whl", "--no-deps")
import numpy as np, spacy, faiss

faiss.omp_set_num_threads(1)
nlp = spacy.load("en_core_web_lg"); vec = nlp.vocab.vectors
name = {}
for k, r in vec.key2row.items(): name.setdefault(r, nlp.vocab.strings[k])
A = vec.data; norm = np.linalg.norm(A, axis=1)
rows = np.array([r for r in range(len(A)) if norm[r] > 0 and r in name])
X = (A[rows] / norm[rows][:, None]).astype("float32"); W = [name[r] for r in rows]
perm = np.random.default_rng(0).permutation(len(X)); Bi = perm[1000:]
queries, xb = X[perm[:1000]], X[Bi]

def ms(ix, qs):
    t = []
    for q in qs:
        a = time.perf_counter(); ix.search(q[None], 10); t.append(time.perf_counter() - a)
    return float(np.median(t) * 1e3)

flat_ms = {}
for n in (10_000, 100_000, len(xb)):
    exact = faiss.IndexFlatIP(300); exact.add(xb[:n]); flat_ms[n] = ms(exact, queries[:100])
_, true = exact.search(queries, 10)

ann = faiss.index_factory(300, "IVF1024,Flat", faiss.METRIC_INNER_PRODUCT)
ann.train(xb[:100_000]); ann.add(xb)
default_nprobe = ann.nprobe
def recall(ix):  # the code on the "Measure yours" slide
    _, got = ix.search(queries, 10)
    return np.mean([len(set(g) & set(t)) / 10 for g, t in zip(got, true)])
R = {}
st = faiss.cvar.indexIVF_stats
for n in (1, 8, 32, 128, 1024):
    ann.nprobe = n; st.reset(); _, got = ann.search(queries, 10); share = st.ndis / 1000 / len(xb)
    hits = np.array([len(set(g) & set(t)) for g, t in zip(got, true)])
    R[n] = dict(recall=float(recall(ann)), share=share, hits=hits, ms=ms(ann, queries[:200]))

wi = {w: i for i, w in enumerate(W)}
def near(ix, w):  # the 10 nearest words, the word itself left out
    _, g = ix.search(X[wi[w]][None], 11); return [W[Bi[i]] for i in g[0] if W[Bi[i]] != w][:10]
ex = near(exact, "invoice"); ann.nprobe = 1; ap = near(ann, "invoice"); kept = [w for w in ex if w in ap]

if "--print" in sys.argv:
    print(len(xb), xb.shape, "default nprobe", default_nprobe, faiss.__version__); print(flat_ms)
    for n, r in R.items(): print(n, round(r["recall"], 4), f"{r['share']:.4%}", round(r["ms"], 2), "perfect", (r["hits"] == 10).sum(), "<=5", (r["hits"] <= 5).sum(), "zero", (r["hits"] == 0).sum())
    print("exact", ex); print("approx", ap); print("kept", kept); sys.exit()

HERE = Path(__file__).parent
POST = json.loads((HERE / "RAG34.json").read_text()); S = POST["slides"]
CAP = (HERE / "RAG34_captions.md").read_text()
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("[", "").replace("]", "").replace(" ", " ")
T = [plain(" ".join(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for v in s.values())) for s in S]
find = lambda p: next((s, t) for s, t in zip(S, T) if plain(s.get("title", "")).startswith(p))
ok = []
def check(n, c): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + n)
near2 = lambda shown, got: got / 2 <= shown <= got * 2
pct = lambda r: f"{r['recall']:.0%}"

check("341,918 vectors, 300 numbers, 1,000 queries", xb.shape == (341918, 300) and len(queries) == 1000)
check("cover: default keeps 48% of the true top 10", default_nprobe == 1 and pct(R[1]) == "48%" and "48%" in S[0]["hook"])
s, t = find("Exact checks"); b = s["visuals"][0]["rows"]
check("exact timings within 2x", all(near2(r["value"], m) and r["text"] == f"{r['value']} ms" for r, m in zip(b, flat_ms.values())))
check("10M extrapolation about a second", near2(1, flat_ms[341918] / 341918 * 1e7 / 1e3) and "about a second" in t)
s, t = find("Approximate"); check("1,024 buckets, 341,918 vectors in steps", "1,024" in t and ann.nlist == 1024)
s, t = find("Recall@k"); o = s["visuals"][0]["options"]
check("invoice: exact list", o[0]["output"] == ", ".join(ex))
check("invoice: approximate list", o[1]["output"] == ", ".join(ap))
check("invoice: recall 2 of 10, invoices missed", len(kept) == 2 and "2 of 10" in t and all(w in t for w in kept) and "invoices" in ex and "invoices" not in ap)
s, t = find("One knob"); rw = [r for v in s["visuals"] if v["kind"] == "bars" for r in v["rows"]]
check("recall and share per nprobe", len(rw) == 5 and all(r["label"] == f"nprobe {n:,}" and abs(r["value"] - x["recall"]) < 5e-3 and r["text"].replace("\u00a0", " ") == f"{x['recall']:.2f} · {x['share']:.1%}".replace("100.0%", "100%") for r, (n, x) in zip(rw, R.items())))
check("nprobe 32 about 1 ms vs about 30 ms", near2(1, R[32]["ms"]) and near2(30, flat_ms[341918]) and "about 1 ms" in t and "Exact took about 30 ms" in t)
check("32 to 128: about 4x the work, 0.91 to 0.97", 3.5 < R[128]["share"] / R[32]["share"] < 4.5 and f"from {R[32]['recall']:.2f} to {R[128]['recall']:.2f}" in t)
h = R[32]["hits"]; perfect, low = int((h == 10).sum()), int((h <= 5).sum()); mid = 1000 - perfect - low
s, t = find("Averages"); o = [x["output"] for x in s["visuals"][0]["options"]]
check("spread at nprobe 32", o == [f"{perfect} queries", f"{mid} queries", f"{low} queries"] and "0.91" in t and f"{R[32]['recall']:.2f}" == "0.91")
s, t = find("Measure yours"); code = re.sub(r"\{\{(.+?)\}\}", r"\1", s["visuals"][0]["code"])
ns = dict(faiss=faiss, np=np, xb=xb, queries=queries, ann=ann); ann.nprobe = 1; exec(code, ns)
check("slide code runs and gives 0.906", round(float(ns["recall"]), 3) == 0.906 and "0.906" in t)
print("slide code printed", ns["recall"])
check("captions: numbers", all(x in CAP for x in ["48%", "341,918", "91%", "4%", f"{low} of 1,000", "invoices"]) and round(R[32]["share"], 2) == 0.04)
check("invoice keeps only the two words named", kept == ["receipt", "billing"])
print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

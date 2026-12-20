"""Re-run every example on the RAG #37 slides (Product Quantization) and check the slide and caption text.

Run: python3 ai_engineering/rag/slides/RAG37_verify.py   (about 10 minutes on one thread)
Installs what it needs on first run: spaCy, en_core_web_lg 3.8.0, faiss-cpu.

Same data and split as RAG34-36: 342,918 L2-normalized word vectors from en_core_web_lg, 1,000 held out as queries
(numpy default_rng(0)), 341,918 indexed. Every PQ / IVF-PQ index is trained on xb[:100_000] (a random sample, since xb
is shuffled). Timings vary by machine, so they are checked within a factor of 2.
"""
import importlib, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

def ensure(mod, pkg, *extra):
    try: importlib.import_module(mod)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *extra, pkg], check=True)
ensure("spacy", "spacy"); ensure("faiss", "faiss-cpu")
ensure("en_core_web_lg", "https://github.com/explosion/spacy-models/releases/download/en_core_web_lg-3.8.0/en_core_web_lg-3.8.0-py3-none-any.whl", "--no-deps")
import numpy as np, spacy, faiss

HERE = Path(__file__).parent
POST = json.loads((HERE / "RAG37.json").read_text()); S = POST["slides"]
CAP = (HERE / "RAG37_captions.md").read_text().replace("\u00a0", " ")
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("[", "").replace("]", "").replace("\u00a0", " ")
T = [plain(" ".join(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for v in s.values())) for s in S]
def find(p): return next((s, t) for s, t in zip(S, T) if plain(s.get("title", "")).replace("`", "").startswith(p))
ok = []
def check(n, c): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + n, flush=True)
near2 = lambda shown, got: got / 2 <= shown <= got * 2

faiss.omp_set_num_threads(1)
nlp = spacy.load("en_core_web_lg"); vec = nlp.vocab.vectors
name = {}
for k, r in vec.key2row.items(): name.setdefault(r, nlp.vocab.strings[k])
A = vec.data; norm = np.linalg.norm(A, axis=1)
rows = np.array([r for r in range(len(A)) if norm[r] > 0 and r in name])
X = (A[rows] / norm[rows][:, None]).astype("float32"); W = [name[r] for r in rows]
perm = np.random.default_rng(0).permutation(len(X)); Bi = perm[1000:]
queries, xb = X[perm[:1000]], X[Bi]; N = len(xb)
QW = [W[i] for i in perm[:1000]]; BW = [W[i] for i in Bi]
exact = faiss.IndexFlatIP(300); exact.add(xb); _, true = exact.search(queries, 10)
rec = lambda g: np.mean([len(set(x[:10]) & set(y)) / 10 for x, y in zip(g, true)])
rec_in = lambda g: np.mean([len(set(x) & set(y)) / 10 for x, y in zip(g, true)])
def rescore(g, k=10):
    out = []
    for i, c in enumerate(g):
        c = c[c >= 0]; out.append(c[np.argsort(-(xb[c] @ queries[i]))[:k]])
    return out
def size(ix):
    f = tempfile.mktemp(); faiss.write_index(ix, f); n = os.path.getsize(f); os.remove(f); return n
def pq(M):
    ix = faiss.index_factory(300, f"PQ{M}", faiss.METRIC_INNER_PRODUCT); ix.train(xb[:100_000]); ix.add(xb); return ix
check(f"N = 341,918 ({N:,})", N == 341918 and "341,918" in T[1])

# flat timing
a = time.time(); exact.search(queries[:200], 10); flat_ms = (time.time() - a) / 200 * 1000
pq30 = pq(30); a = time.time(); _, g30 = pq30.search(queries, 100); pq_ms = (time.time() - a)
print(f"flat {flat_ms:.1f} ms, PQ30 {pq_ms:.2f} ms")

# slide 2: split and encode
s, t = find("Split, then")
p = pq30.pq; codes = faiss.vector_to_array(pq30.codes).reshape(N, -1)
gi = BW.index("giraffe")
check("PQ30: 30 slices of 10, 256 centroids, 30-byte code", p.M == 30 and p.dsub == 10 and p.ksub == 256 and pq30.code_size == 30 and "30 slices of 10" in t and "256 centroids" in t)
check("giraffe codes 163, 255, 140, 142, 62, 24, 168, 109", list(map(int, codes[gi][:8])) == [163, 255, 140, 142, 62, 24, 168, 109] and "163, 255, 140, 142, 62, 24, 168, 109" in t)

# slide 3: scan timings
s, t = find("Scores from")
check("PQ30 scan about 5.4 ms, flat about 30 ms", near2(5.4, pq_ms) and near2(30, flat_ms) and "5.4 ms" in t and "30 ms" in t)

# slide 4: bytes
s, t = find("Bytes per"); rw = s["visuals"][0]["rows"]
check("bytes per vector 1,200 / 60 / 30 / 15", [r["value"] for r in rw] == [300 * 4, 60, 30, 15] and size(exact) // N == 1200)
check("410 MB vs 10 MB; 768 floats = 3,072 bytes", round(N * 1200 / 1e6) == 410 and round(N * 30 / 1e6) == 10 and 768 * 4 == 3072 and "410 MB" in t and "10 MB" in t and "3,072" in t)

# slide 5: explicitly
s, t = find("The top 10"); o = s["visuals"][0]["options"]; i = QW.index("explicitly")
tw_ = [BW[j] for j in true[i]]; pw = [BW[j] for j in g30[i][:10]]
check("explicitly: exact and PQ30 top 5 as shown, 3 of 10", o[0]["output"].startswith(", ".join(tw_[:5])) and o[1]["output"].startswith(", ".join(pw[:5])) and len(set(tw_) & set(pw)) == 3 and o[1]["tag"] == "3 of 10")
check("PQ30 recall@10 47%", f"{rec(g30):.0%}" == "47%" and "47%" in t)

# slide 6: re-score
s, t = find("Over-fetch"); rw = s["visuals"][0]["rows"]
vals = [rec(g30[:, :10])] + [rec(rescore(g30[:, :k])) for k in (20, 50, 100)]
check("re-score 10/20/50/100: 0.47 0.62 0.76 0.84", [r["text"] for r in rw] == [f"{v:.2f}" for v in vals])
r100 = rescore(g30)
check("explicitly: 9 of 10 after re-scoring 100", len(set(r100[i]) & set(true[i])) == 9 and "9 of the true 10" in t)

# slide 7: M sweep
s, t = find("Recall per"); o = s["visuals"][0]["options"]
for opt, M in zip(o, (15, 30, 60, 100)):
    ix = pq30 if M == 30 else pq(M); _, g = ix.search(queries, 100)
    check(f"PQ{M}: {opt['output']}", opt["output"] == f"{rec(g):.2f} · {rec_in(g):.2f}" and ix.code_size == M and f"{M} bytes" in opt["setting"])
check("PQ60 0.98 at 5% of float size", 60 / 1200 == 0.05 and "0.98" in t and "5%" in t)

# slide 8: M must divide, training warning
s, t = find("M must")
try: faiss.index_factory(300, "PQ32"); err = ""
except Exception as e: err = str(e)
check("PQ32 on 300 dims fails '!(d % M == 0)'", "'!(d % M == 0)' failed" in err and "'!(d % M == 0)' failed" in t)
r_, w_ = os.pipe(); old = os.dup(2); os.dup2(w_, 2)
pw2 = faiss.index_factory(300, "PQ30"); pw2.pq.M  # noqa
p2 = faiss.ProductQuantizer(300, 30, 8); p2.cp.niter = 1; p2.train(xb[:2000])
os.dup2(old, 2); os.close(w_); msg = os.read(r_, 1 << 16).decode()
check("training warning: at least 9984 points, 39 per centroid", "please provide at least 9984 training points" in msg and 9984 // 256 == 39 and "9984" in t and "39" in t)
check("768 divisible by 48, 64, 96, 192", all(768 % m == 0 for m in (48, 64, 96, 192)))

# slides 9-10: IVF-PQ
ivf = faiss.index_factory(300, "IVF1024,PQ30", faiss.METRIC_INNER_PRODUCT)
check("by_residual on by default", ivf.by_residual and ivf.nprobe == 1 and "default 1" in find("A starting")[1])
ivf.train(xb[:100_000]); ivf.add(xb); ivf.nprobe = 32
_, gi_ = ivf.search(queries, 100); ts = []; out = []
for k in range(1000):
    a = time.perf_counter(); _, ids = ivf.search(queries[k][None], 100); c = ids[0]; out.append(c[np.argsort(-(xb[c] @ queries[k]))[:10]]); ts.append(time.perf_counter() - a)
med = np.median(ts) * 1000; print(f"IVF-PQ median {med:.2f} ms")
s, t = find("Codes inside"); o = s["visuals"][0]["options"]
check("IVF-PQ nprobe 32: 0.49 as is, 0.84 re-scored", o[0]["output"] == f"recall@10 {rec(gi_):.2f}" and f"recall@10 {rec(out):.2f}" in o[1]["output"])
check("IVF-PQ median about 0.39 ms", near2(0.39, med) and "0.39 ms" in t and "0.39 ms" in find("A starting")[1])
check("IVF-PQ about 43 bytes per vector", round(size(ivf) / N) == 43 and "43 bytes" in t)

# cover and captions
check("cover hook: 30 bytes, 1,200, 47%, 1,000 queries, 84%", all(x in T[0] for x in ("30 bytes", "1,200", "47%", "1,000 queries", "84%")) and f"{rec(r100):.0%}" == "84%")
check("captions: 410 MB, 10 MB, 47%, 84%, 0.39 ms", all(x in CAP for x in ("410 MB", "10 MB", "47%", "84%", "0.39 ms")))
tw = re.findall(r"Tweet \d \((\d+) chars\):\n(.*?)(?=\n\nTweet |\n\n## )", CAP, re.S)
check("tweets <= 280 and counts match", all(len(b) == int(n) <= 280 for n, b in tw) and len(tw) == 4)
li = CAP.split("## LinkedIn\n\n")[1].split("\n\n## ")[0]
check("LinkedIn: 3 hashtags, <= 1,300 chars, keyword in first 2 lines", len(re.findall(r"#\w+", li)) == 3 and len(li) <= 1300 and "Product Quantization" in li.split("\n")[0])
print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

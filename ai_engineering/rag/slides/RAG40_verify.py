"""Re-run every example on the RAG #40 slides (choosing an ANN index) and check the slide and caption text.

Run: python3 ai_engineering/rag/slides/RAG40_verify.py   (about 8 minutes on one thread)
Installs what it needs on first run: spaCy, en_core_web_lg 3.8.0, faiss-cpu, scann.

Same data and split as RAG34-39: 342,918 L2-normalized word vectors from en_core_web_lg, 1,000 held out as queries
(numpy default_rng(0)), 341,918 indexed. Trained indexes learn from xb[:100_000] (a random sample: xb is shuffled).
All timings: 1,000 queries in one batch, one thread. Timings vary by machine, so they are checked within a factor of 2,
plus the order the slides show. ScaNN's tree uses random init, so its recall is checked to round to the slide value +-0.01.
"""
import importlib, json, os, re, subprocess, sys, tempfile, time, shutil
from pathlib import Path

def ensure(mod, pkg, *extra):
    try: importlib.import_module(mod)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *extra, pkg], check=True)
ensure("spacy", "spacy"); ensure("faiss", "faiss-cpu"); ensure("scann", "scann")
ensure("en_core_web_lg", "https://github.com/explosion/spacy-models/releases/download/en_core_web_lg-3.8.0/en_core_web_lg-3.8.0-py3-none-any.whl", "--no-deps")
import numpy as np, spacy, faiss, scann

HERE = Path(__file__).parent
POST = json.loads((HERE / "RAG40.json").read_text()); S = POST["slides"]
CAP = (HERE / "RAG40_captions.md").read_text().replace("\u00a0", " ")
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
X = (A[rows] / norm[rows][:, None]).astype("float32")
perm = np.random.default_rng(0).permutation(len(X))
q, xb = X[perm[:1000]], X[perm[1000:]]; N = len(xb)
exact = faiss.IndexFlatIP(300); exact.add(xb)
a = time.time(); _, true = exact.search(q, 10); flat_ms = time.time() - a
rec = lambda g: float(np.mean([len(set(list(x)[:10]) & set(y)) / 10 for x, y in zip(g, true)]))
def rescore(g, k=10):
    out = []
    for i, c in enumerate(g):
        c = c[c >= 0]; out.append(c[np.argsort(-(xb[c] @ q[i]))[:k]])
    return out
def size(ix):
    f = tempfile.mktemp(); faiss.write_index(ix, f); n = os.path.getsize(f); os.remove(f); return n
def timed(fn):
    a = time.time(); r = fn(); return r, time.time() - a
check(f"N = 341,918 ({N:,})", N == 341918 and "341,918" in T[1] and "341,918" in CAP)

# HNSW
hn = faiss.IndexHNSWFlat(300, 32, faiss.METRIC_INNER_PRODUCT)
_, hn_build = timed(lambda: hn.add(xb)); hn_bpv = size(hn) / N
hn.hnsw.efSearch = 64; (_, I), hn_ms = timed(lambda: hn.search(q, 10)); hn_rec = rec(I)
try: hn.remove_ids(np.array([0], dtype="int64")); hn_rm = ""
except Exception as e: hn_rm = str(e)
print(f"HNSW build {hn_build:.0f}s bpv {hn_bpv:.0f} ms {hn_ms:.2f} rec {hn_rec:.4f}"); del hn
# IVF
iv = faiss.index_factory(300, "IVF1024,Flat", faiss.METRIC_INNER_PRODUCT)
_, t1 = timed(lambda: iv.train(xb[:100_000])); _, t2 = timed(lambda: iv.add(xb)); iv_build = t1 + t2; iv_bpv = size(iv) / N
iv.nprobe = 32; (_, I), iv_ms = timed(lambda: iv.search(q, 10)); iv_rec = rec(I)
iv_rm = iv.remove_ids(np.array([0, 1], dtype="int64"))
print(f"IVF build {iv_build:.0f}s bpv {iv_bpv:.0f} ms {iv_ms:.2f} rec {iv_rec:.4f} removed {iv_rm}"); del iv
# IVF-PQ
ip = faiss.index_factory(300, "IVF1024,PQ30", faiss.METRIC_INNER_PRODUCT)
_, t1 = timed(lambda: ip.train(xb[:100_000])); _, t2 = timed(lambda: ip.add(xb)); ip_build = t1 + t2; ip_bpv = size(ip) / N
ip.nprobe = 64; (_, I), t1 = timed(lambda: ip.search(q, 100)); G, t2 = timed(lambda: rescore(I)); ip_ms = t1 + t2
ip_raw, ip_rec = rec(I[:, :10]), rec(G)
print(f"IVFPQ build {ip_build:.0f}s bpv {ip_bpv:.1f} ms {ip_ms:.2f} raw {ip_raw:.4f} rec {ip_rec:.4f}"); del ip
# LSH
ls = faiss.IndexLSH(300, 1024)
_, ls_build = timed(lambda: ls.add(xb)); ls_bpv = size(ls) / N
(_, I), t1 = timed(lambda: ls.search(q, 100)); G, t2 = timed(lambda: rescore(I)); ls_ms = t1 + t2
ls_raw, ls_rec = rec(I[:, :10]), rec(G)
print(f"LSH build {ls_build:.1f}s bpv {ls_bpv:.1f} ms {ls_ms:.2f} raw {ls_raw:.4f} rec {ls_rec:.4f}"); del ls
# ScaNN
a = time.time()
sc = (scann.scann_ops_pybind.builder(xb, 10, "dot_product")
      .tree(num_leaves=1000, num_leaves_to_search=50, training_sample_size=100000)
      .score_ah(2, anisotropic_quantization_threshold=0.2).reorder(100).set_n_training_threads(1).build())
sc_build = time.time() - a; sc.set_num_threads(1)
(I, _), sc_ms = timed(lambda: sc.search_batched(q, leaves_to_search=50, pre_reorder_num_neighbors=100)); sc_rec = rec(I)
d = tempfile.mkdtemp(); sc.serialize(d)
files = {f: os.path.getsize(os.path.join(d, f)) for f in os.listdir(d)}; shutil.rmtree(d)
sc_bpv = sum(v for k, v in files.items() if k.endswith((".npy", ".pb", ".pbtxt"))) / N
print(f"ScaNN build {sc_build:.0f}s bpv {sc_bpv:.0f} ms {sc_ms:.2f} rec {sc_rec:.4f} files {files}")
import inspect
src = inspect.getsource(scann.scann_ops_pybind.ScannSearcher)
check("ScaNN searcher has upsert and delete; rebalance comment says full retrain",
      all(hasattr(sc, m) for m in ("upsert", "delete", "rebalance")) and "performs a full retrain" in src)

# per-query ms (batch of 1,000)
ms = {k: v for k, v in dict(sc=sc_ms, hn=hn_ms, ip=ip_ms, iv=iv_ms, ls=ls_ms, fl=flat_ms).items()}
s, t = find("Time per"); rw = {r["label"]: r for r in s["visuals"][0]["rows"]}
for lab, k, rc in [("ScaNN", "sc", sc_rec), ("HNSW", "hn", hn_rec), ("IVF-PQ", "ip", ip_rec), ("IVF", "iv", iv_rec), ("LSH", "ls", ls_rec), ("Full scan", "fl", 1.0)]:
    shown = rw[lab]["value"]; m_, r_ = re.match(r"([\d.]+) \(([\d.]+)\)", rw[lab]["text"]).groups()
    tol = 0.011 if k == "sc" else 0.005
    check(f"{lab}: {shown} ms within 2x of {ms[k]:.2f}; recall {r_} vs {rc:.4f}", near2(shown, ms[k]) and abs(float(r_) - rc) <= tol and float(m_) == shown)
check("order ScaNN < HNSW < IVF-PQ < IVF < LSH < full scan", ms["sc"] < ms["hn"] < ms["ip"] < ms["iv"] < ms["ls"] < ms["fl"])
check("ScaNN fastest (slide 10)", ms["sc"] == min(ms.values()) and "fastest" in find("Where ScaNN")[1])

# bytes per vector
s, t = find("Bytes per"); rw = {r["label"]: r["value"] for r in s["visuals"][0]["rows"]}
for lab, v in [("IVF-PQ", ip_bpv), ("LSH", ls_bpv), ("Full scan", 1200), ("IVF", iv_bpv), ("ScaNN", sc_bpv), ("HNSW", hn_bpv)]:
    check(f"{lab} bytes per vector {rw[lab]} vs {v:.1f}", round(v) == rw[lab])
check("HNSW links about 270 bytes", round(hn_bpv - 1200, -1) == 270 and "270 bytes" in t)
check("ScaNN stores full vectors (dataset.npy = N*1200)", abs(files.get("dataset.npy", 0) - N * 1200) < 1000)

# re-score slide
s, t = find("Re-scoring"); rw = [r["value"] for r in s["visuals"][0]["rows"]]
check(f"re-score bars {rw} vs {ip_raw:.3f} {ip_rec:.3f} {ls_raw:.3f} {ls_rec:.3f}", rw == [round(ip_raw, 2), round(ip_rec, 2), round(ls_raw, 2), round(ls_rec, 2)])
check("LSH close to a full scan (within 2x)", ls_ms > flat_ms / 2)

# build slide
s, t = find("Build time"); rw = {r["label"]: r["value"] for r in s["visuals"][0]["rows"]}
for lab, v in [("LSH", ls_build), ("IVF", iv_build), ("ScaNN", sc_build), ("IVF-PQ", ip_build), ("HNSW", hn_build)]:
    check(f"build {lab} {rw[lab]} s within 2x of {v:.1f}", near2(rw[lab], v))
check("build order LSH < IVF < ScaNN < IVF-PQ < HNSW", ls_build < iv_build < sc_build < ip_build < hn_build)

# adding and deleting
s, t = find("Adding")
check(f"HNSW remove_ids error: {hn_rm[:80]}", "remove_ids not implemented" in hn_rm and "remove_ids not implemented" in t)
check("IVF remove_ids removed 2", iv_rm == 2)

# hook and captions
hook = S[0]["hook"]
check("hook: 0.22 to 2.5 ms (within 2x), 43 bytes, about 1,470", "0.22 to 2.5 ms" in hook and near2(0.22, sc_ms) and near2(2.5, ls_ms) and round(ip_bpv) == 43 and round(hn_bpv, -1) == 1470 and "1,470" in hook)
check("captions: 11 s / 109 s / 0.49 / 0.85 / 1,472", near2(11, iv_build) and near2(109, hn_build) and "11 s" in CAP and "109 s" in CAP and "0.49" in CAP and "0.85" in CAP and "1,472" in CAP)
check("captions: build times 4/11/38/97/109", "LSH 4 s, IVF 11 s, ScaNN 38 s, IVF-PQ 97 s, HNSW 109 s" in CAP)
check("versions faiss 1.16.1", faiss.__version__ == "1.16.1" and "Faiss 1.16.1" in T[1])
x = CAP.split("## X thread")[1].split("## Document title")[0]
tw = [b.strip() for b in re.split(r"Tweet \d \(\d+ chars\):\n", x)[1:]]
check(f"tweets <= 280 ({[len(b) for b in tw]})", all(len(b) <= 280 for b in tw))
li = CAP.split("## LinkedIn")[1].split("## Instagram")[0].strip()
check("LinkedIn: 3 hashtags, <= 1,300 chars", len(re.findall(r"#\w+", li)) == 3 and len(li) <= 1300)
print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

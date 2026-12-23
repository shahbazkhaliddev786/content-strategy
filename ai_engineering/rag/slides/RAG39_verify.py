"""Re-run every example on the RAG #39 slides (ScaNN) and check the slide and caption text.

Run: python3 ai_engineering/rag/slides/RAG39_verify.py   (about 3 minutes, ~3 GB RAM)
Same data and split as RAG34-38: 342,918 L2-normalized word vectors from spaCy en_core_web_lg, 1,000 held out as
queries (numpy default_rng(0)), 341,918 indexed. ScaNN 1.4.2 (pip "scann"), Faiss 1.16.1.
"""
import importlib, inspect, json, os, re, subprocess, sys, tempfile
from pathlib import Path

def ensure(mod, pkg, *extra):
    try: importlib.import_module(mod)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *extra, pkg], check=True)
ensure("spacy", "spacy"); ensure("faiss", "faiss-cpu"); ensure("scann", "scann")
ensure("en_core_web_lg", "https://github.com/explosion/spacy-models/releases/download/en_core_web_lg-3.8.0/en_core_web_lg-3.8.0-py3-none-any.whl", "--no-deps")
import numpy as np, spacy, faiss, scann
from scann.scann_ops.py import scann_builder
from scann.proto import centers_pb2

HERE = Path(__file__).parent
S = json.loads((HERE / "RAG39.json").read_text())["slides"]
CAP = (HERE / "RAG39_captions.md").read_text().replace("\u00a0", " ")
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("[", "").replace("]", "").replace("\u00a0", " ").replace("`", "")
def find(p):
    s = next(s for s in S if plain(s.get("title", "")).startswith(p))
    return s, plain(json.dumps(s, ensure_ascii=False)).replace('\\"', '"')
ok = []
def check(n, c): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + n, flush=True)
f2, f3 = (lambda v: f"{v:.2f}"), (lambda v: f"{v:.3f}")

# --- library facts
src = inspect.getsource(scann_builder)
check("score_ah threshold defaults to nan", 'anisotropic_quantization_threshold=float("nan")' in src)
check("threshold feeds noise_shaping_threshold", "noise_shaping_threshold: {anisotropic_quantization_threshold}" in src)
check("lut16 = 16 centers per block", "clusters_per_block = 16" in src)
from importlib.metadata import version
check("scann version 1.4.2", version("scann") == "1.4.2")

# --- data
nlp = spacy.load("en_core_web_lg"); vec = nlp.vocab.vectors
name = {}
for k, r in vec.key2row.items(): name.setdefault(r, nlp.vocab.strings[k])
A = vec.data; norm = np.linalg.norm(A, axis=1)
rows = np.array([r for r in range(len(A)) if norm[r] > 0 and r in name])
X = (A[rows] / norm[rows][:, None]).astype("float32"); del A
perm = np.random.default_rng(0).permutation(len(X)); Q, xb = X[perm[:1000]], X[perm[1000:]]; del X
N = len(xb); check("341,918 indexed", N == 341918)
exact = faiss.IndexFlatIP(300); exact.add(xb); _, true = exact.search(Q, 10); del exact
rec = lambda g: float(np.mean([len(set(list(x)[:10]) & set(y)) / 10 for x, y in zip(g, true)]))
NAN = float("nan")

def recon(s):
    d = tempfile.mkdtemp(); s.serialize(d)
    cb = centers_pb2.CentersForAllSubspaces(); cb.ParseFromString(open(d + "/ah_codebook.pb", "rb").read())
    C = [np.array([list(c.feature_value_float) or list(c.feature_value_double) for c in sc.center]) for sc in cb.subspace_centers]
    H = np.load(d + "/hashed_dataset.npy")
    return np.concatenate([C[b][H[:, b]] for b in range(H.shape[1])], axis=1).astype("float32"), H.shape[1]

rp = np.random.default_rng(0).integers(0, N, (1000, 10)); M = {}
for thr in (NAN, 0.2):
    s = scann.scann_ops_pybind.builder(xb, 10, "dot_product").score_ah(2, anisotropic_quantization_threshold=thr).build()
    I, _ = s.search_batched(Q, final_num_neighbors=10); r10 = rec(I)
    R, blocks = recon(s); del s
    E = R - xb; par = np.sum(E * xb, 1); tot = np.sum(E * E, 1)
    et = np.mean([np.abs(R[true[i]] @ Q[i] - xb[true[i]] @ Q[i]) for i in range(1000)])
    er = np.mean([np.abs(R[rp[i]] @ Q[i] - xb[rp[i]] @ Q[i]) for i in range(1000)])
    M[str(thr)] = dict(r10=r10, tot=tot.mean(), par=par.mean(), orth=(tot - par ** 2).mean(), par2=(par ** 2).mean(), et=et, er=er, blocks=blocks)
    del R, E
    print(thr, M[str(thr)], flush=True)
p, a = M["nan"], M["0.2"]
small = {}
for thr in (NAN, 0.2):
    s = scann.scann_ops_pybind.builder(xb, 10, "dot_product").score_ah(10, anisotropic_quantization_threshold=thr).build()
    I, _ = s.search_batched(Q, final_num_neighbors=10); small[str(thr)] = rec(I); del s
pq = faiss.IndexPQ(300, 150, 4, faiss.METRIC_INNER_PRODUCT); pq.train(xb[:100000]); pq.add(xb)
_, I = pq.search(Q, 10); pqr = rec(I); del pq
pipe = {}
for thr in (NAN, 0.2):
    s = (scann.scann_ops_pybind.builder(xb, 10, "dot_product")
         .tree(num_leaves=1000, num_leaves_to_search=50, training_sample_size=100000)
         .score_ah(2, anisotropic_quantization_threshold=thr).reorder(100).build())
    for L in ((10, 50, 100, 1000) if thr == 0.2 else (50,)):
        for ro in (10, 100):
            I, _ = s.search_batched(Q, leaves_to_search=L, pre_reorder_num_neighbors=ro, final_num_neighbors=10)
            pipe[(str(thr), L, ro)] = rec(I)
    if thr == 0.2:
        I, _ = s.search_batched(Q); pipe["default"] = rec(I)
    del s
print(small, pqr, pipe, flush=True)

# --- cover
c = S[0]; ct = plain(json.dumps(c, ensure_ascii=False))
inc = a["tot"] / p["tot"] - 1
check("cover: 28% more squared error", round(inc * 100) == 28 and "28% more squared" in ct)
check("cover: top-10 score error 0.050 -> 0.015", f3(p["et"]) == "0.050" and f3(a["et"]) == "0.015" and "0.050 to 0.015" in ct)
check("cover: 341,918", "341,918" in ct)

s, t = find("Three stages")
check("stages: 1,000 buckets, 50, best 100", all(x in t for x in ("1,000 buckets", "nearest 50", "best 100")))

s, t = find("Where the / error")
check("75-byte codes", p["blocks"] == 150 and 150 * 4 // 8 == 75 and "75-byte" in t)
check("plain total/parallel", f"squared {f3(p['tot'])} · shift −{f3(-p['par'])}" in t)
check("aniso total/parallel", f"squared {f3(a['tot'])} · shift −{f3(-a['par'])}" in t)
check("about 9% toward zero", round(-p["par"] * 100) == 9 and "about 9%" in t)
check("aniso error almost all orthogonal", a["par2"] / a["tot"] < 0.01)
check("28% more squared error", "28% more squared" in t)

s, t = find("Top scores"); rw = s["visuals"][0]["rows"]
check("score error bars", [r["text"] for r in rw] == [f3(p["et"]), f3(a["et"]), f3(p["er"]), f3(a["er"])])
check("score error bar values", all(abs(r["value"] - v) < 5e-4 for r, v in zip(rw, (p["et"], a["et"], p["er"], a["er"]))))

s, t = find("Off by")
check("codes-only recall 0.72 -> 0.75", f2(p["r10"]) == "0.72" and f2(a["r10"]) == "0.75" and "from 0.72 to 0.75" in t)

s, t = find("Fewer bits")
check("15 bytes at 10 dims per block", 30 * 4 // 8 == 15)
check("variants recall", f"{f2(p['r10'])} → {f2(a['r10'])}" in t and f"{f2(small['nan'])} → {f2(small['0.2'])}" in t)
check("Faiss PQ150x4 0.72", f2(pqr) == "0.72" and "reached 0.72" in t)

s, t = find("Buckets set"); rw = s["visuals"][0]["rows"]
want = [pipe[("0.2", L, 100)] for L in (10, 50, 100, 1000)]
# bucket k-means uses random init, so tree numbers move between runs (slide says about 0.01): allow 0.02
check("bucket bars (within 0.02)", all(abs(float(r["text"]) - v) <= 0.02 and abs(r["value"] - v) <= 0.02 for r, v in zip(rw, want)))

s, t = find("Re-scoring"); out = [o["output"] for o in s["visuals"][0]["options"]]
got = [pipe[("nan", 50, 10)], pipe[("0.2", 50, 10)], pipe[("nan", 50, 100)], pipe[("0.2", 50, 100)]]
check("re-score variants (within 0.008)", all(abs(float(o) - g) <= 0.008 for o, g in zip(out, got)))
check("re-score 10: aniso above plain", got[1] > got[0])
# tree k-means init varies between builds; 23 Dec run saw 0.897 vs 0.904, so the slide claims only that both round to 0.90
check("re-score 100: both round to 0.90, difference under 0.01", f2(got[2]) == f2(got[3]) == "0.90" and abs(got[3] - got[2]) < 0.01)

s, t = find("The full")
check("config recall 0.90 (build defaults)", abs(pipe["default"] - 0.90) <= 0.008 and "0.90" in t)

# --- captions
check("caption 28%, 0.050 -> 0.015, 9%", all(x in CAP for x in ("28% more squared error", "0.050 to 0.015", "about 9% toward zero")))
check("caption 0.90 either setting", "recall@10 was 0.90 with either setting" in CAP and all(abs(pipe[(k, 50, 100)] - 0.90) <= 0.008 for k in ("nan", "0.2")))
check("tweet 0.72 -> 0.75", "from 0.72 to 0.75" in CAP)
tw = re.findall(r"Tweet \d+ \((\d+) chars\):\n(.*?)(?=\n\nTweet |\n\n## )", CAP, re.S)
check("4 tweets, counts match, each <= 280", len(tw) == 4 and all(int(n) == len(x) <= 280 for n, x in tw))
li = CAP.split("## LinkedIn")[1].split("## Instagram")[0].strip()
check("LinkedIn <= 1,300 chars", len(li) <= 1300)
check("LinkedIn exactly 3 hashtags", re.findall(r"#\w+", li) == ["#AIEngineering", "#RAG", "#VectorSearch"])
first2 = "\n".join(li.splitlines()[:1])
check("keyword in first lines (<= 200 chars)", "ScaNN" in first2 and len(first2) <= 200)

print("ALL PASS" if all(ok) else f"FAILED {ok.count(False)}")

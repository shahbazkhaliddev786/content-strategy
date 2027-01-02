"""Re-run every example on the RAG #45 slides (filtered ANN) and check slide and caption text.

Run: python3 ai_engineering/rag/slides/RAG45_verify.py   (about 3 minutes)
Installs what it needs: spaCy, en_core_web_lg 3.8.0, hnswlib 0.8.0, scipy; clones hnswlib and qdrant from GitHub
to check the quoted source text.
Data: same as RAG #42-#44; queries perm[:200], indexed perm[1000:101000]; tenants default_rng(1) 0-99.
The hnswlib build is single-threaded with random_seed 100, so graph counts are checked tightly; timings within a
factor of 2 (the 0.1% scan, a few microseconds, within a factor of 3).
"""
import os
os.environ["OMP_NUM_THREADS"] = "1"; os.environ["OPENBLAS_NUM_THREADS"] = "1"; os.environ["MKL_NUM_THREADS"] = "1"
import heapq, importlib, json, pickle, re, subprocess, sys, time
from pathlib import Path

def ensure(mod, pkg, *extra):
    try: importlib.import_module(mod)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *extra, pkg], check=True)
ensure("spacy", "spacy"); ensure("hnswlib", "hnswlib==0.8.0"); ensure("scipy", "scipy")
ensure("en_core_web_lg", "https://github.com/explosion/spacy-models/releases/download/en_core_web_lg-3.8.0/en_core_web_lg-3.8.0-py3-none-any.whl", "--no-deps")
import numpy as np, spacy, hnswlib
from importlib.metadata import version
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

HERE = Path(__file__).parent
S = json.loads((HERE / "RAG45.json").read_text())["slides"]
CAP = (HERE / "RAG45_captions.md").read_text().replace("\u00a0", " ")
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("[", "").replace("]", "").replace("\u00a0", " ")
T = [plain(json.dumps(s, ensure_ascii=False)).replace("\\u00a0", " ") for s in S]
ok = []
def check(n, c): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + n, flush=True)
near = lambda shown, got, tol: abs(shown - got) <= tol
near2 = lambda shown, got, f=2: got / f <= shown <= got * f

nlp = spacy.load("en_core_web_lg"); vec = nlp.vocab.vectors
name = {}
for k, r in vec.key2row.items(): name.setdefault(r, nlp.vocab.strings[k])
A = vec.data; norm = np.linalg.norm(A, axis=1)
rows = np.array([r for r in range(len(A)) if norm[r] > 0 and r in name])
X = (A[rows] / norm[rows][:, None]).astype("float32")
perm = np.random.default_rng(0).permutation(len(X))
q = X[perm[:200]]; xb = X[perm[1000:101000]]; N = len(xb)
ten = np.random.default_rng(1).integers(0, 100, N)
F = {"50": ten < 50, "10": ten < 10, "1": ten == 7, "0.1": np.arange(N) % 1000 == 7}
cnt = {k: int(m.sum()) for k, m in F.items()}
check("filter sizes 50,019 / 10,076 / 979 / 100", cnt == {"50": 50019, "10": 10076, "1": 979, "0.1": 100}
      and "50,019 rows (50%), 10,076 (10%), 979 (1%, tenant 7), 100 (0.1%)" in T[2])
check("hnswlib 0.8.0", version("hnswlib") == "0.8.0" and "hnswlib 0.8.0" in T[1] and "hnswlib 0.8.0" in T[2] and "hnswlib 0.8.0" in CAP)

p = hnswlib.Index(space="ip", dim=300)
p.init_index(max_elements=N, M=16, ef_construction=64, random_seed=100)
p.add_items(xb, np.arange(N), num_threads=1); p.set_ef(40)
check("settings on slide", "M 16, ef_construction 64, ef 40" in T[2] and "p.set_ef(40)" in T[1])
truth = {}
for k, m in F.items():
    idx = np.where(m)[0]; truth[k] = [set(idx[np.argsort(-(xb[idx] @ v))[:10]].tolist()) for v in q]
truth_all = [set(np.argsort(-(xb @ v))[:10].tolist()) for v in q]

res = {}
t = time.time(); rec = [len(set(p.knn_query(v, k=10, num_threads=1)[0][0].tolist()) & s) / 10 for v, s in zip(q, truth_all)]
res["all"] = dict(recall=float(np.mean(rec)), ms=(time.time() - t) / len(q) * 1000)
for k, m in F.items():
    calls = [0]
    def f(i, m=m): calls[0] += 1; return bool(m[i])
    t = time.time(); got = [p.knn_query(v, k=10, num_threads=1, filter=f)[0][0] for v in q]; ms = (time.time() - t) / len(q) * 1000
    allpass = all(len(g) == 10 and m[g].all() for g in got)
    rec = float(np.mean([len(set(g.tolist()) & s) / 10 for g, s in zip(got, truth[k])]))
    idx = np.where(m)[0]
    t = time.time()
    for v in q: idx[np.argpartition(-(xb[idx] @ v), 10)[:10]]
    bms = (time.time() - t) / len(q) * 1000
    res[k] = dict(recall=rec, ms=ms, scan_ms=bms, checks=calls[0] / len(q), allpass=allpass)
    print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in res[k].items()}, flush=True)
print("nofilter", res["all"])
check("no filter recall ~0.84", near(0.84, res["all"]["recall"], 0.01) and "recall was 0.84" in T[3])
check("filtered: 10 matching rows every time at every filter", all(res[k]["allpass"] for k in F) and T[3].count("10 rows every time") == 4)
check("filtered recall 0.88 / 0.92 / 0.98 / 1.00", near(0.88, res["50"]["recall"], 0.01) and near(0.92, res["10"]["recall"], 0.01) and "recall 0.92" in T[3] and "0.88 or higher at all four filter sizes" in T[9] and "grew from 257 to 60,223" in T[9] and "0.16 at 1%" in T[9] and near(0.98, res["1"]["recall"], 0.01) and res["0.1"]["recall"] == 1.0
      and "recall 0.88" in T[3] and "recall 0.98" in T[3] and "recall 1.00" in T[3] and "recall@10 of 0.98" in CAP and "recall@10 0.98" in CAP)
ch = {k: round(res[k]["checks"]) for k in F}
check(f"rows checked 257 / 993 / 8,613 / 60,223 ({ch})", near(257, ch["50"], 3) and near(993, ch["10"], 10) and near(8613, ch["1"], 90) and near(60223, ch["0.1"], 600)
      and all(x in T[6] for x in ['"257"', '"993"', '"8,613"', '"60,223"']) and "8,613 checks to return 10 of 979 rows" in T[6] and "after 8,613 checks on average" in T[0] and "10 rows per query" in T[0]
      and "993 checks" in T[9] and "8,613 checks for 979 rows" in T[9] and "8,613 rows to return 10 of 979" in CAP and "257 rows checked per query at 50%, 993 at 10%, 8,613 at 1%, 60,223 at 0.1%" in CAP)
check("0.1%: 60% of the graph checked", round(res["0.1"]["checks"] / N * 100) == 60 and "60% of the graph" in T[6])
check("walk times 0.49 / 2.5 / 11.7 / 60.2 ms", near2(0.49, res["50"]["ms"]) and near2(2.5, res["10"]["ms"]) and near2(11.7, res["1"]["ms"]) and near2(60.2, res["0.1"]["ms"])
      and "walk 0.49 ms · scan 31.0 ms" in T[7] and "walk 2.5 ms · scan 3.7 ms" in T[7] and "walk 11.7 ms · scan 0.12 ms" in T[7] and "walk 60.2 ms · scan 0.01 ms" in T[7]
      and "0.12 ms; the walk took 11.7 ms" in CAP)
check("scan times 31.0 / 3.7 / 0.12 / 0.01 ms, order holds", near2(31.0, res["50"]["scan_ms"]) and near2(3.7, res["10"]["scan_ms"]) and near2(0.12, res["1"]["scan_ms"]) and near2(0.01, res["0.1"]["scan_ms"], 3)
      and res["50"]["ms"] < res["50"]["scan_ms"] and res["1"]["scan_ms"] < res["1"]["ms"] and res["0.1"]["scan_ms"] < res["0.1"]["ms"])

# graph: layer-0 links from hnswlib's own state
st = p.__getstate__()[0]
d = st["data_level0"].reshape(N, st["size_data_per_element"])
c0 = d[:, :4].copy().view(np.uint32)[:, 0] & 0xFFFF
links = d[:, 4:4 + 4 * st["max_M0"]].copy().view(np.int32)
lab = d[:, st["label_offset"]:st["label_offset"] + 8].copy().view(np.int64)[:, 0]
assert (lab == np.arange(N)).all()
nbrs = [links[i, :c0[i]] for i in range(N)]
check(f"bottom layer: 17.2 links per row on average ({c0.mean():.3f})", round(float(c0.mean()), 1) == 17.2 and "links to 17.2 others" in T[4] and "17.2 others" in CAP)
G = {}
for k, m in F.items():
    idx = np.where(m)[0]; pos = -np.ones(N, int); pos[idx] = np.arange(len(idx)); r, c, mn = [], [], []
    for i in idx:
        nb = nbrs[i]; nb = nb[m[nb]]; mn.append(len(nb)); r += [pos[i]] * len(nb); c += list(pos[nb])
    nc, _ = connected_components(csr_matrix((np.ones(len(r)), (r, c)), shape=(len(idx), len(idx))), directed=False)
    mn = np.array(mn); G[k] = dict(avg=float(mn.mean()), zero=float((mn == 0).mean()), comps=nc); print("graph", k, G[k])
check("matching neighbors 8.63 / 1.78 / 0.16 / 0.01", [f"{G[k]['avg']:.2f}" for k in ("50", "10", "1", "0.1")] == ["8.63", "1.78", "0.16", "0.01"]
      and all(f'"{x}"' in T[4] for x in ("8.63", "1.78", "0.16", "0.01")) and "0.16 matching neighbors" in T[10] and "0.16 are left" in CAP)
check("1%: 85% of rows have no matching neighbor, 893 pieces", round(G["1"]["zero"] * 100) == 85 and G["1"]["comps"] == 893
      and "85% of tenant 7's rows have no matching neighbor" in T[4] and "979 rows fall into 893 separate pieces" in T[4]
      and "85% of the rows passing a 1% filter had no matching neighbor in the hnswlib graph" in T[0] and "pgvector's post-filtering (ef_search 40) returned 0.44 rows" in T[3] and "85% of those rows" in CAP and "85% of the rows passing a 1% filter" in CAP)

def walk(v, m, start, ef=40):
    s = float(-(xb[start] @ v)); cand = [(s, start)]; top = [(-s, start)]; seen = {start}
    while cand:
        dd, u = heapq.heappop(cand)
        if len(top) >= ef and dd > -top[0][0]: break
        for w in nbrs[u]:
            if w in seen or not m[w]: continue
            seen.add(w); dw = float(-(xb[w] @ v))
            if len(top) < ef or dw < -top[0][0]:
                heapq.heappush(cand, (dw, w)); heapq.heappush(top, (-dw, w))
                if len(top) > ef: heapq.heappop(top)
    return [w for _, w in sorted(top, reverse=True)[:10]], len(seen)
rng = np.random.default_rng(2); W = {}
for k, m in F.items():
    idx = np.where(m)[0]; rec, nr, sn = [], [], []
    for v, tr in zip(q, truth[k]):
        g, seen = walk(v, m, int(rng.choice(idx))); rec.append(len(set(g) & tr) / 10); nr.append(len(g)); sn.append(seen)
    nr = np.array(nr); W[k] = dict(recall=float(np.mean(rec)), rows=float(nr.mean()), short=int((nr < 10).sum()), seen=float(np.mean(sn))); print("walk", k, W[k])
check("matches-only walk: 50% 9.87 rows recall 0.69; 10% 7.93, 51 short, 0.06; 1% 1.23, 200 short, 0.00",
      f"{W['50']['rows']:.2f}" == "9.87" and f"{W['50']['recall']:.2f}" == "0.69" and f"{W['10']['rows']:.2f}" == "7.93" and W["10"]["short"] == 51
      and f"{W['10']['recall']:.2f}" == "0.06" and f"{W['1']['rows']:.2f}" == "1.23" and W["1"]["short"] == 200 and f"{W['1']['recall']:.2f}" == "0.00"
      and "9.87 rows · recall 0.69" in T[5] and "7.93 rows · 51 of 200 short · recall 0.06" in T[5] and "1.23 rows · 200 of 200 short · recall 0.00" in T[5])
check("1%: walk reached 1.2 rows", f"{W['1']['seen']:.1f}" == "1.2" and "reached 1.2 rows on average" in T[5] and "reached 1.2 rows on average" in CAP)

# Qdrant threshold arithmetic: 1 KB = one 256-number vector; 300 numbers = 300/256 KB
thr = 10000 / (300 / 256)
check(f"10,000 KB ~ 8,500 vectors of 300 numbers ({thr:.0f}); 979 below, 10,076 above", round(thr, -2) == 8500 and 979 < thr < 10076 and "about 8,500" in T[8])

# source quotes
def clone(url, dst):
    if not Path(dst).exists(): subprocess.run(["git", "clone", "-q", "--depth", "1", url, dst], check=True)
clone("https://github.com/nmslib/hnswlib.git", "/tmp/hnswlib-src"); clone("https://github.com/qdrant/qdrant.git", "/tmp/qdrant-src")
rd = " ".join(Path("/tmp/hnswlib-src/README.md").read_text().split())
alg = Path("/tmp/hnswlib-src/hnswlib/hnswalg.h").read_text()
check("hnswlib README: filter returns allowed ids; slow in Python multithreaded", "returns elements with allowed ids" in rd and "search with a filter works slow in python" in rd and "Python filter call per row checked" in T[7])
check("hnswlib source: stop only when ef results held", "flag_stop_search = candidate_dist > lowerBound && top_candidates.size() == ef;" in alg
      and "(*isIdAllowed)(getExternalLabel(candidate_id))" in alg and "holds ef matches (40 here)" in T[1])
cfg = Path("/tmp/qdrant-src/config/config.yaml").read_text()
disp = Path("/tmp/qdrant-src/lib/segment/src/index/hnsw_index/hnsw/read_view/dispatch.rs").read_text()
check("Qdrant: full_scan_threshold_kb 10000, payload_m, 'if cardinality is small - use plain index'",
      "full_scan_threshold_kb: 10000" in cfg and "1Kb = 1 vector of size 256" in cfg and "payload_m: null" in cfg and "If unset, the value of m is used" in cfg and "payload_m: null  # null = use m" in T[8] and "additional payload-aware links" in cfg.lower()
      and "// if cardinality is small - use plain index" in disp and "if cardinality is small - use plain index" in T[8] and "if cardinality is small - use plain index" in CAP
      and "full_scan_threshold_kb: 10000" in T[8] and "10,000 by default" in T[10] and "10,000 by default" in CAP)

# captions mechanics
tw = re.findall(r"Tweet \d \((\d+) chars\):\n(.+?)(?=\n\nTweet|\n\n## )", CAP, re.S)
check("tweets <= 280 and counts match", len(tw) == 4 and all(len(t.strip()) <= 280 and int(n) == len(t.strip()) for n, t in tw) and "Filtered ANN" in tw[0][1] and "Python filter call" in tw[3][1])
li = CAP.split("## LinkedIn\n\n")[1].split("\n\n## Instagram")[0]
first2 = "\n".join(li.splitlines()[:2])
check("LinkedIn: 3 hashtags, <= 1,300 chars, keyword in first 2 lines (<= 200)", len(re.findall(r"#\w+", li)) == 3 and len(li) <= 1300 and "Filtered ANN" in first2 and len(first2) <= 200)
ig = CAP.split("## Instagram\n\n")[1].split("\n\n## Facebook")[0]
check("Instagram 3-5 hashtags", 3 <= len(re.findall(r"#\w+", ig)) <= 5)
print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

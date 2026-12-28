"""Re-run every example on the RAG #41 slides (tuning the index: HNSW build-time vs query-time knobs) and check slide and caption text.

Run: python3 ai_engineering/rag/slides/RAG41_verify.py   (about 4 minutes with 2 CPU threads)
Installs what it needs on first run: spaCy, en_core_web_lg 3.8.0, faiss-cpu.

Same data and split as RAG34-40: 342,918 L2-normalized word vectors from en_core_web_lg, 1,000 held out as queries
(numpy default_rng(0)), 341,918 indexed, inner product. Graphs are built with 2 threads; searches run on 1 thread,
1,000 queries in one batch (total seconds = ms per query). HNSW insertion order with several threads is not fully
deterministic, so recall is checked to round to the slide value +-0.01 and timings within a factor of 2.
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
POST = json.loads((HERE / "RAG41.json").read_text()); S = POST["slides"]
CAP = (HERE / "RAG41_captions.md").read_text().replace("\u00a0", " ")
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("[", "").replace("]", "").replace("\u00a0", " ")
T = [plain(json.dumps(s, ensure_ascii=False)) for s in S]
def find(p): return next((s, t) for s, t in zip(S, T) if plain(s.get("title", "")).startswith(p))
ok = []
def check(n, c): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + n, flush=True)
near2 = lambda shown, got: got / 2 <= shown <= got * 2
r2 = lambda v: round(v + 1e-9, 2)
close = lambda shown, got: abs(shown - got) <= 0.0101

# defaults and API facts
ix0 = faiss.IndexHNSWFlat(8, 16)
check("Faiss defaults efConstruction 40, efSearch 16", ix0.hnsw.efConstruction == 40 and ix0.hnsw.efSearch == 16
      and "40" in T[1] and "16" in T[1] and faiss.SearchParametersHNSW().efSearch == 16)
check("Faiss bottom layer has 2*M link slots, int32 ids", ix0.hnsw.nb_neighbors(0) == 32 and ix0.hnsw.nb_neighbors(1) == 16)
ix0.add(np.random.rand(50, 8).astype("float32"))
check("links stored as int32 (4 bytes)", faiss.vector_to_array(ix0.hnsw.neighbors).dtype == np.int32)
check("Faiss version 1.16.1 on slide 3 and in captions", faiss.__version__ == "1.16.1" and "1.16.1" in T[2] and "1.16.1" in CAP)

nlp = spacy.load("en_core_web_lg"); vec = nlp.vocab.vectors
name = {}
for k, r in vec.key2row.items(): name.setdefault(r, nlp.vocab.strings[k])
A = vec.data; norm = np.linalg.norm(A, axis=1)
rows = np.array([r for r in range(len(A)) if norm[r] > 0 and r in name])
X = (A[rows] / norm[rows][:, None]).astype("float32")
perm = np.random.default_rng(0).permutation(len(X))
q, xb = X[perm[:1000]], X[perm[1000:]]; N = len(xb)
check(f"N = 341,918 ({N:,})", N == 341918 and "341,918" in T[2] and "341,918" in CAP)
exact = faiss.IndexFlatIP(300); exact.add(xb); _, true = exact.search(q, 10)
rec = lambda g: float(np.mean([len(set(x[:10]) & set(y)) / 10 for x, y in zip(g, true)]))
def size(ix):
    f = tempfile.mktemp(); faiss.write_index(ix, f); n = os.path.getsize(f); os.remove(f); return n
EFS = [16, 32, 64, 128, 256, 512]
R = {}
for M, efc in [(8, 40), (16, 40), (32, 40), (16, 200)]:
    faiss.omp_set_num_threads(2)
    ix = faiss.IndexHNSWFlat(300, M, faiss.METRIC_INNER_PRODUCT); ix.hnsw.efConstruction = efc
    a = time.time(); ix.add(xb); b = time.time() - a
    faiss.omp_set_num_threads(1)
    r = {"build": b, "bpv": size(ix) / N}
    for ef in EFS:
        p = faiss.SearchParametersHNSW(efSearch=ef)
        a = time.time(); _, I = ix.search(q, 10, params=p); r[ef] = (rec(I), time.time() - a)
    # per-call params leave the index's own efSearch unchanged (no rebuild, no state change)
    r["unchanged"] = ix.hnsw.efSearch == 16
    print(M, efc, {k: v for k, v in r.items()}, flush=True); R[(M, efc)] = r; del ix
check("per-call SearchParametersHNSW leaves index efSearch at 16", all(r["unchanged"] for r in R.values()))

# slide 4: ef_search sweep on M=32
s, t = find("ef_search: the"); rw = s["visuals"][0]["rows"]; g = R[(32, 40)]
for row, ef in zip(rw, EFS):
    rc, ms = g[ef]; v, m = re.match(r"([\d.]+) · ([\d.]+) ms", row["text"]).groups()
    check(f"ef {ef}: recall {v} vs {rc:.4f}; {m} ms within 2x of {ms:.2f}", row["label"] == str(ef) and close(float(v), rc) and float(v) == row["value"] and near2(float(m), ms))
ms_ = [g[e][1] for e in EFS]; rc_ = [g[e][0] for e in EFS]
ratios = [b / a for a, b in zip(ms_, ms_[1:])]; gains = [b - a for a, b in zip(rc_, rc_[1:])]
print("time ratios", [round(x, 2) for x in ratios], "gains", [round(x, 4) for x in gains])
check("each doubling added roughly 60-90% time (1.4-2.2x allowed for machine noise)", all(1.4 <= x <= 2.2 for x in ratios))
check("recall gains shrink from about +0.07 to +0.02", all(b <= a + 0.005 for a, b in zip(gains, gains[1:])) and r2(gains[0]) in (0.06, 0.07, 0.08) and r2(gains[-1]) in (0.01, 0.02, 0.03))
check("hook/caption 0.79 -> 0.98", close(0.79, rc_[0]) and close(0.98, rc_[-1]) and "0.79" in T[0] and "0.98" in T[0] and "0.79 to 0.98" in CAP)
check("caption times 0.11 / 0.30 / 1.80 ms", all(x in CAP for x in ["0.11 ms", "0.30 ms", "1.80 ms"]))

# slide 6: ceiling at ef 512
s, t = find("M shifts"); rw = s["visuals"][0]["rows"]
for row, M in zip(rw, [8, 16, 32]):
    rc, ms = R[(M, 40)][512]; v, m = re.match(r"([\d.]+) · ([\d.]+) ms", row["text"]).groups()
    check(f"M={M} at 512: {v} vs {rc:.4f}, {m} ms vs {ms:.2f}", close(float(v), rc) and near2(float(m), ms))
check("M=8 64->512: 0.71 -> 0.86", close(0.71, R[(8, 40)][64][0]) and close(0.86, R[(8, 40)][512][0]) and "0.71 to 0.86" in t)
check("M=8 stays below 0.9 at every ef tested", all(R[(8, 40)][e][0] < 0.9 for e in EFS))

# slide 7: memory and build
s, t = find("M costs"); rw = {r["label"]: r for r in s["visuals"][0]["rows"]}
for M in [8, 16, 32]:
    r = R[(M, 40)]; v, b = re.match(r"([\d,]+) · (\d+) s", rw[f"M={M}"]["text"]).groups()
    check(f"M={M}: {v} bytes vs {r['bpv']:.1f}; {b} s within 2x of {r['build']:.0f}", int(v.replace(",", "")) == round(r["bpv"]) and near2(int(b), r["build"]))
extra = [round(R[(M, 40)]["bpv"] - 1200) for M in [8, 16, 32]]
check(f"graph adds {extra} bytes", "81, 144 and 272" in t and extra == [81, 144, 272])
# the slide marks only M=32 as the slow build; M=8 vs M=16 build times sit within thread-scheduling noise
check("M=32 is the slowest build", R[(32, 40)]["build"] > max(R[(8, 40)]["build"], R[(16, 40)]["build"]))

# slide 8: ef_construction
s, t = find("ef_construction"); o = s["visuals"][0]["options"]
a, b = R[(16, 40)], R[(16, 200)]
check(f"efc40 at ef64 {a[64][0]:.4f} ~0.82, efc200 {b[64][0]:.4f} ~0.91", close(0.82, a[64][0]) and close(0.91, b[64][0]) and "0.82" in o[0]["output"] and "0.91" in o[1]["output"])
check("same bytes per vector, 1,344", round(a["bpv"]) == round(b["bpv"]) == 1344)
check(f"build 19 s / 99 s within 2x ({a['build']:.0f}, {b['build']:.0f}); about 5x ({b['build']/a['build']:.1f})",
      near2(19, a["build"]) and near2(99, b["build"]) and 3.5 <= b["build"] / a["build"] <= 6.5)
check("matches M=32 (both round to 0.91 at ef64), 128 fewer bytes", close(0.91, R[(32, 40)][64][0]) and round(R[(32, 40)]["bpv"]) - round(b["bpv"]) == 128)

# slide 9: cheapest way to 0.9
def first09(r):
    return next(((e, r[e][1]) for e in EFS if round(r[e][0], 2) >= 0.9), None)
s, t = find("Cheapest"); o = s["visuals"][0]["options"]
check("M=8 not reached by 512", first09(R[(8, 40)]) is None and "Not reached by 512 (0.86)" in o[0]["output"])
for opt, key in zip(o[1:], [(16, 40), (32, 40), (16, 200)]):
    e, ms = first09(R[key]); se, sm = re.match(r"(\d+) · ([\d.]+) ms", opt["output"]).groups()
    check(f"{key}: ef {se} vs {e}; {sm} ms within 2x of {ms:.2f}", int(se) == e and near2(float(sm), ms))

# caption numbers
check("caption: M=8 0.86 at 512; 0.82 -> 0.91; about 5x", "0.86 at ef_search 512" in CAP and "from 0.82 to 0.91" in CAP and "5×" in CAP)
tweets = re.findall(r"Tweet \d+ \((\d+) chars\):\n(.*?)(?=\n\nTweet|\n\n## )", CAP, re.S)
check(f"tweets <= 280 and counts match {[len(b) for _, b in tweets]}", tweets and all(len(b) <= 280 and int(n) == len(b) for n, b in tweets))
li = CAP.split("## LinkedIn")[1].split("## Instagram")[0].strip()
check("LinkedIn <= 1,300 chars, exactly 3 hashtags", len(li) <= 1300 and len(re.findall(r"#\w+", li)) == 3)
first2 = "\n".join(li.splitlines()[:2])
check("primary keyword in first 2 lines (<=200 chars)", "Tuning the index" in first2 and len(first2) <= 200)

print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

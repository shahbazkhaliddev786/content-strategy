"""Re-run every example on the RAG #35 slides (HNSW) and check the slide and caption text.

Run: python3 ai_engineering/rag/slides/RAG35_verify.py   (about 4 minutes; needs root for the pgvector check)
Installs what it needs on first run: spaCy, en_core_web_lg 3.8.0, faiss-cpu, PostgreSQL 16 with pgvector 0.6.0 (Ubuntu apt).

Same data and split as RAG34_verify.py: 342,918 L2-normalized word vectors from en_core_web_lg, 1,000 held out as queries
(numpy default_rng(0)), 341,918 indexed. One thread. Timings vary by machine, so they are checked within a factor of 2.
The single-path walk is re-implemented here over the links Faiss stored (greedy in every layer, one candidate).
"""
import importlib, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

def ensure(mod, pkg, *extra):
    try: importlib.import_module(mod)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *extra, pkg], check=True)
ensure("spacy", "spacy"); ensure("faiss", "faiss-cpu")
ensure("en_core_web_lg", "https://github.com/explosion/spacy-models/releases/download/en_core_web_lg-3.8.0/en_core_web_lg-3.8.0-py3-none-any.whl", "--no-deps")
import numpy as np, spacy, faiss

HERE = Path(__file__).parent
POST = json.loads((HERE / "RAG35.json").read_text()); S = POST["slides"]
CAP = (HERE / "RAG35_captions.md").read_text()
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("[", "").replace("]", "").replace("\u00a0", " ")
T = [plain(" ".join(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for v in s.values())) for s in S]
find = lambda p: next((s, t) for s, t in zip(S, T) if plain(s.get("title", "")).startswith(p))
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
qrow = {W[i]: a for a, i in enumerate(perm[:1000])}; w = lambda i: W[Bi[i]]

def ms(ix, qs):
    t = []
    for q in qs:
        a = time.perf_counter(); ix.search(q[None], 10); t.append(time.perf_counter() - a)
    return float(np.median(t) * 1e3)
def size(ix):
    f = tempfile.mktemp(); faiss.write_index(ix, f); n = os.path.getsize(f); os.remove(f); return n
exact = faiss.IndexFlatIP(300); exact.add(xb); _, true = exact.search(queries, 10)

# the HNSW index is built by running the code on the "A starting config" slide
s, t = find("A starting"); code = re.sub(r"\{\{(.+?)\}\}", r"\1", s["visuals"][0]["code"])
ns = dict(faiss=faiss, xb=xb, q=queries); fresh = faiss.IndexHNSWFlat(300, 32); d = fresh.hnsw
a = time.time(); exec(code, ns); build = time.time() - a; h = ns["index"]; hn = h.hnsw
check("Faiss defaults efSearch 16, efConstruction 40", d.efSearch == 16 and d.efConstruction == 40)
rec = lambda g: np.mean([len(set(x) & set(y)) / 10 for x, y in zip(g, true)])
check("slide code runs, efSearch 64 gives 0.91", f"{rec(ns['ids']):.2f}" == "0.91" and "At 64 it gave 0.91" in t and "0.79" in t)
try: h.remove_ids(np.array([1])); removed = True
except RuntimeError: removed = False
check("remove_ids raises", not removed)

st = faiss.cvar.hnsw_stats; R = {}
for ef in (16, 40, 64, 128, 256):
    hn.efSearch = ef; st.reset(); _, g = h.search(queries, 10); R[ef] = (rec(g), st.ndis / 1000)
s, t = find("A longer list"); rw = s["visuals"][0]["rows"]
check("recall and comparisons per ef", all(r["label"] == f"ef {e}" and abs(r["value"] - x) < 5e-3 and r["text"].replace("\u00a0", " ") == f"{x:.2f} · {n:,.0f}" for r, (e, (x, n)) in zip(rw, R.items())) and len(rw) == 5)

nb = faiss.vector_to_array(hn.neighbors); off = faiss.vector_to_array(hn.offsets).astype("int64")
cum = faiss.vector_to_array(hn.cum_nneighbor_per_level).astype("int64"); lev = faiss.vector_to_array(hn.levels)
def links(i, l): return [int(j) for j in nb[off[i] + cum[l]:off[i] + cum[l + 1]] if j >= 0]
def walk(q):
    cur = hn.entry_point; path = [(hn.max_level, cur)]; n = 1
    for l in range(hn.max_level, -1, -1):
        while c := links(cur, l):
            n += len(c); sim = xb[c] @ q; b = int(sim.argmax())
            if sim[b] <= xb[cur] @ q: break
            cur = c[b]; path.append((l, cur))
    return path, n

s, t = find("Each layer up"); rw = s["visuals"][0]["rows"]
check("vectors per layer", [r["value"] for r in rw] == [int((lev > l).sum()) for l in (4, 3, 2, 1, 0)] and all(r["text"] == f"{r['value']:,}" for r in rw))
sims = []
for l in range(4):
    ids = np.flatnonzero(lev > l)[:2000]; sims.append(np.mean([float(xb[i] @ xb[j]) for i in ids for j in links(i, l)]))
print("mean link similarity, layers 0-3:", [round(x, 2) for x in sims])
check("links get longer with each layer up", sims[0] > sims[1] > sims[2] > sims[3])

p, n = walk(queries[qrow["zebra"]]); z = queries[qrow["zebra"]]
s, t = find("One walk"); steps = s["visuals"][0]["steps"]
want = [([w(i) for l, i in p if l == L], float(xb[[i for l, i in p if l == L][-1]] @ z)) for L in (4, 3, 2, 1, 0)]
check("zebra walk per layer", all(re.findall(r"`(.+?)`", x) == ws and x.endswith(f"{v:.2f}") and x.startswith(f"Layer {4 - k}:") for k, (x, (ws, v)) in enumerate(zip(steps, want))))
check("zebra: 241 comparisons, ends on the true nearest, not indexed", n == 241 and "241" in t and p[-1][1] == true[qrow["zebra"]][0] and w(p[-1][1]) == "giraffe" and "zebra" not in {W[i] for i in Bi})
g0 = {w(j) for j in links(p[-1][1], 0)}; s, t = find("Every vector"); o = s["visuals"][0]["options"]
check("giraffe links", len(g0) == 60 and all(x in g0 for k in o for x in k["output"].split(", ")))

a = qrow["truthful"]; p, n = walk(queries[a]); e = p[-1][1]; hn.efSearch = 16; _, g = h.search(queries[a][None], 10)
s, t = find("A walk can"); o = s["visuals"][0]["options"]
check("truthful stops on insightful", w(e) == "insightful" and len(links(e, 0)) == 24 and o[0]["output"] == f"insightful, {float(xb[e] @ queries[a]):.2f}")
check("16 candidates: all 10", set(g[0]) == set(true[a]) and o[1]["output"].startswith(", ".join(w(i) for i in g[0][:4])))
one = sum(walk(q)[0][-1][1] == true[k][0] for k, q in enumerate(queries))
check(f"one path finds the nearest {one} of 1,000", f"{one} times" in t)

a = time.time(); ivf = faiss.index_factory(300, "IVF1024,Flat", faiss.METRIC_INNER_PRODUCT); ivf.train(xb[:100_000]); ivf.add(xb); ivf_build = time.time() - a
si = faiss.cvar.indexIVF_stats; ivf.nprobe = 32; si.reset(); _, g = ivf.search(queries, 10); nd = si.ndis / 1000; hn.efSearch = 64
tm = [ms(h, queries[:300]), ms(ivf, queries[:300]), ms(exact, queries[:100])]; print("ms", tm, "build", build, ivf_build)
s, t = find("Same recall"); v = [r["value"] for r in s["visuals"][0]["rows"]]
check("comparisons: exact, IVF, HNSW", v == [N, round(nd), round(R[64][1])] and f"{rec(g):.2f}" == f"{R[64][0]:.2f}" == "0.91")
check("timings within 2x", all(near2(x, y) for x, y in zip((.5, 1.5, 30), tm)) and near2(100, build) and near2(10, ivf_build))

s, t = find("You pay"); rw = s["visuals"][0]["rows"]; L = {300: size(h) / N - 1200}
for dim in (768, 1536):
    k = faiss.IndexHNSWFlat(dim, 32); k.add(np.random.default_rng(0).standard_normal((3000, dim)).astype("float32")); L[dim] = size(k) / 3000 - dim * 4
print("link bytes", L)
check("link bytes about 270 at any dimension", all(265 < x < 280 for x in L.values()))
check("M caps links: 32 in upper layers, 64 in layer 0", hn.nb_neighbors(1) == 32 and hn.nb_neighbors(0) == 64 and "twice that in layer 0" in t)
check("link share of vector bytes", [r["text"] for r in rw] == [f"{x / (dim * 4):.0%}" for dim, x in L.items()])
check("6.4 GB per million at 1,536", round((6144 + L[1536]) / 1000, 1) == 6.4 and "6.4 GB" in t)

if not Path("/usr/share/postgresql/16/extension/vector.control").exists():
    subprocess.run("apt-get update -q && apt-get install -y -q postgresql-16 postgresql-16-pgvector", shell=True, check=True, stdout=subprocess.DEVNULL)
subprocess.run(["service", "postgresql", "start"], stdout=subprocess.DEVNULL); time.sleep(3)
def sql(x): return subprocess.run(["su", "postgres", "-c", "psql -v ON_ERROR_STOP=1 -qAt"], input=x, capture_output=True, text=True, check=True, cwd="/").stdout.split()
f = lambda v: "[" + ",".join(f"{x:.6g}" for x in v) + "]"
sql("DROP TABLE IF EXISTS chunks; CREATE EXTENSION IF NOT EXISTS vector; CREATE TABLE chunks(id int, embedding vector(300));\nCOPY chunks FROM stdin;\n"
    + "\n".join(f"{i}\t{f(xb[i])}" for i in range(50_000)) + "\n\\.\nSET maintenance_work_mem='1GB'; CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops); ANALYZE chunks;")
cnt = lambda lim, where="", pre="": sql(f"{pre} SELECT count(*) FROM (SELECT id FROM chunks {where} ORDER BY embedding <=> '{f(queries[0])}' LIMIT {lim}) t;")[-1]
ver, dflt = sql("SELECT '[1]'::vector IS NULL; SELECT extversion FROM pg_extension WHERE extname='vector'; SHOW hnsw.ef_search;")[1:]
got = cnt(100), cnt(100, pre="SET hnsw.ef_search = 100;"), cnt(10, "WHERE id % 10 = 0"); print("pgvector", ver, dflt, got)
s, t = find("LIMIT 100")
check("pgvector: 40 rows, then 100, filter leaves 1", (ver, dflt) == ("0.6.0", "40") and got == ("40", "100", "1") and "LIMIT 100" in S[0]["hook"] and "40 rows" in S[0]["hook"] and all(x in t for x in ("0.6.0", "40 rows", "100 rows", "gave 1 row here", "50,000")))

check("captions: numbers", all(x in CAP for x in ("341,918", "91%", "1,800", "270 bytes", "LIMIT 100 returned 40 rows", "LIMIT 100 query returned 40 rows", "from 0.79 to 0.91", "241", "0.79 at 16", "0.91 at 64")) and round(R[64][1], -2) == 1800)
tw = re.findall(r"Tweet \d \((\d+) chars\):\n(.*?)(?=\n\nTweet|\n\n## )", CAP, re.S)
check("tweets at most 280", len(tw) == 4 and all(int(c) == len(x) <= 280 for c, x in tw))
print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

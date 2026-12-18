"""Re-run every example on the RAG #36 slides (IVF) and check the slide and caption text.

Run: python3 ai_engineering/rag/slides/RAG36_verify.py   (a few minutes; needs root for the pgvector check)
Installs what it needs on first run: spaCy, en_core_web_lg 3.8.0, faiss-cpu, psycopg, PostgreSQL 16 with pgvector 0.6.0 (Ubuntu apt).

Same data and split as RAG34/35: 342,918 L2-normalized word vectors from en_core_web_lg, 1,000 held out as queries
(numpy default_rng(0)), 341,918 indexed. IVF1024,Flat trained on xb[:100_000] (a random sample, since xb is shuffled).
pgvector recall varies by build: across 7 builds each (18 Dec), index-then-load gave 0.47 to 0.58,\nload-then-index 0.88 to 0.92 (RAG36_sources.md). Timings vary by machine, so they are checked within a factor of 2. The HNSW build time (about 100 s) is from RAG35_verify.py.
"""
import importlib, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

def ensure(mod, pkg, *extra):
    try: importlib.import_module(mod)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *extra, pkg], check=True)
ensure("spacy", "spacy"); ensure("faiss", "faiss-cpu"); ensure("psycopg", "psycopg[binary]")
ensure("en_core_web_lg", "https://github.com/explosion/spacy-models/releases/download/en_core_web_lg-3.8.0/en_core_web_lg-3.8.0-py3-none-any.whl", "--no-deps")
import numpy as np, spacy, faiss

HERE = Path(__file__).parent
POST = json.loads((HERE / "RAG36.json").read_text()); S = POST["slides"]
CAP = (HERE / "RAG36_captions.md").read_text().replace("\u00a0", " ")
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("[", "").replace("]", "").replace("\u00a0", " ")
T = [plain(" ".join(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for v in s.values())) for s in S]
def find(p): return next((s, t) for s, t in zip(S, T) if plain(s.get("title", "")).startswith(p))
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
rec = lambda g: np.mean([len(set(x) & set(y)) / 10 for x, y in zip(g, true)])
st = faiss.cvar.indexIVF_stats
def size(ix):
    f = tempfile.mktemp(); faiss.write_index(ix, f); n = os.path.getsize(f); os.remove(f); return n
def build(nlist, tr):
    ix = faiss.index_factory(300, f"IVF{nlist},Flat", faiss.METRIC_INNER_PRODUCT); a = time.time(); ix.train(tr); ix.add(xb); return ix, time.time() - a

ivf, ivf_build = build(1024, xb[:100_000]); sizes = np.array([ivf.invlists.list_size(i) for i in range(1024)])
_, assign = ivf.quantizer.search(xb, 1); assign = assign[:, 0]
check("Faiss nprobe default 1", ivf.nprobe == 1 and "default 1" in find("A starting")[1])

# slide 2: giraffe bucket
s, t = find("Vectors sorted"); g = assign[BW.index("giraffe")]; members = {BW[j] for j in np.flatnonzero(assign == g)}
check("giraffe bucket: 439 words incl. elephants, walrus, otter, toucan", sizes[g] == 439 and {"elephants", "walrus", "otter", "toucan"} <= members and "439" in t and f"{N:,}" in t)

# slide 3: comparisons at nprobe 32
ivf.nprobe = 32; nd = []
for q in queries:
    st.reset(); ivf.search(q[None], 10); nd.append(st.ndis)
nd = np.array(nd); s, t = find("A query opens")
check("nprobe 32: 13,752 compared on average, 4%", f"{nd.mean():,.0f}" == "13,752" and f"{nd.mean() / N:.0%}" == "4%" and "13,752" in t and "4%" in t)

# slide 4: unionisation
_, qc = ivf.quantizer.search(queries, 1024)
rk = np.array([int(np.flatnonzero(qc[i] == assign[true[i][0]])[0]) for i in range(1000)])
a = QW.index("unionisation"); s, t = find("Neighbors across"); o = s["visuals"][0]["options"]
check("unionisation: nearest is unionization 0.67, 72nd-nearest bucket", BW[true[a][0]] == "unionization" and f"{float(queries[a] @ xb[true[a][0]]):.2f}" == "0.67" and rk[a] + 1 == 72 and "72nd" in t)
res = {}
for p in (32, 128):
    ivf.nprobe = p; _, gg = ivf.search(queries[a][None], 10); res[p] = [BW[j] for j in gg[0]]
tw = [BW[j] for j in true[a]]
check("nprobe 32: 8 of 10, no unionization/unionised; 128: 10 of 10",
      len(set(res[32]) & set(tw)) == 8 and "unionization" not in res[32] and "unionised" not in res[32]
      and set(res[128]) == set(tw) and o[0]["output"].startswith(", ".join(res[32][:3])) and o[1]["output"].startswith(", ".join(res[128][:4])))
check("true nearest in nearest bucket 54%, nearest 32 93%", f"{(rk < 1).mean():.0%}" == "54%" and f"{(rk < 32).mean():.0%}" == "93%" and "54%" in t and "93%" in t)

# slide 5: bucket sizes
s, t = find("Buckets come"); rw = s["visuals"][0]["rows"]
check("bucket sizes 1 / 296 / 1,724", [r["value"] for r in rw] == [sizes.min(), float(np.median(sizes)), sizes.max()] and [r["text"] for r in rw] == ["1", "296", "1,724"])
check("per-query comparisons 7,117 to 20,541", f"{nd.min():,}" in t and f"{nd.max():,}" in t and (nd.min(), nd.max()) == (7117, 20541))
big = [BW[j] for j in np.flatnonzero(assign == sizes.argmax())]
check("largest bucket: all-caps words ending in a period", "SERVICE." in big and "PHYSICS." in big and np.mean([bool(re.fullmatch(r"[A-Z0-9]+\.", x)) for x in big]) > 0.8)

# slide 6: training
fresh = faiss.index_factory(300, "IVF1024,Flat", faiss.METRIC_INNER_PRODUCT)
try: fresh.add(xb[:10]); added = True
except RuntimeError as e: added = "'is_trained' failed" not in str(e)
try: fresh.train(xb[:500]); few = True
except RuntimeError: few = False
check("add before train fails; fewer points than buckets fails; 39 per centroid", not added and not few and faiss.ClusteringParameters().min_points_per_centroid == 39 and 39 * 1024 == 39936)

# slide 7: skewed samples
s, t = find("A skewed"); o = s["visuals"][0]["options"]
low = np.array([bool(re.fullmatch(r"[a-z]+", x)) for x in BW]); cap = np.array([bool(re.fullmatch(r"[A-Z][a-z]+", x)) for x in BW])
got = []
for tr in (xb[:100_000], xb[low][:100_000], xb[cap][:100_000]):
    ix, _ = build(1024, tr); ix.nprobe = 32; st.reset(); _, gg = ix.search(queries, 10)
    got.append((f"{rec(gg):.2f} · {st.ndis / 1000:,.0f}", max(ix.invlists.list_size(i) for i in range(1024))))
print("skewed", got)
check("skewed samples: recall · comparisons", [x["output"] for x in o] == [x for x, _ in got])
check("largest bucket 1,724 -> 12,238 with capitalized-only", got[0][1] == 1724 and got[2][1] == 12238 and "12,238" in t)
check("captions: 0.91 -> 0.86, more than twice the comparisons", "from 0.91 to 0.86" in CAP and "more than twice" in CAP and 29753 / 13752 > 2)

# slide 9: pgvector rule on the Faiss index
s, t = find("Where to start"); ix, _ = build(342, xb[:100_000]); ix.nprobe = 18; _, gg = ix.search(queries, 10)
check("rows/1000 = 342 lists, sqrt = 18 probes, recall 0.91", round(N / 1000) == 342 and round(342 ** .5) == 18 and f"{rec(gg):.2f}" == "0.91" and "0.91" in t)

# slide 10: memory and build time
s, t = find("IVF is light"); rw = s["visuals"][0]["rows"]
ivf_extra = (size(ivf) - N * 1200) / N
h = faiss.IndexHNSWFlat(300, 32); h.add(xb[:20000]); hnsw_extra = size(h) / 20000 - 1200
print("bytes per vector beyond the vector", ivf_extra, hnsw_extra, "ivf build s", ivf_build)
check("IVF 12, HNSW 272 bytes per vector", rw[0]["text"] == f"{ivf_extra:.0f}" and rw[1]["text"] == f"{hnsw_extra:.0f}")
check("IVF build about 11 s", near2(11, ivf_build) and "about 11 seconds" in t)

# slide 11: starting config runs
s, t = find("A starting"); code = re.sub(r"\{\{(.+?)\}\}", r"\1", s["visuals"][0]["code"])
ns = dict(faiss=faiss, xb=xb, q=queries, rng=np.random.default_rng(0)); exec(code, ns)
tm = []
for q in queries[:300]:
    a = time.perf_counter(); ns["ivf"].search(q[None], 10); tm.append(time.perf_counter() - a)
ms = float(np.median(tm) * 1e3); print("ms", ms)
check("starting config: recall 0.91, about 1.5 ms", f"{rec(ns['ids']):.2f}" == "0.91" and near2(1.5, ms) and "0.91" in t)

# slide 8: pgvector, index before vs after load, then REINDEX
if not Path("/usr/share/postgresql/16/extension/vector.control").exists():
    subprocess.run("apt-get update -q && apt-get install -y -q postgresql-16 postgresql-16-pgvector", shell=True, check=True, stdout=subprocess.DEVNULL)
subprocess.run("service postgresql start", shell=True, stdout=subprocess.DEVNULL)
subprocess.run("su postgres -c \"psql -qc 'create role root superuser login'\" 2>/dev/null; su postgres -c 'createdb -O root rag36' 2>/dev/null", shell=True)
import psycopg
con = psycopg.connect("dbname=rag36 host=/var/run/postgresql", autocommit=True); c = con.cursor()
c.execute("create extension if not exists vector"); c.execute("select extversion from pg_extension where extname='vector'"); ver = c.fetchone()[0]
pb = xb[:50000]; pq = queries[:200]; ptrue = np.argsort(-(pq @ pb.T), axis=1)[:, :10] + 1
lit = lambda v: "[" + ",".join(f"{x:.6f}" for x in v) + "]"
def load(n0, n1):
    with c.copy("COPY chunks (id, embedding) FROM STDIN") as cp:
        for i in range(n0, n1): cp.write_row((i + 1, lit(pb[i])))
def precall():
    c.execute("set ivfflat.probes = 7"); r = []
    for i, v in enumerate(pq):
        c.execute("select id from chunks order by embedding <=> %s::vector limit 10", (lit(v),))
        r.append(len({x[0] for x in c.fetchall()} & set(ptrue[i])) / 10)
    return float(np.mean(r))
mk = "create index chunks_ivf on chunks using ivfflat (embedding vector_cosine_ops) with (lists = 50)"
R = {}
for mode in ("before", "after"):
    c.execute("drop table if exists chunks"); c.execute("create table chunks (id bigint primary key, embedding vector(300))")
    if mode == "before": c.execute(mk); load(0, 50000)
    else: load(0, 50000); c.execute(mk)
    c.execute("analyze chunks"); R[mode] = precall()
    if mode == "before": c.execute("reindex index chunks_ivf"); R["reindex"] = precall()
print("pgvector", ver, R)
s, t = find("Empty table"); o = s["visuals"][0]["options"]
lo, hi = (o[0]["output"].split()[1], o[0]["output"].split()[3]), (o[1]["output"].split()[1], o[1]["output"].split()[3])
print("slide ranges", lo, hi)
check("pgvector 0.6.0: this build inside the slide ranges (k-means samples rows at random, so recall varies by build)",
      ver == "0.6.0" and float(lo[0]) - .03 <= R["before"] <= float(lo[1]) + .03 and float(hi[0]) - .03 <= R["after"] <= float(hi[1]) + .03
      and abs(R["reindex"] - R["after"]) < .05 and "7 builds each" in t)
check("cover and captions: about 0.5 / about 0.9", "about 0.5" in T[0] and "about 0.9" in T[0] and CAP.count("about half") == 4 and R["before"] < .6 and R["after"] > .85)

tw = re.findall(r"Tweet \d \((\d+) chars\):\n(.*?)(?=\n\nTweet |\n\n## )", CAP, re.S)
check("tweets <= 280 and counts match", all(len(b) == int(n) <= 280 for n, b in tw) and len(tw) == 4)
print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

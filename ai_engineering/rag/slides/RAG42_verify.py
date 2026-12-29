"""Re-run every example on the RAG #42 slides (choosing a vector database) and check slide and caption text.

Run: python3 ai_engineering/rag/slides/RAG42_verify.py   (a few minutes; needs root for PostgreSQL)
Installs what it needs: spaCy, en_core_web_lg 3.8.0, faiss-cpu, psycopg, chromadb, PostgreSQL 16, and builds
pgvector 0.8.1 from GitHub (Ubuntu apt ships 0.6.0, which has no iterative scans or halfvec).
Data: RAG34-41 word vectors; queries perm[:200], indexed perm[1000:101000]; tenants default_rng(1) 0-99.
HNSW builds are not fully deterministic, so counts and recall are checked within small tolerances and
timings within a factor of 2.
"""
import importlib, json, os, re, subprocess, sys, time
from pathlib import Path

def ensure(mod, pkg, *extra):
    try: importlib.import_module(mod)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *extra, pkg], check=True)
ensure("spacy", "spacy"); ensure("faiss", "faiss-cpu"); ensure("psycopg", "psycopg[binary]"); ensure("chromadb", "chromadb")
ensure("en_core_web_lg", "https://github.com/explosion/spacy-models/releases/download/en_core_web_lg-3.8.0/en_core_web_lg-3.8.0-py3-none-any.whl", "--no-deps")
import numpy as np, spacy, faiss, psycopg, chromadb

def sh(c): subprocess.run(c, shell=True, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ctl = Path("/usr/share/postgresql/16/extension/vector.control")
if not (ctl.exists() and "0.8.1" in ctl.read_text()):
    sh("apt-get update -q && apt-get install -y -q postgresql-16 postgresql-server-dev-16 build-essential git")
    sh("rm -rf /tmp/pgvector && git clone -q --depth 1 --branch v0.8.1 https://github.com/pgvector/pgvector.git /tmp/pgvector && make -C /tmp/pgvector -s && make -C /tmp/pgvector -s install")
sh("service postgresql start")
sh("""su postgres -c "psql -c \\"ALTER USER postgres PASSWORD 'pg';\\"" """)
subprocess.run("""su postgres -c "psql -c 'CREATE DATABASE rag;'" """, shell=True, capture_output=True)

HERE = Path(__file__).parent
S = json.loads((HERE / "RAG42.json").read_text())["slides"]
CAP = (HERE / "RAG42_captions.md").read_text().replace("\u00a0", " ")
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("[", "").replace("]", "").replace("\u00a0", " ")
T = [plain(json.dumps(s, ensure_ascii=False)) for s in S]
ALL = " ".join(T)
ok = []
def check(n, c): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + n, flush=True)
near2 = lambda shown, got: got / 2 <= shown <= got * 2

# data
nlp = spacy.load("en_core_web_lg"); vec = nlp.vocab.vectors
name = {}
for k, r in vec.key2row.items(): name.setdefault(r, nlp.vocab.strings[k])
A = vec.data; norm = np.linalg.norm(A, axis=1)
rows = np.array([r for r in range(len(A)) if norm[r] > 0 and r in name])
X = (A[rows] / norm[rows][:, None]).astype("float32")
perm = np.random.default_rng(0).permutation(len(X))
q = X[perm[:200]]; xb = X[perm[1000:101000]]; N = len(xb)
ten = np.random.default_rng(1).integers(0, 100, N)
m7 = np.where(ten == 7)[0]
check(f"100,000 rows, tenant 7 owns 979 ({len(m7)})", N == 100000 and len(m7) == 979 and "979 rows" in T[3] and "100,000" in T[4])
sims = q @ xb[m7].T
true = [set(m7[np.argsort(-s)[:10]].tolist()) for s in sims]

# Faiss
faiss.omp_set_num_threads(1)
ix = faiss.IndexHNSWFlat(300, 16, faiss.METRIC_INNER_PRODUCT); ix.hnsw.efConstruction = 64; ix.add(xb)
check("Faiss 1.16.1", faiss.__version__ == "1.16.1" and "Faiss 1.16.1" in T[3])
F = {}
for k in [10, 100, 1000]:
    ix.hnsw.efSearch = max(k, 40); _, I = ix.search(q, k)
    kept = [[int(i) for i in r if ten[i] == 7][:10] for r in I]
    F[k] = (np.mean([len(x) for x in kept]), sum(len(x) == 0 for x in kept), np.mean([len(set(x) & t) / 10 for x, t in zip(kept, true)]))
print("faiss post-filter", F)
check("top 10: 0.11 rows, 179 empty", abs(F[10][0] - 0.11) <= 0.03 and abs(F[10][1] - 179) <= 6 and "0.11 rows on average · 179 of 200" in T[4])
check("top 100: 1.1 rows, 73 empty", round(F[100][0], 1) in (1.0, 1.1, 1.2) and abs(F[100][1] - 73) <= 8 and "1.1 rows · 73 empty" in T[4])
check("top 1,000: 8.6 rows, recall 0.81", abs(F[1000][0] - 8.6) <= 0.15 and abs(F[1000][2] - 0.81) <= 0.02 and "8.6 rows · recall@10 0.81" in T[4])
sel = faiss.IDSelectorBatch(m7.astype("int64"))
D, I = ix.search(q, 10, params=faiss.SearchParametersHNSW(sel=sel, efSearch=200))
kept = [[int(i) for i in r if i >= 0] for r in I]
rs, rr = np.mean([len(k) for k in kept]), np.mean([len(set(k) & t) / 10 for k, t in zip(kept, true)])
print("IDSelector ef200", rs, rr)
check("IDSelector ef_search 200: 9.8 rows, recall 0.59, all tenant 7", abs(rs - 9.8) <= 0.15 and abs(rr - 0.59) <= 0.04
      and all(ten[i] == 7 for k in kept for i in k) and "9.8 rows, but recall@10 0.59" in T[4])
try: ix.remove_ids(np.array([0], dtype="int64")); err = ""
except Exception as e: err = str(e)
check("remove_ids error on IndexHNSWFlat", "remove_ids not implemented for this type of index" in err and "remove_ids not implemented for" in T[8])
fl = faiss.IndexFlatIP(4); fl.add(np.eye(4, dtype="float32"))
check("IndexFlat supports remove_ids (so the slide limits the claim to HNSW)", fl.remove_ids(np.array([0], dtype="int64")) == 1 and "A Faiss HNSW index suits" in T[10])

# Chroma
check("Chroma PersistentClient docstring", "stores data on disk" in chromadb.PersistentClient.__doc__
      and "For production, prefer a server-backed Chroma instance" in " ".join(chromadb.PersistentClient.__doc__.split())
      and "point production to a Chroma server" in T[1])

# pgvector
lit = lambda v: "[" + ",".join(f"{x:.6f}" for x in v) + "]"
c = psycopg.connect("host=localhost dbname=rag user=postgres password=pg", autocommit=True)
c.execute("CREATE EXTENSION IF NOT EXISTS vector"); c.execute("ALTER EXTENSION vector UPDATE")
ver = c.execute("SELECT extversion FROM pg_extension WHERE extname='vector'").fetchone()[0]
check("pgvector 0.8.1", ver == "0.8.1" and "pgvector 0.8.1" in T[3] and "pgvector 0.8.1" in CAP)
c.execute("DROP TABLE IF EXISTS items"); c.execute("CREATE TABLE items (id bigint PRIMARY KEY, tenant_id int, embedding vector(300))")
with c.cursor().copy("COPY items (id, tenant_id, embedding) FROM STDIN") as cp:
    for i in range(N): cp.write_row((i, int(ten[i]), lit(xb[i])))
c.execute("SET maintenance_work_mem='1GB'"); c.execute("SET max_parallel_maintenance_workers=1")
c.execute("CREATE INDEX items_embedding_idx ON items USING hnsw (embedding vector_ip_ops)"); c.execute("VACUUM ANALYZE items")
d = [c.execute(f"SHOW {s}").fetchone()[0] for s in ("hnsw.ef_search", "hnsw.iterative_scan", "hnsw.max_scan_tuples")]
check("defaults ef_search 40, iterative off, max_scan_tuples 20000", d == ["40", "off", "20000"] and "40 candidates" in T[5] and "20,000" in T[5])
SQL = "SELECT id FROM items WHERE tenant_id = 7 ORDER BY embedding <#> %s::vector LIMIT 10"
def run():
    n, r = [], []; t = time.time()
    for v, tr in zip(q, true):
        ids = [x[0] for x in c.execute(SQL, (lit(v),)).fetchall()]; n.append(len(ids)); r.append(len(set(ids) & tr) / 10)
    return np.mean(n), sum(x == 0 for x in n), np.mean(r), (time.time() - t) / len(q) * 1000
P0 = run(); c.execute("SET hnsw.iterative_scan = relaxed_order"); P1 = run(); c.execute("SET hnsw.iterative_scan = off")
print("pgvector default", P0, "relaxed", P1)
check("default: 0.4 rows, 131 empty, ~1.5 ms", abs(P0[0] - 0.4) <= 0.08 and abs(P0[1] - 131) <= 8 and near2(1.5, P0[3])
      and "0.4 rows on average · 131 queries empty" in T[5] and "1.5 ms" in T[5] and "131 of 200" in T[0] and "131 of 200" in CAP)
check("relaxed_order: 10 rows every time, recall 0.91, ~19.8 ms", P1[0] == 10 and P1[1] == 0 and abs(P1[2] - 0.91) <= 0.02
      and near2(19.8, P1[3]) and "10 rows every time · recall@10 0.91" in T[5] and "19.8 ms" in T[5] and "recall@10 of 0.91" in CAP)
tb = c.execute("SELECT pg_table_size('items'), pg_relation_size('items_embedding_idx')").fetchone()
check(f"table 137 MB, index 164 MB ({tb})", abs(tb[0] / 1e6 - 137) <= 2 and abs(tb[1] / 1e6 - 164) <= 4 and "137 MB of rows · 164 MB of HNSW index" in T[7])
sz = c.execute("SELECT pg_column_size(array_fill(0.1::real, ARRAY[1536])::vector), pg_column_size(array_fill(0.1::real, ARRAY[1536])::vector::halfvec)").fetchone()
check("vector(1536) 6,152 bytes, halfvec 3,080", sz == (6152, 3080) and "6,152 bytes" in T[7] and "3,080 bytes" in T[7])
check("1M x 6,152 bytes = about 6.2 GB", round(1e6 * 6152 / 1e9, 1) == 6.2 and "about 6.2 GB" in T[7])
c.execute("DROP TABLE IF EXISTS big"); c.execute("CREATE TABLE big (id int, embedding vector(3072))")
try: c.execute("CREATE INDEX ON big USING hnsw (embedding vector_cosine_ops)"); e3 = ""
except Exception as e: e3 = str(e)
c.execute("CREATE INDEX ON big USING hnsw ((embedding::halfvec(3072)) halfvec_cosine_ops)"); c.execute("DROP TABLE big")
check("3072-dim HNSW error, halfvec index builds", "column cannot have more than 2000 dimensions for hnsw index" in e3
      and "2000 dimensions for hnsw index" in T[6] and "halfvec(3072)" in T[6])
NN = "SELECT id FROM items ORDER BY embedding <#> %s::vector LIMIT 1"
a = c.execute(NN, (lit(xb[123]),)).fetchone()[0]
c.execute("BEGIN"); c.execute("DELETE FROM items WHERE id = 123"); b = c.execute(NN, (lit(xb[123]),)).fetchone()[0]; c.execute("ROLLBACK")
a2 = c.execute(NN, (lit(xb[123]),)).fetchone()[0]
print("delete", a, b, a2)
check("delete: 123 -> next nearest, rollback -> 123", a == 123 and a2 == 123 and b != 123 and f"vector: {b}" in T[8])

# README quotes
rd = Path("/tmp/pgvector/README.md")
if rd.exists():
    R = rd.read_text()
    check("README quotes", "filtering is applied *after* the index is scanned" in R and "Vacuuming can take a while for HNSW indexes. Speed it up by reindexing first." in R
          and "`vector` - up to 2,000 dimensions" in R and "`halfvec` - up to 4,000 dimensions" in R and "slightly out of order by distance" in R)

# captions mechanics
tw = re.findall(r"Tweet \d \((\d+) chars\):\n(.+?)(?=\n\nTweet|\n\n## )", CAP, re.S)
check("tweets <= 280 and counts match", all(len(t.strip()) <= 280 and int(n) == len(t.strip()) for n, t in tw) and len(tw) == 4)
li = CAP.split("## LinkedIn\n\n")[1].split("\n\n## Instagram")[0]
check("LinkedIn: 3 hashtags, <= 1,300 chars, keyword in first 2 lines (<= 200)", len(re.findall(r"#\w+", li)) == 3 and len(li) <= 1300
      and "vector database" in "\n".join(li.splitlines()[:2]) and len("\n".join(li.splitlines()[:2])) <= 200)
print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

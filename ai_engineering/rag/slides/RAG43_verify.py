"""Re-run every example on the RAG #43 slides (pre-filtering) and check slide and caption text.

Run: python3 ai_engineering/rag/slides/RAG43_verify.py   (a few minutes; needs root for PostgreSQL)
Installs what it needs: spaCy, en_core_web_lg 3.8.0, psycopg, PostgreSQL 16, and builds pgvector 0.8.1 from GitHub.
Data: same as RAG #42: RAG34-42 word vectors; queries perm[:200], indexed perm[1000:101000]; tenants default_rng(1) 0-99.
HNSW builds are not fully deterministic, so counts and recall are checked within small tolerances and
timings within a factor of 2.
"""
import os
os.environ["OMP_NUM_THREADS"] = "1"; os.environ["OPENBLAS_NUM_THREADS"] = "1"; os.environ["MKL_NUM_THREADS"] = "1"
import importlib, json, re, subprocess, sys, time
from pathlib import Path

def ensure(mod, pkg, *extra):
    try: importlib.import_module(mod)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *extra, pkg], check=True)
ensure("spacy", "spacy"); ensure("psycopg", "psycopg[binary]")
ensure("en_core_web_lg", "https://github.com/explosion/spacy-models/releases/download/en_core_web_lg-3.8.0/en_core_web_lg-3.8.0-py3-none-any.whl", "--no-deps")
import numpy as np, spacy, psycopg

def sh(c): subprocess.run(c, shell=True, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ctl = Path("/usr/share/postgresql/16/extension/vector.control")
if not (ctl.exists() and "0.8.1" in ctl.read_text()):
    sh("apt-get update -q && apt-get install -y -q postgresql-16 postgresql-server-dev-16 build-essential git")
    sh("rm -rf /tmp/pgvector && git clone -q --depth 1 --branch v0.8.1 https://github.com/pgvector/pgvector.git /tmp/pgvector && make -C /tmp/pgvector -s && make -C /tmp/pgvector -s install")
sh("service postgresql start")
sh("""su postgres -c "psql -c \\"ALTER USER postgres PASSWORD 'pg';\\"" """)
subprocess.run("""su postgres -c "psql -c 'CREATE DATABASE rag;'" """, shell=True, capture_output=True)

HERE = Path(__file__).parent
S = json.loads((HERE / "RAG43.json").read_text())["slides"]
CAP = (HERE / "RAG43_captions.md").read_text().replace("\u00a0", " ")
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("[", "").replace("]", "").replace("\u00a0", " ")
T = [plain(json.dumps(s, ensure_ascii=False)).replace("\\u00a0", " ") for s in S]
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
check(f"100,000 rows, tenant 7 owns 979 ({len(m7)})", N == 100000 and len(m7) == 979 and "979 rows, about 1%" in T[2] and "979 of 100,000" in T[1])
true = [set(m7[np.argsort(-(xb[m7] @ v))[:10]].tolist()) for v in q]

# NumPy pre-filter (slide 7)
t = time.perf_counter(); res = []
for query in q:
    idx = np.flatnonzero(ten == 7)
    scores = xb[idx] @ query
    res.append(idx[np.argsort(-scores)[:10]])
np_ms = (time.perf_counter() - t) / len(q) * 1000
np_rec = np.mean([len(set(r.tolist()) & tr) / 10 for r, tr in zip(res, true)])
print("numpy", np_ms, np_rec)
check("NumPy: ~0.16 ms, recall 1.00, all tenant 7", near2(0.16, np_ms) and np_rec == 1.0 and all(ten[i] == 7 for r in res for i in r)
      and "0.16 ms a query, recall@10 1.00" in T[6] and "np.flatnonzero(tenant == 7)" in T[6])

# pgvector
lit = lambda v: "[" + ",".join(f"{x:.6f}" for x in v) + "]"
c = psycopg.connect("host=localhost dbname=rag user=postgres password=pg", autocommit=True)
c.execute("CREATE EXTENSION IF NOT EXISTS vector"); c.execute("ALTER EXTENSION vector UPDATE")
ver = c.execute("SELECT extversion FROM pg_extension WHERE extname='vector'").fetchone()[0]
pgv = c.execute("SHOW server_version").fetchone()[0]
check(f"pgvector 0.8.1, PostgreSQL 16 ({pgv})", ver == "0.8.1" and pgv.startswith("16") and "pgvector 0.8.1 on PostgreSQL 16" in T[2] and "pgvector 0.8.1" in CAP)
c.execute("DROP TABLE IF EXISTS pitems"); c.execute("DROP TABLE IF EXISTS items")
c.execute("CREATE TABLE items (id bigint PRIMARY KEY, tenant_id int, embedding vector(300))")
with c.cursor().copy("COPY items (id, tenant_id, embedding) FROM STDIN") as cp:
    for i in range(N): cp.write_row((i, int(ten[i]), lit(xb[i])))
c.execute("SET maintenance_work_mem='1GB'"); c.execute("SET max_parallel_maintenance_workers=1")
c.execute("CREATE INDEX items_embedding_idx ON items USING hnsw (embedding vector_ip_ops)")
c.execute("CREATE INDEX items_tenant_idx ON items (tenant_id)")
c.execute("VACUUM ANALYZE items")
check("ef_search default 40", c.execute("SHOW hnsw.ef_search").fetchone()[0] == "40" and "40 candidates" in T[3])

def run(sql, reps=200):
    n, r = [], []; t = time.time()
    for v, tr in zip(q[:reps], true):
        ids = [x[0] for x in c.execute(sql, (lit(v),)).fetchall()]; n.append(len(ids)); r.append(len(set(ids) & tr) / 10)
    return np.mean(n), sum(x == 0 for x in n), np.mean(r), (time.time() - t) / reps * 1000
def plan(sql): return "\n".join(x[0] for x in c.execute("EXPLAIN (COSTS OFF) " + sql.replace("%s::vector", "'" + lit(q[0]) + "'::vector")).fetchall())

S1 = "SELECT id FROM items WHERE tenant_id = 7 ORDER BY embedding <#> %s::vector LIMIT 10"
p1 = plan(S1); P1 = run(S1); print("plain", P1)
check("plain WHERE: plan uses HNSW with Filter", "Index Scan using items_embedding_idx" in p1 and "Filter: (tenant_id = 7)" in p1
      and "Index Scan using items_embedding_idx" in T[3])
check("plain WHERE: 0.42 rows, 131 empty, recall 0.04, ~1.4 ms", abs(P1[0] - 0.42) <= 0.08 and abs(P1[1] - 131) <= 8 and abs(P1[2] - 0.04) <= 0.02
      and near2(1.4, P1[3]) and "0.42 rows on average; 131 of 200" in T[3] and "0.42 rows · recall 0.04" in T[4] and "1.4 ms" in T[4]
      and "131 of 200" in CAP and "0.42 rows on average" in CAP)
S2 = "WITH t AS MATERIALIZED (SELECT id, embedding FROM items WHERE tenant_id = 7) SELECT id FROM t ORDER BY embedding <#> %s::vector LIMIT 10"
p2 = plan(S2); P2 = run(S2); print("cte", P2)
check("CTE plan: bitmap scan on the tenant_id B-tree, then sort", "Bitmap Index Scan on items_tenant_idx" in p2 and "Sort" in p2 and "embedding_idx" not in p2
      and "bitmap scan on the tenant_id B-tree" in T[4] and "MATERIALIZED" in T[4])
check("CTE: 10 rows every time, recall 1.00, ~0.93 ms", P2[0] == 10 and P2[1] == 0 and P2[2] == 1.0 and near2(0.93, P2[3])
      and "10 rows every time · recall 1.00" in T[4] and "0.93 ms" in T[4] and "0.93 ms" in T[0] and "0.93 ms" in CAP and "recall@10 1.00" in CAP)
B = {}
for k in [1, 10, 50, 100]:
    SQ = f"WITH t AS MATERIALIZED (SELECT id, embedding FROM items WHERE tenant_id < {k}) SELECT id FROM t ORDER BY embedding <#> %s::vector LIMIT 10"
    B[k] = run(SQ, 50)[3]
share = {k: np.mean(ten < k) for k in B}
print("bars", B, share)
bars = {r["label"]: r["value"] for r in S[5]["visuals"][0]["rows"]}
check("bar shares 1/10/50/100%", [round(share[k] * 100) for k in B] == [1, 10, 50, 100])
check("bars within 2x: 1.0 / 13.7 / 55.8 / 85.4 ms", near2(bars["1% pass"], B[1]) and near2(bars["10% pass"], B[10]) and near2(bars["50% pass"], B[50])
      and near2(bars["All rows"], B[100]) and B[1] < B[10] < B[50] < B[100])
check("55.8 and 13.7 in captions and cards", "55.8 ms" in T[0] and "55.8 ms" in T[9] and "13.7 ms" in CAP and "55.8 ms" in CAP)
S0 = "SELECT id FROM items ORDER BY embedding <#> %s::vector LIMIT 10"
h = run(S0)[3]; print("unfiltered hnsw", h)
check("unfiltered HNSW ~1.2 ms, faster than the 10% pre-filter", near2(1.2, h) and h < B[10] and "HNSW, no filter: 1.2 ms" in T[5] and "1.2 ms" in CAP)
# partial index
t = time.time(); c.execute("CREATE INDEX items_t7_idx ON items USING hnsw (embedding vector_ip_ops) WHERE (tenant_id = 7)"); bt = time.time() - t
c.execute("ANALYZE items")
pp = plan(S1); PP = run(S1); sz = c.execute("SELECT pg_relation_size('items_t7_idx'), pg_relation_size('items_embedding_idx')").fetchone()
print("partial", PP, bt, sz)
check("partial index chosen: 10 rows every time, recall ~0.985, ~0.29 ms", "items_t7_idx" in pp and PP[0] == 10 and PP[1] == 0 and abs(PP[2] - 0.985) <= 0.012
      and near2(0.29, PP[3]) and "10 rows every time · recall 0.985" in T[7] and "0.29 ms" in T[7] and "0.29 ms" in CAP)
check("partial 1.6 MB, ~0.2 s; full 164 MB", abs(sz[0] / 1e6 - 1.6) <= 0.2 and abs(sz[1] / 1e6 - 164) <= 4 and bt < 1
      and "1.6 MB, built in 0.2 s (full HNSW: 164 MB)" in T[7])
c.execute("DROP INDEX items_t7_idx"); c.execute("ANALYZE items")
# partitions
c.execute("CREATE TABLE pitems (id bigint, tenant_id int, embedding vector(300)) PARTITION BY LIST (tenant_id)")
for t_ in range(100): c.execute(f"CREATE TABLE pitems_{t_} PARTITION OF pitems FOR VALUES IN ({t_})")
c.execute("INSERT INTO pitems SELECT id, tenant_id, embedding FROM items")
c.execute("CREATE INDEX ON pitems USING hnsw (embedding vector_ip_ops)"); c.execute("ANALYZE pitems")
SP = S1.replace("FROM items", "FROM pitems")
ppl = plan(SP); PT = run(SP); print("partition", PT)
check("partition: Seq Scan on pitems_7, no index", "Seq Scan on pitems_7" in ppl and "Index" not in ppl and "Seq Scan on pitems_7" in T[8] and "100 here" in T[8])
check("partition: 10 rows every time, recall 1.00, ~0.34 ms", PT[0] == 10 and PT[1] == 0 and PT[2] == 1.0 and near2(0.34, PT[3])
      and "10 rows every time · recall 1.00" in T[8] and "0.34 ms" in T[8] and "0.34 ms" in CAP)
c.execute("DROP TABLE pitems")

# README quotes
rd = Path("/tmp/pgvector/README.md")
if not rd.exists():
    sh("rm -rf /tmp/pgvector && git clone -q --depth 1 --branch v0.8.1 https://github.com/pgvector/pgvector.git /tmp/pgvector")
R = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", " ".join(rd.read_text().split()))  # drop markdown links
check("README quotes", "Exact indexes work well for conditions that match a low percentage of rows." in R
      and "If filtering by many different values, consider partitioning." in R and "work well for conditions that match a low percentage of rows" in T[5]
      and "If filtering by many different values, consider partitioning." in T[8] and "work well for conditions that match a low percentage of rows" in CAP)

# captions mechanics
tw = re.findall(r"Tweet \d \((\d+) chars\):\n(.+?)(?=\n\nTweet|\n\n## )", CAP, re.S)
check("tweets <= 280 and counts match", len(tw) == 4 and all(len(t.strip()) <= 280 and int(n) == len(t.strip()) for n, t in tw) and "Pre-filtering" in tw[0][1])
li = CAP.split("## LinkedIn\n\n")[1].split("\n\n## Instagram")[0]
first2 = "\n".join(li.splitlines()[:2])
check("LinkedIn: 3 hashtags, <= 1,300 chars, keyword in first 2 lines (<= 200)", len(re.findall(r"#\w+", li)) == 3 and len(li) <= 1300
      and "Pre-filtering" in first2 and len(first2) <= 200)
ig = CAP.split("## Instagram\n\n")[1].split("\n\n## Facebook")[0]
check("Instagram 3-5 hashtags", 3 <= len(re.findall(r"#\w+", ig)) <= 5)
print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

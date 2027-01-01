"""Re-run every example on the RAG #44 slides (post-filtering) and check slide and caption text.

Run: python3 ai_engineering/rag/slides/RAG44_verify.py   (a few minutes; needs root for PostgreSQL)
Installs what it needs: spaCy, en_core_web_lg 3.8.0, psycopg, PostgreSQL 16, and builds pgvector 0.8.1 from GitHub.
Data: same as RAG #42 and #43; queries perm[:200], indexed perm[1000:101000]; tenants default_rng(1) 0-99.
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
S = json.loads((HERE / "RAG44.json").read_text())["slides"]
CAP = (HERE / "RAG44_captions.md").read_text().replace("\u00a0", " ")
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("[", "").replace("]", "").replace("\u00a0", " ")
T = [plain(json.dumps(s, ensure_ascii=False)).replace("\\u00a0", " ") for s in S]
ok = []
def check(n, c): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + n, flush=True)
near2 = lambda shown, got: got / 2 <= shown <= got * 2
near = lambda shown, got, tol: abs(shown - got) <= tol

# data (same as RAG #42 and #43)
nlp = spacy.load("en_core_web_lg"); vec = nlp.vocab.vectors
name = {}
for k, r in vec.key2row.items(): name.setdefault(r, nlp.vocab.strings[k])
A = vec.data; norm = np.linalg.norm(A, axis=1)
rows = np.array([r for r in range(len(A)) if norm[r] > 0 and r in name])
X = (A[rows] / norm[rows][:, None]).astype("float32")
perm = np.random.default_rng(0).permutation(len(X))
q = X[perm[:200]]; xb = X[perm[1000:101000]]; N = len(xb)
ten = np.random.default_rng(1).integers(0, 100, N)
F = {"1": ("tenant_id = 7", ten == 7), "10": ("tenant_id < 10", ten < 10), "50": ("tenant_id < 50", ten < 50),
     "0.1": ("id %% 1000 = 7", np.arange(N) % 1000 == 7)}
cnt = {k: int(m.sum()) for k, (w, m) in F.items()}
print("counts", cnt)
check("filter sizes 979 / 10,076 / 50,019 / 100", cnt == {"1": 979, "10": 10076, "50": 50019, "0.1": 100}
      and "tenant_id = 7 (979 rows, 1%)" in T[2] and "(10,076, 10%)" in T[2] and "(50,019, 50%)" in T[2] and "50,019 rows" in T[8])
truth = {}
for k, (w, m) in F.items():
    idx = np.where(m)[0]; truth[k] = [set(idx[np.argsort(-(xb[idx] @ v))[:10]].tolist()) for v in q]
truth["all"] = [set(np.argsort(-(xb @ v))[:10].tolist()) for v in q]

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
c.execute("LOAD 'vector'")
g = lambda s: c.execute("SHOW " + s).fetchone()[0]
check("defaults: ef_search 40, iterative_scan off, max_scan_tuples 20000", g("hnsw.ef_search") == "40" and g("hnsw.iterative_scan") == "off"
      and g("hnsw.max_scan_tuples") == "20000" and "40 rows by default (hnsw.ef_search)" in T[1] and "20,000 by default" in T[7] and "off by default" in T[7])
try: c.execute("SET hnsw.ef_search = 1001"); over = True
except psycopg.Error: over = False
c.execute("SET hnsw.ef_search = 1000"); c.execute("SET hnsw.ef_search = 40")
check("ef_search max is 1000", not over and "range 1..1000" in T[5] and "up to 1,000" in T[5] and "limit of 1,000" in T[6])

def run(sql, tr):
    n, r = [], []; t = time.time()
    for v, s in zip(q, tr):
        ids = [x[0] for x in c.execute(sql, (lit(v),)).fetchall()]; n.append(len(ids)); r.append(len(set(ids) & s) / 10)
    n = np.array(n)
    return dict(rows=float(n.mean()), empty=int((n == 0).sum()), short=int((n < 10).sum()), recall=float(np.mean(r)), ms=(time.time() - t) / len(q) * 1000)
sql = lambda k: f"SELECT id FROM items WHERE {F[k][0]} ORDER BY embedding <#> %s::vector LIMIT 10"
def at(k, ef=40, it="off"):
    c.execute(f"SET hnsw.ef_search = {ef}"); c.execute(f"SET hnsw.iterative_scan = {it}")
    r = run(sql(k), truth[k]); c.execute("SET hnsw.ef_search = 40"); c.execute("SET hnsw.iterative_scan = off")
    print(k, ef, it, {a: round(b, 3) for a, b in r.items()}, flush=True); return r

p = "\n".join(x[0] for x in c.execute("EXPLAIN (COSTS OFF) " + sql("1").replace("%s::vector", "'" + lit(q[0]) + "'::vector")).fetchall())
check("plan: HNSW index scan, filter applied after", "Index Scan using items_embedding_idx" in p and "Filter: (tenant_id = 7)" in p
      and "Index Scan using items_embedding_idx" in T[3] and "Filter: (tenant_id = 7)" in T[3])
r1 = at("1")
check("1% default: ~0.44 rows, ~128 of 200 empty, recall ~0.045, ~2.1 ms", near(0.44, r1["rows"], 0.1) and near(128, r1["empty"], 12) and near(0.045, r1["recall"], 0.02)
      and near2(2.1, r1["ms"]) and "0.44 on average · 128 of 200 empty" in T[3] and "0.04" in T[3] and "0.44 rows · recall 0.04" in T[5] and "0.44 rows · recall 0.04" in T[7]
      and "0.44 rows on average of the 10" in T[0] and "0.44 rows" in T[4] and "128 of 200" in CAP and "0.44 rows" in CAP)
r10 = at("10"); r50 = at("50")
check("10% default ~3.94 rows; 50% default 10 rows every time", near(3.94, r10["rows"], 0.4) and r50["rows"] == 10 and r50["short"] == 0
      and "3.94 rows" in T[4] and "3.94" in CAP)
check("README rule 40 x 10% = 4 holds (3-5 measured)", 3 <= r10["rows"] <= 5)
r = at("1", 400)
check("1% ef 400: ~3.96 rows, recall ~0.40, ~10.7 ms", near(3.96, r["rows"], 0.5) and near(0.40, r["recall"], 0.05) and near2(10.7, r["ms"]) and "3.96 rows · recall 0.40" in T[5] and "10.7 ms" in T[5])
r = at("1", 1000)
check("1% ef 1000: ~8.62 rows, ~98 short, recall ~0.83, ~24.5 ms", near(8.62, r["rows"], 0.4) and near(98, r["short"], 14) and near(0.83, r["recall"], 0.04) and near2(24.5, r["ms"])
      and "8.62 rows · recall 0.83" in T[5] and "98 of 200" in T[5] and "8.62 rows · 98 of 200 short" in T[6] and "8.62 rows" in CAP and "98 of 200" in CAP)
r = at("10", 100)
check("10% ef 100: ~8.8 rows, ~83 short, ~3.2 ms", near(8.8, r["rows"], 0.4) and near(83, r["short"], 15) and near2(3.2, r["ms"]) and "8.8 rows · 83 of 200 short" in T[6])
r = at("10", 400)
check("10% ef 400: 10 rows every time, recall ~0.94, ~8.7 ms", r["short"] == 0 and near(0.94, r["recall"], 0.02) and near2(8.7, r["ms"]) and "10 rows every time · recall 0.94" in T[6])
ri1 = at("1", 40, "relaxed_order")
check("1% relaxed_order: 10 rows every time, recall ~0.92, ~26.4 ms", ri1["short"] == 0 and near(0.92, ri1["recall"], 0.03) and near2(26.4, ri1["ms"])
      and "10 rows every time · recall 0.92" in T[7] and "26.4 ms" in T[7] and "recall@10 0.92" in CAP and "26.4 ms" in CAP)
r = at("10", 40, "relaxed_order")
check("10% relaxed_order: 10 rows every time, recall ~0.85, ~3.9 ms", r["short"] == 0 and near(0.85, r["recall"], 0.03) and near2(3.9, r["ms"]) and "10 rows every time · recall 0.85" in T[7])
r = at("0.1", 40, "relaxed_order")
check("0.1% relaxed_order: recall ~0.73, ~73 ms", near(0.73, r["recall"], 0.06) and near2(73, r["ms"]) and "recall fell to 0.73, in 73 ms" in T[7])
check("50% defaults: recall ~0.84, ~1.7 ms", near(0.84, r50["recall"], 0.03) and near2(1.7, r50["ms"]) and "10 rows every time · recall 0.84" in T[8]
      and "50% here: 1.7 ms" in T[9] and "1.7 ms" in CAP and "recall 0.84" in CAP)
c.execute("SET hnsw.ef_search = 100"); r = run(sql("50"), truth["50"]); c.execute("SET hnsw.ef_search = 40")
check("50% ef 100: recall ~0.92, ~2.8 ms", near(0.92, r["recall"], 0.02) and near2(2.8, r["ms"]) and "recall to 0.92 at 2.8 ms" in T[8])
ru = run("SELECT id FROM items ORDER BY embedding <#> %s::vector LIMIT 10", truth["all"]); print("nofilter", ru)
check("no filter: recall ~0.86, ~1.6 ms", near(0.86, ru["recall"], 0.03) and near2(1.6, ru["ms"]) and "recall 0.86" in T[8] and "1.6 ms" in T[8])
cte = lambda k: f"WITH t AS MATERIALIZED (SELECT id, embedding FROM items WHERE {F[k][0]}) SELECT id FROM t ORDER BY embedding <#> %s::vector LIMIT 10"
c50 = run(cte("50"), truth["50"]); c1 = run(cte("1"), truth["1"]); print("cte", c50, c1)
check("pre-filter at 50%: recall 1.00, over 20x slower than post-filter", c50["recall"] == 1.0 and c50["ms"] > 20 * r50["ms"] and "over 20× slower" in T[8] and "recall 1.00" in T[8])
check("1%: iterative scan over 10x the pre-filter time", ri1["ms"] > 10 * c1["ms"] and c1["recall"] == 1.0 and "over 10×" in T[9])

# README quotes
rd = Path("/tmp/pgvector/README.md")
if not rd.exists():
    sh("rm -rf /tmp/pgvector && git clone -q --depth 1 --branch v0.8.1 https://github.com/pgvector/pgvector.git /tmp/pgvector")
R = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", " ".join(rd.read_text().split())).replace("*", "")
check("README quotes", "With approximate indexes, filtering is applied after the index is scanned." in R
      and "only 4 rows will match on average" in R and "Starting with 0.8.0, you can enable iterative index scans" in R
      and "Specify the max number of tuples to visit (20,000 by default)" in R and "Relaxed allows results to be slightly out of order by distance, but provides better recall" in R and "With relaxed ordering, you can use a materialized CTE to get strict ordering" in R and "re-sort them in a materialized CTE" in T[7]
      and "filtering is applied after the index is scanned." in T[1] and "only 4 rows will match on average." in T[4] and "only 4 rows will match on average" in CAP)

# captions mechanics
tw = re.findall(r"Tweet \d \((\d+) chars\):\n(.+?)(?=\n\nTweet|\n\n## )", CAP, re.S)
check("tweets <= 280 and counts match", len(tw) == 4 and all(len(t.strip()) <= 280 and int(n) == len(t.strip()) for n, t in tw) and "Post-filtering" in tw[0][1])
li = CAP.split("## LinkedIn\n\n")[1].split("\n\n## Instagram")[0]
first2 = "\n".join(li.splitlines()[:2])
check("LinkedIn: 3 hashtags, <= 1,300 chars, keyword in first 2 lines (<= 200)", len(re.findall(r"#\w+", li)) == 3 and len(li) <= 1300
      and "Post-filtering" in first2 and len(first2) <= 200)
ig = CAP.split("## Instagram\n\n")[1].split("\n\n## Facebook")[0]
check("Instagram 3-5 hashtags", 3 <= len(re.findall(r"#\w+", ig)) <= 5)
print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

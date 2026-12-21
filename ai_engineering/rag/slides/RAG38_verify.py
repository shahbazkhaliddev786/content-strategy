"""Re-run every example on the RAG #38 slides (LSH) and check the slide and caption text.

Run: python3 ai_engineering/rag/slides/RAG38_verify.py   (about 2 minutes)
Same data and split as RAG34-37: 342,918 L2-normalized word vectors from spaCy en_core_web_lg, 1,000 held out as
queries (numpy default_rng(0)), 341,918 indexed. Hash planes: default_rng(0), 16 tables of 12 random hyperplanes.
"""
import importlib, json, math, re, subprocess, sys
from collections import defaultdict
from pathlib import Path

def ensure(mod, pkg, *extra):
    try: importlib.import_module(mod)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *extra, pkg], check=True)
ensure("spacy", "spacy"); ensure("faiss", "faiss-cpu"); ensure("datasketch", "datasketch")
ensure("en_core_web_lg", "https://github.com/explosion/spacy-models/releases/download/en_core_web_lg-3.8.0/en_core_web_lg-3.8.0-py3-none-any.whl", "--no-deps")
import numpy as np, spacy, faiss
from datasketch import MinHash, MinHashLSH

HERE = Path(__file__).parent
S = json.loads((HERE / "RAG38.json").read_text())["slides"]
CAP = (HERE / "RAG38_captions.md").read_text().replace("\u00a0", " ")
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("[", "").replace("]", "").replace("\u00a0", " ").replace("`", "")
def find(p):
    s = next(s for s in S if plain(s.get("title", "")).startswith(p))
    return s, plain(json.dumps(s, ensure_ascii=False)).replace('\\"', '"')
ok = []
def check(n, c): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + n, flush=True)

nlp = spacy.load("en_core_web_lg"); vec = nlp.vocab.vectors
name = {}
for k, r in vec.key2row.items(): name.setdefault(r, nlp.vocab.strings[k])
A = vec.data; norm = np.linalg.norm(A, axis=1)
rows = np.array([r for r in range(len(A)) if norm[r] > 0 and r in name])
X = (A[rows] / norm[rows][:, None]).astype("float32"); W = [name[r] for r in rows]
perm = np.random.default_rng(0).permutation(len(X)); Bi = perm[1000:]
Q, xb = X[perm[:1000]], X[Bi]; N = len(xb); at = {W[i]: j for j, i in enumerate(Bi)}
exact = faiss.IndexFlatIP(300); exact.add(xb); sim, true = exact.search(Q, 10)
rec = lambda g: np.mean([len(set(x) & set(y)) / 10 for x, y in zip(g, true)])

rng = np.random.default_rng(0); w = 1 << np.arange(12); T = []
for _ in range(16):
    H = rng.standard_normal((12, 300)).astype("float32"); c = (xb @ H.T > 0) @ w
    o = np.argsort(c, kind="stable"); T.append((H, c, o, np.searchsorted(c[o], np.arange(4097))))
def run(probes, Ls):
    cand = [set() for _ in Q]; out = {}
    for l, (H, c, o, st) in enumerate(T, 1):
        P = Q @ H.T; qc = (P > 0) @ w
        for i in range(1000):
            for b in [qc[i]] + [qc[i] ^ (1 << b) for b in np.argsort(abs(P[i]))[:probes]]:
                cand[i].update(o[st[b]:st[b + 1]].tolist())
        if l in Ls: out[l] = (rec(cand), np.mean([len(x) for x in cand]))
    return out, cand
base, cand = run(0, (1, 4, 8, 16)); probe, _ = run(4, (4,)); print(base, probe)

s, t = find("Sides"); check("12 bits = 4,096 buckets", 2 ** 12 == 4096 and "4,096" in t)

s, t = find("One bit off"); o = s["visuals"][0]["options"]
bits = lambda x, H: "".join("1" if v > 0 else "0" for v in H @ xb[at[x]])
cs = [bits(x["setting"], T[0][0]) for x in o]; diff = lambda a, b: sum(x != y for x, y in zip(a, b))
check("codes in table 1 and bits off (1, 6)", cs == [x["output"] for x in o] and [diff(cs[0], c) for c in cs[1:]] == [1, 6] and o[1]["tag"].startswith("1 ") and o[2]["tag"].startswith("6 "))
mt = xb[at["Monday"]] @ xb[at["Tuesday"]]; both = sum(c[at["Monday"]] == c[at["Tuesday"]] for _, c, _, _ in T)
check("Monday/Tuesday cosine 0.90, same bucket in 2 of 16", f"{mt:.2f}" == "0.90" and both == 2 and "0.90" in t and "in 2 of them" in t)

s, t = find("All 12 bits"); rw = s["visuals"][0]["rows"]; p = lambda c: (1 - math.acos(c) / math.pi) ** 12
check("same-code chance 28% / 16% / 6% / 0.8%", [r["text"] for r in rw] == [f"{p(.95):.0%}", f"{p(.9):.0%}", f"{p(.8):.0%}", f"{p(.5):.1%}"])
R = np.random.default_rng(1).standard_normal((400000, 2)); th = math.acos(.8)
same = np.mean((R[:, 0] > 0) == (R @ [math.cos(th), math.sin(th)] > 0))
check(f"1 - angle/180 matches simulation at 0.8 ({same:.3f})", abs(same - (1 - th / math.pi)) < .004)

s, t = find("More tables"); rw = s["visuals"][0]["rows"]
check("recall by tables", [r["text"] for r in rw] == [f"{base[l][0]:.2f}" for l in (1, 4, 8, 16)])
check("341,918 vectors, 5.5 million IDs", N == 341918 and "341,918" in t and f"{16 * N / 1e6:.1f}" == "5.5" and "5.5 million" in t)

s, t = find("Close pairs"); rw = s["visuals"][0]["rows"]
hit = np.array([[int(j) in cand[i] for j in true[i]] for i in range(1000)])
band = [hit[(sim >= a) & (sim < b)].mean() for a, b in ((.9, 2), (.8, .9), (.7, .8), (.6, .7), (.5, .6), (-1, .5))]
print("bands", band); check("share found by similarity band", [r["text"] for r in rw] == [f"{b:.0%}" for b in band])
check("58% of true neighbors below 0.6", f"{(sim < .6).mean():.0%}" == "58%" and "58%" in t)

s, t = find("Probe"); o = s["visuals"][0]["options"]; f = lambda x: f"{x[0]:.2f} · {x[1]:,.0f}"
r10 = lambda x: f"{x[0]:.2f} · {int(round(x[1], -1)):,}"
check("multi-probe 4 tables x 5 vs 16 tables", [x["output"] for x in o] == [r10(base[16]), r10(probe[4])])

s, t = find("Similar work"); o = s["visuals"][0]["options"]
iv = faiss.index_factory(300, "IVF1024,Flat", faiss.METRIC_INNER_PRODUCT); iv.train(xb[:100_000]); iv.add(xb); iv.nprobe = 8
st = faiss.cvar.indexIVF_stats; st.reset(); _, g = iv.search(Q, 10); nd = st.ndis / 1000 + 1024; print("ivf", rec(g), nd)
check("LSH 0.27 vs IVF 0.79 at 4,487", o[0]["output"] == r10(base[16]) and o[1]["output"] == f"{rec(g):.2f} · {nd:,.0f}")

s, t = find("Faiss LSH"); ix = faiss.IndexLSH(300, 256); check("IndexLSH needs no train()", ix.is_trained); ix.add(xb)
D, I = ix.search(Q, 100); codes = faiss.vector_to_array(ix.codes).reshape(N, -1); qc = ix.sa_encode(Q[:20])
bf = [np.sort(np.unpackbits(codes ^ q, axis=1).sum(1))[:100] for q in qc]
check("IndexLSH is a flat Hamming scan", isinstance(ix, faiss.IndexFlatCodes) and np.array_equal(np.array(bf), D[:20]))
rs = [a[np.argsort(-(xb[a] @ Q[i]))[:10]] for i, a in enumerate(I)]
check("32 bytes, recall 0.38, re-scored 0.69", ix.code_size == 32 and f"{rec(I[:, :10]):.2f}" == "0.38" and f"{rec(rs):.2f}" == "0.69" and all(x in t for x in ("32 bytes", "0.38", "0.69")))

s, t = find("Dedupe")
v1 = "To rotate an API key, open Settings, choose API keys, and click Rotate. The old key keeps working for 24 hours, so update your services before it expires."
v2 = v1.replace("24 hours", "48 hours")
sso = "To set up single sign-on, open Settings, choose Security, and paste the metadata URL from your identity provider."
pc = lambda x: {x[i:i + 5] for i in range(len(x) - 4)}
def minhash(x):
    m = MinHash(num_perm=128)
    for q in pc(x): m.update(q.encode())
    return m
env = dict(MinHashLSH=MinHashLSH, minhash=minhash, v1=v1, v2=v2, sso=sso)
code = re.sub(r"\{\{(.+?)\}\}", r"\1", s["visuals"][0]["code"]); exec(code, env)
check("MinHash LSH returns ['v1'], 92% shared pieces", str(env["lsh"].query(minhash(v2))) == "['v1']" and "['v1']" in code and f"{len(pc(v1) & pc(v2)) / len(pc(v1) | pc(v2)):.0%}" == "92%" and "92%" in t)

s, t = find("Hash tables"); code = re.sub(r"\{\{(.+?)\}\}", r"\1", s["visuals"][0]["code"])
build, query = code.split("\n\n"); env = dict(np=np, defaultdict=defaultdict, xb=xb); exec(build, env); g = []
for q in Q[:300]: env["q"] = q; exec(query, env); g.append(env["top"])
r = np.mean([len(set(x) & set(y)) / 10 for x, y in zip(g, true)])
check(f"NumPy code runs, recall in line with the slides ({r:.2f})", abs(r - base[16][0]) < .05)

h = find("LSH")[1]
check("cover and captions: 96%, 16%", all(x in h and x in CAP for x in ("96%", "16%", "0.9", "0.5 and 0.6")) and f"{band[0]:.0%}" == "96%" and f"{band[4]:.0%}" == "16%")
check("captions: 0.27, 0.79, 4,610, 4,487, 2 of 16", all(x in CAP for x in ("0.27", "0.79", "4,610", "4,487", "2 of 16", "341,918")))
tw = re.findall(r"Tweet \d \((\d+) chars\):\n(.*?)(?=\n\nTweet |\n\n## )", CAP, re.S)
check("tweets <= 280 and counts match", all(len(b) == int(n) <= 280 for n, b in tw) and len(tw) == 4)
li = CAP.split("## LinkedIn\n\n")[1].split("\n\n## ")[0]
check("LinkedIn: 3 hashtags, <= 1,300 chars, first line <= 200 with LSH", len(re.findall(r"#\w+", li)) == 3 and len(li) <= 1300 and "LSH" in li.split("\n")[0] and len(li.split("\n")[0]) <= 200)
print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

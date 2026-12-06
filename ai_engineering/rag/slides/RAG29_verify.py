"""Re-run every example on the RAG #29 slides (choosing embeddings) and check the slide and caption text against it.

Run: python3 ai_engineering/rag/slides/RAG29_verify.py
Installs what it needs on first run: spaCy, en_core_web_md and en_core_web_lg 3.8.0 (spaCy models release on GitHub),
rank_bm25, and the sentence-transformers 6.3.0 and mteb wheels without dependencies (their source is read, no model is loaded).
Retrievers (stand-ins; Hugging Face is not reachable from the sandbox, so no MTEB-listed model runs):
BM25Okapi on lowercase alphanumeric tokens, and the normalized mean of spaCy word vectors (stop words and punctuation dropped), ranked by cosine.
"""
import importlib, importlib.metadata as im, json, re, subprocess, sys
from pathlib import Path
REL = "https://github.com/explosion/spacy-models/releases/download/"
def pip(*a): subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *a], check=True)
def ensure(mod, *a):
    try: importlib.import_module(mod)
    except ImportError: pip(*a)
ensure("spacy", "spacy"); ensure("rank_bm25", "rank_bm25")
ensure("en_core_web_md", REL + "en_core_web_md-3.8.0/en_core_web_md-3.8.0-py3-none-any.whl")
ensure("en_core_web_lg", REL + "en_core_web_lg-3.8.0/en_core_web_lg-3.8.0-py3-none-any.whl")
for pkg, spec in [("sentence-transformers", "sentence-transformers==6.3.0"), ("mteb", "mteb==2.27.37")]:
    try: im.version(pkg)
    except im.PackageNotFoundError: pip("--no-deps", spec)
import numpy as np, spacy
from rank_bm25 import BM25Okapi

HERE = Path(__file__).parent
POST = json.loads((HERE / "RAG29.json").read_text())
CAP = (HERE / "RAG29_captions.md").read_text()
S = POST["slides"]
slide = lambda p: next(s for s in S if s.get("title", "").startswith(p))
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("!!", "")
alltext = lambda sl: plain(json.dumps(sl, ensure_ascii=False))
ok = []
def check(name, cond):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name)

DOCS = {
 "sso": "Single sign-on (SSO): connect Okta or Azure AD with SAML 2.0 from Admin > Security. Members then log in through your identity provider.",
 "scim": "SCIM provisioning creates and deactivates member accounts automatically when people join or leave in your identity provider.",
 "seats": "Seats: each active member uses one paid seat. Deactivated members free their seat on the next invoice.",
 "refund": "Refunds: annual plans can be refunded within 30 days of purchase. Monthly plans are not refunded for partial months.",
 "export": "Data export: an owner can download every workspace's projects and files as a ZIP archive from Settings > Export.",
 "audit": "Audit log: Enterprise plans keep a record of every sign-in, permission change and file deletion for 400 days.",
 "guests": "Guests can view and comment on shared projects but cannot create projects. Guests do not use a paid seat.",
 "api": "API keys: create a personal token under Profile > Developer. Tokens expire after 90 days and can be revoked at any time.",
 "ratelimit": "Rate limits: the REST API allows 600 requests per minute per token and returns HTTP 429 when you exceed it.",
 "retention": "Trash: deleted files stay in Trash for 30 days, then they are purged permanently and cannot be restored.",
 "2fa": "Two-factor authentication (2FA): require an authenticator app code at login for every member from Admin > Security.",
 "invoice": "Invoices are emailed to the billing contact on the first day of each month and list every seat on the plan.",
 "region": "Data residency: choose the EU or US region when you create a workspace. The region cannot be changed later.",
 "webhooks": "Webhooks send a POST request to your URL when a project, task or comment is created, updated or deleted.",
 "offboard": "Transferring ownership: before you remove the workspace owner, an admin must assign the owner role to another member.",
 "storage": "Storage: Free workspaces get 5 GB. Business and Enterprise workspaces get 1 TB per workspace.",
}
# (query, relevant doc, type) type: "terms" = uses the docs' product terms; "plain" = everyday wording
QUERIES = [
 ("set up SAML SSO with Okta", "sso", "terms"),
 ("SCIM provisioning deactivate accounts", "scim", "terms"),
 ("audit log retention Enterprise", "audit", "terms"),
 ("API rate limit 429", "ratelimit", "terms"),
 ("webhooks POST on task update", "webhooks", "terms"),
 ("require 2FA authenticator app", "2fa", "terms"),
 ("data residency EU region", "region", "terms"),
 ("export workspace as ZIP", "export", "terms"),
 ("personal API token expiry", "api", "terms"),
 ("refund annual plan", "refund", "terms"),
 ("can I get my money back if I paid for a year?", "refund", "plain"),
 ("someone left the company, how do their logins get shut off on their own?", "scim", "plain"),
 ("our boss is leaving, who takes over the account?", "offboard", "plain"),
 ("I deleted a file by mistake last week, can I get it back?", "retention", "plain"),
 ("do outside clients we invite cost us anything?", "guests", "plain"),
 ("my script keeps getting blocked for sending too many calls", "ratelimit", "plain"),
 ("how much space do we get for uploads?", "storage", "plain"),
 ("can we move our data to Europe after signing up?", "region", "plain"),
 ("who can see what people changed and when?", "audit", "plain"),
 ("how do I get a copy of everything we stored?", "export", "plain"),
]
tok = lambda t: re.findall(r"[a-z0-9]+", t.lower())
ids = list(DOCS); texts = [DOCS[i] for i in ids]
def bm25_rank(q):
    bm = BM25Okapi([tok(t) for t in texts]); s = bm.get_scores(tok(q))
    return [ids[i] for i in np.argsort(-s, kind="stable")]
def vec_ranker(name):
    nlp = spacy.load(name)
    def emb(t):
        v = [x.vector for x in nlp(t) if x.has_vector and not x.is_punct and not x.is_stop]
        v = np.mean(v, axis=0); return v / np.linalg.norm(v)
    D = np.stack([emb(t) for t in texts])
    return lambda q: [ids[i] for i in np.argsort(-(D @ emb(q)), kind="stable")]

def vec_ranker(name):
    nlp = spacy.load(name)
    def emb(t):
        v = [x.vector for x in nlp(t) if x.has_vector and not x.is_punct and not x.is_stop]
        v = np.mean(v, axis=0); return v / np.linalg.norm(v)
    D = np.stack([emb(t) for t in texts])
    return nlp, (lambda q: [ids[i] for i in np.argsort(-(D @ emb(q)), kind="stable")])
MDN, MD = vec_ranker("en_core_web_md"); LGN, LG = vec_ranker("en_core_web_lg")
R = {"BM25": bm25_rank, "md": MD, "lg": LG}
RANKS = {k: [r(q).index(rel) + 1 for q, rel, _ in QUERIES] for k, r in R.items()}
def top(k, name, ty="all"):
    return sum(p <= k for p, (_, _, t) in zip(RANKS[name], QUERIES) if ty in ("all", t))
mrr = lambda name: round(sum(1 / p if p <= 10 else 0 for p in RANKS[name]) / len(QUERIES), 3)

check("versions: md/lg 3.8.0", im.version("en_core_web_md") == "3.8.0" and im.version("en_core_web_lg") == "3.8.0")
check("16 docs, 20 queries, 10 terms + 10 plain", len(DOCS) == 16 and len(QUERIES) == 20
      and sum(t == "terms" for *_, t in QUERIES) == 10)
nv = lambda n: n.vocab.vectors.shape[0]
check(f"vector counts md {nv(MDN)}, lg {nv(LGN)}", nv(MDN) == 20000 and round(nv(LGN) / 1000) == 343)

cover = S[0]
check("cover title", cover["title"] == "[Choosing] / embeddings")
check("cover: tie at 10 of 10 on doc-worded queries", all(top(1, m, "terms") == 10 for m in R) and "10 of 10" in cover["hook"])

sl = slide("Three dicts")
check("three dicts slide: 16 docs, 20 questions, q12 is the SCIM query",
      "16 help-center docs" in sl["text"] and "20 labeled" in sl["text"]
      and QUERIES[11][1] == "scim" and QUERIES[11][0].startswith("someone left the company, how do their logins get shut off")
      and DOCS["scim"].startswith("SCIM provisioning creates and deactivates member accounts")
      and QUERIES[1][0] == "SCIM provisioning deactivate accounts")

sl = slide("20 queries")
t = alltext(sl)
for name, lab in [("BM25", "BM25"), ("md", "spaCy md"), ("lg", "spaCy lg")]:
    s = f"Top 1: {top(1, name)} · Top 3: {top(3, name)} · MRR {mrr(name):.3f}"
    check(f"{lab}: {s}", s in t)

sl = slide("Doc words"); t = alltext(sl)
s1 = f"BM25 {top(1,'BM25','terms')} · md {top(1,'md','terms')} · lg {top(1,'lg','terms')}"
s2 = f"BM25 {top(1,'BM25','plain')} · md {top(1,'md','plain')} · lg {top(1,'lg','plain')}"
check(f"doc terms {s1}", s1 in t); check(f"everyday {s2}", s2 in t)
check("SCIM plain query: BM25 9th, md and lg 1st", RANKS["BM25"][11] == 9 and RANKS["md"][11] == 1 and RANKS["lg"][11] == 1 and "9th in BM25" in t)

sl = slide("The [cut-off]"); rows = sl["visuals"][0]["rows"]
check("bars: md@1 15, lg@1 14, md@3 15, lg@3 18",
      [r["value"] for r in rows] == [top(1,"md"), top(1,"lg"), top(3,"md"), top(3,"lg")] == [15, 14, 15, 18])

check("cut-off slide: 1 apart at top 1, lg +3 at top 3", "one question apart" in sl["text"] and "leads by three" in sl["text"]
      and top(1,"md") - top(1,"lg") == 1 and top(3,"lg") - top(3,"md") == 3)
check("cover: everyday 2, 5 and 4", [top(1,m,"plain") for m in ("BM25","md","lg")] == [2,5,4] and "2, 5 and 4" in cover["hook"])

sl = slide("One query"); t = alltext(sl)
flips = sum((a == 1) != (b == 1) for a, b in zip(RANKS["md"], RANKS["lg"]))
check(f"md vs lg disagree at top 1 on {flips} of 20", f"disagree on {flips} of the 20" in t and flips == 5)
md_only = sum(a == 1 and b != 1 for a, b in zip(RANKS["md"], RANKS["lg"]))
check(f"flips split md {md_only}, lg {flips - md_only}", md_only == 3 and flips - md_only == 2 and "md won 3 of the flips, lg 2" in t)
check("one question = 5 points", 100 / len(QUERIES) == 5)

# MTEB library facts
import importlib.util as iu; MT = Path(iu.find_spec("mteb").submodule_search_locations[0])
eng = [p.read_text() for p in (MT / "tasks/retrieval/eng").glob("*.py")]
ms = [m for s in eng for m in re.findall(r'main_score="([^"]+)"', s)]
n10 = ms.count("ndcg_at_10")
check(f"mteb {im.version('mteb')}: {n10} of {len(ms)} English retrieval tasks score nDCG@10 (most)", n10 / len(ms) > 0.5)
meta = (MT / "models/model_meta.py").read_text()
check("zero_shot_percentage code as on slide", "def zero_shot_percentage" in meta
      and "overlap = training_datasets & benchmark_datasets" in meta
      and "perc_overlap = 100 * (len(overlap) / len(benchmark_datasets))" in meta
      and "return int(100 - perc_overlap)" in meta
      and "if (training_datasets is None) or (not tasks):\n            return None" in meta)

# Sentence Transformers evaluator
src = next(Path(iu.find_spec("sentence_transformers").submodule_search_locations[0]).rglob("information_retrieval.py")).read_text()
check("ST 6.3.0 InformationRetrievalEvaluator args", im.version("sentence-transformers") == "6.3.0"
      and all(a in src for a in ["queries: dict[str, SingleInput]", "corpus: dict[str, SingleInput]",
      "relevant_docs: dict[str, set[str]]", "precision_recall_at_k: list[int]", "mrr_at_k", "ndcg_at_k", "map_at_k", "accuracy_at_k"]))

# Captions
check("caption: plain split 2/5/4", "BM25 on 2, spaCy md on 5, spaCy lg on 4" in CAP and "BM25 2, md 5, lg 4" in CAP)
check("caption: 15 to 14 and 18 to 15", "(15 to 14)" in CAP and "(18 to 15)" in CAP and "15 vs 14" in CAP and "18 vs 15" in CAP)
check("caption: 16 docs, 5 flips", "16 help-center docs" in CAP and "on 5 questions" in CAP and "on 5 of them" in CAP)
tw = re.findall(r"Tweet \d+ \((\d+) chars\):\n(.*?)(?=\n\nTweet |\n\n## )", CAP, re.S)
check(f"{len(tw)} tweets, each <= 280 and count matches", 3 <= len(tw) <= 5 and all(len(b) == int(n) <= 280 for n, b in tw))
li = CAP.split("## LinkedIn\n\n")[1].split("\n\n## ")[0]
check(f"LinkedIn {len(li)} chars <= 1300, 3 hashtags", len(li) <= 1300 and re.findall(r"#\w+", li) == ["#AIEngineering", "#RAG", "#Embeddings"])
first2 = "\n".join(li.split("\n")[:2])
check(f"first 2 lines {len(first2)} <= 200 with keyword", len(first2) <= 200 and "Choosing embeddings" in first2)

print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

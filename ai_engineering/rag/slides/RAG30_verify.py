"""Re-run every example on the RAG #30 slides (fine-tuning embeddings) and check the slide and caption text against it.

Run: python3 ai_engineering/rag/slides/RAG30_verify.py
Installs what it needs on first run: spaCy and en_core_web_lg 3.8.0 (spaCy models release on GitHub), and the
sentence-transformers 6.3.0 wheel without dependencies (its source is read, no model is loaded).
Stand-in (Hugging Face is not reachable from the sandbox): the base model is the normalized mean of spaCy lg word
vectors (stop words and punctuation dropped); the tuned model adds a 300x300 linear layer W (starts as identity),
trained with triplet loss max(||Wa-Wp|| - ||Wa-Wn|| + 0.5, 0), a random wrong doc as the negative, 200 passes,
plain SGD (lr 0.05), seed 0. Docs and questions are both passed through W; ranking is by Euclidean distance
(with W = identity this is the same order as cosine).
"""
import importlib, importlib.metadata as im, json, re, subprocess, sys, zipfile, glob, tempfile, os
from pathlib import Path
REL = "https://github.com/explosion/spacy-models/releases/download/"
def pip(*a): subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *a], check=True)
def ensure(mod, *a):
    try: importlib.import_module(mod)
    except ImportError: pip(*a)
ensure("spacy", "spacy")
ensure("en_core_web_lg", REL + "en_core_web_lg-3.8.0/en_core_web_lg-3.8.0-py3-none-any.whl")
import numpy as np, spacy

HERE = Path(__file__).parent
POST = json.loads((HERE / "RAG30.json").read_text())
CAP = (HERE / "RAG30_captions.md").read_text()
S = POST["slides"]
slide = lambda p: next(s for s in S if s.get("title", "").startswith(p))
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("!!", "")
alltext = lambda sl: plain(json.dumps(sl, ensure_ascii=False))
ok = []
def check(name, cond):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name)

nlp = spacy.load("en_core_web_lg")
DOCS = {
 "kestrel": "Kestrel: run kestrel undo with the release ID to revert a release. Kestrel keeps the last 20 releases per service.",
 "tern": "Tern flags: switch a flag on per tenant from the Tern console. Changes reach every pod within 30 seconds.",
 "heron": "Heron holds nightly snapshots of the orders and payments tables. Query them with HQL in the Heron workbench.",
 "plover": "Plover pages the primary on the rota after 5 minutes without an ack, then escalates to the secondary.",
 "wren": "Wren: upload receipts within 30 days. Wren claims go to your cost-centre lead for approval.",
 "osprey": "Osprey issues short-lived mTLS certs for service-to-service traffic. Certs rotate every 24 hours.",
 "finch": "Finch: reserve a desk or a room up to two weeks ahead. Finch releases unclaimed bookings at 10:00.",
 "gannet": "Gannet stores build artifacts for 90 days. Pin an artifact in Gannet to keep it longer.",
 "lark": "Lark: request leave at least 5 working days ahead. Your manager approves it in Lark.",
 "petrel": "Petrel is the secrets store. Read a secret with petrel get and its path; access is granted per team.",
 "curlew": "Curlew tickets cover hardware, access and VPN problems. P1 tickets get a reply within an hour.",
 "auk": "Auk indexes service logs for 14 days. Search by trace ID in the Auk UI.",
}
Q = [
 ("undo yesterday's deploy that broke checkout", "kestrel", "train"),
 ("go back to the previous version of my service", "kestrel", "train"),
 ("the new build is broken, how do I put the old one back?", "kestrel", "test"),
 ("roll back a bad deploy", "kestrel", "test"),
 ("turn on the new checkout for one customer only", "tern", "train"),
 ("hide an unfinished feature from users", "tern", "train"),
 ("enable a beta feature for a single client", "tern", "test"),
 ("how fast does a feature toggle take effect?", "tern", "test"),
 ("where can I run SQL on last night's sales data?", "heron", "train"),
 ("analytics database for order history", "heron", "train"),
 ("which warehouse has yesterday's payment records?", "heron", "test"),
 ("report on revenue from a copy of production data", "heron", "test"),
 ("who gets woken up when the site goes down at night?", "plover", "train"),
 ("what happens if the on-call engineer misses an alert?", "plover", "train"),
 ("how long before an alarm goes to the backup person?", "plover", "test"),
 ("phone alert when production breaks", "plover", "test"),
 ("how do I get reimbursed for a taxi?", "wren", "train"),
 ("claim back money I spent on a client dinner", "wren", "train"),
 ("where do I send the bill for my hotel stay?", "wren", "test"),
 ("pay me back for a conference ticket", "wren", "test"),
 ("encrypt traffic between our microservices", "osprey", "train"),
 ("how often do internal TLS certificates expire?", "osprey", "train"),
 ("service to service authentication with certificates", "osprey", "test"),
 ("secure connections inside the cluster", "osprey", "test"),
 ("book a meeting room for Thursday", "finch", "train"),
 ("reserve a seat in the office", "finch", "train"),
 ("I need a quiet space for an interview next week", "finch", "test"),
 ("why did I lose the room I booked this morning?", "finch", "test"),
 ("where are old build outputs kept?", "gannet", "train"),
 ("download the compiled binary from last month", "gannet", "train"),
 ("how long do we keep CI build files?", "gannet", "test"),
 ("keep a release package from being deleted", "gannet", "test"),
 ("how do I take a week off?", "lark", "train"),
 ("ask for vacation days", "lark", "train"),
 ("holiday request in December", "lark", "test"),
 ("how much notice do I give before time off?", "lark", "test"),
 ("where's the database password for staging?", "petrel", "train"),
 ("get an API key the app needs at runtime", "petrel", "train"),
 ("where do we keep credentials safely?", "petrel", "test"),
 ("my service needs a token stored somewhere secure", "petrel", "test"),
 ("my laptop screen is broken", "curlew", "train"),
 ("I can't connect to the company network from home", "curlew", "train"),
 ("who fixes my keyboard?", "curlew", "test"),
 ("request access to a system for a new hire", "curlew", "test"),
 ("search the logs for a failed request", "auk", "train"),
 ("find error messages from yesterday", "auk", "train"),
 ("trace one user's request across services", "auk", "test"),
 ("how far back can I look at application output?", "auk", "test"),
]
ids = list(DOCS)
def emb(t):
    v = [x.vector for x in nlp(t) if x.has_vector and not x.is_punct and not x.is_stop]
    v = np.mean(v, axis=0); return v / np.linalg.norm(v)
D = np.stack([emb(DOCS[i]) for i in ids])
QV = {q: emb(q) for q, _, _ in Q}
def order(W, qv, Dm=D, idl=ids):
    d = np.linalg.norm(Dm @ W.T - W @ qv, axis=1)
    return [idl[i] for i in np.argsort(d, kind="stable")]
def rank(W, q, rel): return order(W, QV[q]).index(rel) + 1
def top1(W, split): return sum(rank(W, q, d) == 1 for q, d, s in Q if s == split)

def train(margin=0.5, epochs=200, lr=0.05, seed=0):
    rng = np.random.default_rng(seed); W = np.eye(300)
    tr = [(q, d) for q, d, s in Q if s == "train"]
    for _ in range(epochs):
        rng.shuffle(tr)
        for q, d in tr:
            a, p = QV[q], D[ids.index(d)]
            n = D[rng.choice([i for i in range(len(ids)) if ids[i] != d])]
            u, v = a - p, a - n
            du, dv = np.linalg.norm(W @ u), np.linalg.norm(W @ v)
            if du - dv + margin > 0:
                W -= lr * (np.outer(W @ u, u) / du - np.outer(W @ v, v) / dv)
    return W
I = np.eye(300); W = train()

check("12 docs, 48 questions, 24 train + 24 test, 2 of each per doc",
      len(DOCS) == 12 and len(Q) == 48 and all(sum(d == k and s == sp for _, d, s in Q) == 2 for k in ids for sp in ("train", "test")))
check("held-out questions never in training", not ({q for q, _, s in Q if s == "train"} & {q for q, _, s in Q if s == "test"}))
check("en_core_web_lg 3.8.0", im.version("en_core_web_lg") == "3.8.0")

# Codenames slide
sl = slide("Codenames"); t = alltext(sl)
base_rb = order(I, QV["roll back a bad deploy"])
check(f"'roll back a bad deploy': base ranks Kestrel {base_rb.index('kestrel')+1}, 1st is {base_rb[0]}",
      base_rb.index("kestrel") == 4 and base_rb[0] == "osprey" and "Ranked 5th" in t and "Ranked 1st" in t)
check("doc texts on slide match corpus", DOCS["kestrel"] in t and DOCS["osprey"] in t)
ms = nlp.vocab.vectors.most_similar(np.asarray([nlp.vocab["kestrel"].vector]), n=4)
nn = [nlp.vocab.strings[k].lower() for k in ms[0][0]]
check(f"kestrel nearest neighbours {nn}", "sparrowhawk" in nn and "peregrine" in nn and "sparrowhawk, peregrine" in t)

# Results
tr0, te0, tr1, te1 = top1(I, "train"), top1(I, "test"), top1(W, "train"), top1(W, "test")
sl = slide("Held-out"); t = alltext(sl)
check(f"top1 train base {tr0} tuned {tr1}; held-out base {te0} tuned {te1}",
      (tr0, tr1, te0, te1) == (8, 24, 8, 17) and "Base 8 · Tuned 24" in t and "Base 8 · Tuned 17" in t and "24 of 24" in t)
cover = S[0]
check("cover hook: 24 pairs, 8 of 24 to 17", "24 training pairs" in cover["hook"] and "5th" in cover["hook"] and "8 of 24" in cover["hook"] and "to 17" in cover["hook"])

sl = slide("Read every"); t = alltext(sl)
for q, d, b, f in [("roll back a bad deploy", "kestrel", 5, 1),
                   ("report on revenue from a copy of production data", "heron", 11, 1),
                   ("secure connections inside the cluster", "osprey", 1, 4)]:
    rb, rf = rank(I, q, d), rank(W, q, d)
    ordn = lambda n: {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")
    check(f"{q}: {rb} -> {rf}", (rb, rf) == (b, f) and f"{ordn(b)} → {ordn(f)}" in t and q in t)
worse = sum(rank(W, q, d) > rank(I, q, d) for q, d, s in Q if s == "test")
check(f"held-out questions that got worse: {worse}", worse == 1)

# General set: RAG29's help-center data
src = (HERE / "RAG29_verify.py").read_text(); ns = {}
exec(src[src.index("DOCS = {"):src.index("tok = lambda")], ns)
HD, HQ = ns["DOCS"], ns["QUERIES"]; hid = list(HD)
HDm = np.stack([emb(HD[i]) for i in hid])
def heval(Wm):
    r = [order(Wm, emb(q), HDm, hid).index(d) + 1 for q, d, _ in HQ]
    return sum(x == 1 for x in r), sum(x <= 3 for x in r)
hb, ht = heval(I), heval(W)
sl = slide("Check what"); t = alltext(sl)
check(f"help-center base {hb}, tuned {ht}", hb == (14, 18) and ht == (15, 19) and len(HQ) == 20
      and "Top 1: 14 · Top 3: 18" in t and "Top 1: 15 · Top 3: 19" in t)

sl = slide("This post's"); t = alltext(sl)
check("setup slide: margin 0.5, 200 passes, seed 0, 300×300", all(x in t for x in ["margin 0.5", "200 passes", "seed 0", "300×300", "24 to train, 24 held out"]))

# Sentence Transformers 6.3.0 source
d = tempfile.mkdtemp()
subprocess.run([sys.executable, "-m", "pip", "download", "-q", "--no-deps", "sentence-transformers==6.3.0", "-d", d], check=True)
z = zipfile.ZipFile(glob.glob(os.path.join(d, "*.whl"))[0])
rd = lambda p: z.read("sentence_transformers/" + p).decode()
trip = rd("sentence_transformer/losses/triplet.py")
check("TripletLoss defaults: Euclidean, margin 5", "distance_metric=TripletDistanceMetric.EUCLIDEAN, triplet_margin: float = 5" in trip)
check("TripletLoss formula + 'Margin is an important hyperparameter'",
      "loss = max(||anchor - positive|| - ||anchor - negative|| + margin, 0)" in trip and "Margin is an important hyperparameter" in trip)
mnrl = rd("sentence_transformer/losses/multiple_negatives_ranking.py")
check("MNRL accepts (anchor, positive) pairs; recommends NO_DUPLICATES",
      "(anchor, positive) pairs" in mnrl and "BatchSamplers.NO_DUPLICATES" in mnrl and "in-batch negatives" in mnrl)
samp = rd("base/sampler.py")
check("NO_DUPLICATES: no duplicate samples in a batch", "ensuring no duplicate samples in a batch" in samp)
check("mine_hard_negatives exists", "def mine_hard_negatives(" in rd("util/hard_negatives.py"))
trn = rd("sentence_transformer/trainer.py")
check("SentenceTransformerTrainer(model, args, train_dataset, loss)", all(k in trn for k in ["model: SentenceTransformer | None", "args: SentenceTransformerTrainingArguments", "train_dataset:", "loss:"]))
check("version 6.3.0", "6.3.0" in z.filename or any("6.3.0" in n for n in z.namelist()))

# Captions
check("caption numbers present", all(x in CAP for x in ["5th", "17", "8", "14 to 15", "1st to 4th"]))
tw = re.findall(r"Tweet \d+ \((\d+) chars\):\n(.*?)(?=\n\nTweet \d|\n\n## )", CAP, re.S)
check(f"{len(tw)} tweets, counts match, all <= 280", 3 <= len(tw) <= 5 and all(int(n) == len(b.strip()) <= 280 for n, b in tw))
li = CAP.split("## LinkedIn")[1].split("## Instagram")[0].strip()
check(f"LinkedIn caption {len(li)} chars <= 1300, 3 hashtags", len(li) <= 1300 and len(re.findall(r"#\w+", li)) == 3)
print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

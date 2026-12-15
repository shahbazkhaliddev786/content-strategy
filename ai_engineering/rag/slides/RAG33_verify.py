"""Re-run every example on the RAG #33 slides (embedding drift) and check the slide and caption text against it.

Run: python3 ai_engineering/rag/slides/RAG33_verify.py   (add --print to print the measured numbers only)
Installs what it needs on first run: torch, open_clip_torch and faiss-cpu (PyPI), and two OpenCLIP checkpoints from
the open_clip GitHub release (v0.2-weights): RN50-quickgelu trained on YFCC-15M (455df137) and on CC12M (f000538c).

Why these models: Hugging Face is not reachable from the sandbox, so no hosted text-embedding model could run. The two
checkpoints share one architecture and one 1024-number output size and differ only in training data, so they stand in
for an "old" and a "new" embedding model. Only their text encoders are used. They are weak text retrievers; the slides
say so and compare the gaps between settings.
Data: the 16 help-center docs and 20 labeled questions written for RAG #29 (copied below).
"""
import importlib, json, re, subprocess, sys, tempfile, urllib.request
from pathlib import Path

def pip(*a): subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *a], check=True)
for mod, pkg in [("torch", "torch"), ("open_clip", "open_clip_torch"), ("faiss", "faiss-cpu")]:
    try: importlib.import_module(mod)
    except ImportError: pip(pkg)

import numpy as np, torch, open_clip, faiss

BASE = "https://github.com/mlfoundations/open_clip/releases/download/v0.2-weights/"
CK = {"old": "rn50-quickgelu-yfcc15m-455df137.pt", "new": "rn50-quickgelu-cc12m-f000538c.pt"}
for f in CK.values():
    W = Path(tempfile.gettempdir()) / f
    if not W.exists(): W.write_bytes(urllib.request.urlopen(BASE + f, timeout=600).read())

HERE = Path(__file__).parent
POST = json.loads((HERE / "RAG33.json").read_text())
CAP = (HERE / "RAG33_captions.md").read_text() if (HERE / "RAG33_captions.md").exists() else ""
S = POST["slides"]
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("!!", "").replace("[", "").replace("]", "")
slide = lambda p: next(s for s in S if plain(s.get("title", "")).startswith(p))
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
QUERIES = [
 ("set up SAML SSO with Okta", "sso"), ("SCIM provisioning deactivate accounts", "scim"),
 ("audit log retention Enterprise", "audit"), ("API rate limit 429", "ratelimit"),
 ("webhooks POST on task update", "webhooks"), ("require 2FA authenticator app", "2fa"),
 ("data residency EU region", "region"), ("export workspace as ZIP", "export"),
 ("personal API token expiry", "api"), ("refund annual plan", "refund"),
 ("can I get my money back if I paid for a year?", "refund"),
 ("someone left the company, how do their logins get shut off on their own?", "scim"),
 ("our boss is leaving, who takes over the account?", "offboard"),
 ("I deleted a file by mistake last week, can I get it back?", "retention"),
 ("do outside clients we invite cost us anything?", "guests"),
 ("my script keeps getting blocked for sending too many calls", "ratelimit"),
 ("how much space do we get for uploads?", "storage"),
 ("can we move our data to Europe after signing up?", "region"),
 ("who can see what people changed and when?", "audit"),
 ("how do I get a copy of everything we stored?", "export"),
]
ids = list(DOCS); texts = [DOCS[i] for i in ids]; qs = [q for q, _ in QUERIES]; gold = [ids.index(g) for _, g in QUERIES]

torch.manual_seed(0)
tok = open_clip.get_tokenizer("RN50-quickgelu")
def encoder(f):
    m, _, _ = open_clip.create_model_and_transforms("RN50-quickgelu", pretrained=str(Path(tempfile.gettempdir()) / f)); m.eval()
    def enc(t):
        with torch.no_grad(): v = m.encode_text(tok(t)).numpy()
        return v / np.linalg.norm(v, axis=1, keepdims=True)
    return enc
E = {k: encoder(f) for k, f in CK.items()}
D = {k: E[k](texts) for k in E}; Q = {k: E[k](qs) for k in E}

def ranks(Qm, Dm):
    s = Qm @ Dm.T
    return s, [int((s[i] > s[i, gold[i]]).sum() + 1) for i in range(len(qs))]
R = {}
for a, b in [("old", "old"), ("new", "old"), ("new", "new")]:
    s, r = ranks(Q[a], D[b]); R[a, b] = dict(s=s, r=r, top1=sum(x == 1 for x in r), top3=sum(x <= 3 for x in r),
                                         best=s.max(1))
same_doc_cos = [float(D["old"][i] @ D["new"][i]) for i in range(len(ids))]
# half-migrated: 8 random docs (seed 0) re-embedded with the new model
half = set(np.random.default_rng(0).choice(16, 8, replace=False).tolist())
M = np.array([D["new"][j] if j in half else D["old"][j] for j in range(16)])
sm, rm = ranks(Q["new"], M)
mixed_top1 = sum(x == 1 for x in rm); mixed_from_new = sum(int(sm[i].argmax()) in half for i in range(20))
# faiss: same size runs, different size raises
idx = faiss.IndexFlatIP(1024); idx.add(D["old"].astype("float32"))
try: idx.search(Q["new"][:1].astype("float32"), 3); same_runs = True
except Exception: same_runs = False
try: idx.search(np.ones((1, 300), dtype="float32"), 3); err = None
except Exception as e: err = type(e).__name__
eu = qs.index("can we move our data to Europe after signing up?")

if "--print" in sys.argv:
    for k, v in R.items(): print(k, "top1", v["top1"], "top3", v["top3"], "best median", round(float(np.median(v["best"])), 3),
                                 "min", round(float(v["best"].min()), 3), "max", round(float(v["best"].max()), 3))
    print("same-doc cos", [round(c, 3) for c in same_doc_cos[:3]], "mixed", mixed_top1, mixed_from_new, "faiss", same_runs, err)
    sys.exit()

f3 = lambda x: f"{x:.3f}"
check("16 docs, 20 questions", len(DOCS) == 16 and len(QUERIES) == 20)
check("both models output 1024 numbers", D["old"].shape[1] == D["new"].shape[1] == 1024)
s2 = slide("Each model"); opts = [o["output"] for o in s2["visuals"][0]["options"]]
check("same-doc cosines 0.023, -0.035, 0.098 (SSO, SCIM, Seats)", opts == [f3(c) for c in same_doc_cos[:3]] and ids[:3] == ["sso", "scim", "seats"])
check("every same-doc cosine below 0.15", max(abs(c) for c in same_doc_cos) < 0.15)
s3 = slide("New query"); o3 = [o["output"] for o in s3["visuals"][0]["options"]]
check("old→old 9, new→old 3, new→new 11 of 20", o3 == [f"{R['old','old']['top1']} of 20", f"{R['new','old']['top1']} of 20", f"{R['new','new']['top1']} of 20"] == ["9 of 20", "3 of 20", "11 of 20"])
check("random baseline 20/16 = 1.25", 20 / 16 == 1.25 and "1.25 of 20" in s3["after"])
check("cover: ranked 1st fell from 9 of 20 to 3", f"ranked 1st fell from {R['old','old']['top1']} of 20 to {R['new','old']['top1']}" in S[0]["hook"])
s4 = slide("One question"); o4 = [o["output"] for o in s4["visuals"][0]["options"]]
so = R["old", "old"]["s"][eu]; sx = R["new", "old"]["s"][eu]
check("Europe: old top Data residency 0.484; new→old top Seats 0.060, Data residency 16th",
      ids[int(so.argmax())] == "region" and o4[0] == f"Data residency, {f3(so.max())}"
      and ids[int(sx.argmax())] == "seats" and o4[1] == f"Seats, {f3(sx.max())}" and R["new", "old"]["r"][eu] == 16
      and "16th of 16" in s4["visuals"][0]["options"][1]["note"])
s5 = slide("Same size")
check("faiss: 1024-dim new-model query runs, 300-dim raises AssertionError", same_runs and err == "AssertionError" and "AssertionError" in alltext(s5))
check("faiss version on slide", ("faiss " + ".".join(faiss.__version__.split(".")[:2])) in s5["visuals"][0]["label"])
s6 = slide("Half-migrated"); o6 = [o["output"] for o in s6["visuals"][0]["options"]]
check("half-migrated: top hit from new half 20 of 20, right doc 1st 6 of 20", o6 == [f"{mixed_from_new} of 20", f"{mixed_top1} of 20"] == ["20 of 20", "6 of 20"])
s7 = slide("Top scores"); rows = s7["visuals"][0]["rows"]
med = [float(np.median(R[k]["best"])) for k in [("old", "old"), ("new", "new"), ("new", "old")]]
check("top-1 medians 0.496, 0.456, 0.058", [r["text"] for r in rows] == [f3(m) for m in med] and all(abs(r["value"] - m) < 5e-4 for r, m in zip(rows, med)))
mx = float(R["new", "old"]["best"].max()); mn = min(float(R["old", "old"]["best"].min()), float(R["new", "new"]["best"].min()))
check("highest mixed 0.087 below lowest same-model 0.247", mx < mn and f"({f3(mx)})" in alltext(s7) and f"({f3(mn)})" in alltext(s7))
s9 = slide("Gate the"); o9 = [o["output"] for o in s9["visuals"][0]["options"]]
check("gate: old 9/12, new 11/13 of 20", o9 == [f"{R['old','old']['top1']} / {R['old','old']['top3']} of 20", f"{R['new','new']['top1']} / {R['new','new']['top3']} of 20"])
if CAP:
    for n in ["9 of 20 to 3", "0.023", "0.484", "16th of 16", "1536", "20 of 20", "(0.087)", "(0.247)", "1.25"]:
        check(f"captions mention {n}", n in CAP)
print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

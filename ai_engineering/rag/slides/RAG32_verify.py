"""Re-run every example on the RAG #32 slides (cross-modal embeddings) and check the slide and caption text against it.

Run: python3 ai_engineering/rag/slides/RAG32_verify.py   (add --print to print the measured numbers only)
Installs what it needs on first run: torch, open_clip_torch and scikit-image (PyPI), and the OpenCLIP checkpoint
RN50-quickgelu trained on YFCC-15M from the open_clip GitHub release (v0.2-weights, sha256 prefix 455df137).

Why this model: Hugging Face and OpenAI's CLIP download host are not reachable from the sandbox. This checkpoint is a
real CLIP-style model (a ResNet-50 image encoder and a transformer text encoder trained together, contrastively), but
the same RN50 architecture OpenAI released, trained on far less data (YFCC-15M), so its scores are its own.
Data: 10 sample photos bundled with scikit-image (skimage.data) and 10 short help-doc chunks written for this test.
"""
import importlib, json, re, subprocess, sys, tempfile, urllib.request, hashlib
from pathlib import Path

def pip(*a): subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *a], check=True)
for mod, pkg in [("torch", "torch"), ("open_clip", "open_clip_torch"), ("skimage", "scikit-image")]:
    try: importlib.import_module(mod)
    except ImportError: pip(pkg)

import numpy as np, torch, open_clip, skimage.data as SD
from PIL import Image

URL = "https://github.com/mlfoundations/open_clip/releases/download/v0.2-weights/rn50-quickgelu-yfcc15m-455df137.pt"
W = Path(tempfile.gettempdir()) / "rn50-quickgelu-yfcc15m-455df137.pt"
if not W.exists():
    W.write_bytes(urllib.request.urlopen(URL, timeout=300).read())

HERE = Path(__file__).parent
POST = json.loads((HERE / "RAG32.json").read_text())
CAP = (HERE / "RAG32_captions.md").read_text() if (HERE / "RAG32_captions.md").exists() else ""
S = POST["slides"]
plain = lambda x: re.sub(r"\{\{(.+?)\}\}", r"\1", x).replace("!!", "").replace("[", "").replace("]", "")
slide = lambda p: next(s for s in S if plain(s.get("title", "")).startswith(p))
alltext = lambda sl: plain(json.dumps(sl, ensure_ascii=False))
ok = []
def check(name, cond):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name)

# ---- model and data ---------------------------------------------------------------------------------------------
torch.manual_seed(0)
model, _, preprocess = open_clip.create_model_and_transforms("RN50-quickgelu", pretrained=str(W))
model.eval()
tok = open_clip.get_tokenizer("RN50-quickgelu")

PHOTOS = ["astronaut", "chelsea", "coffee", "rocket", "coins", "camera", "hubble_deep_field", "horse", "page", "brick"]
imgs = {n: Image.fromarray(getattr(SD, n)()).convert("RGB") for n in PHOTOS}
DOCS = [
    "Refunds are issued to the original payment method within 5 business days.",
    "To reset your password, open Settings and choose Security.",
    "The ingestion pipeline splits each PDF into chunks of 500 tokens.",
    "Invoices are emailed on the first day of each month.",
    "Invite a colleague from the Team page; they get an email link.",
    "Rate limits are 60 requests per minute per API key.",
    "Deployments roll back automatically if health checks fail.",
    "Our office is closed on public holidays.",
    "Export your data as CSV from the Reports tab.",
    "Two-factor authentication can be enabled for every account.",
]
QUERIES = {
    "a photo of a cup of coffee": "coffee", "a photo of a cat": "chelsea", "a rocket on the launch pad": "rocket",
    "an astronaut in a space suit": "astronaut", "a pile of old coins": "coins", "a man with a camera": "camera",
    "galaxies in deep space": "hubble_deep_field", "a brick wall": "brick", "a page of printed text": "page",
    "a horse": "horse",
}
with torch.no_grad():
    I = model.encode_image(torch.stack([preprocess(imgs[n]) for n in PHOTOS])); I = I / I.norm(dim=-1, keepdim=True)
def T(texts):
    with torch.no_grad():
        t = model.encode_text(tok(texts)); return t / t.norm(dim=-1, keepdim=True)
D = T(DOCS)
Q = T(list(QUERIES))
ti = (Q @ I.T).numpy()          # query -> photo cosine
tt = (Q @ D.T).numpy()          # query -> text chunk cosine
gold_idx = [PHOTOS.index(g) for g in QUERIES.values()]
gold = np.array([ti[i, g] for i, g in enumerate(gold_idx)])

photo_first = int(sum(int(ti[i].argmax() == g) for i, g in enumerate(gold_idx)))
X = np.concatenate([ti, tt], axis=1)    # mixed index: 10 photos then 10 chunks
mixed_first = int(sum(int(X[i].argmax() == g) for i, g in enumerate(gold_idx)))
text_beats = int((tt.max(1) > gold).sum())
max_photo = float(ti.max())
text_over = int((tt > max_photo).sum())

qi = list(QUERIES).index("a photo of a cup of coffee")
order = np.argsort(-X[qi])
labels = PHOTOS + DOCS
coffee_rank = int(list(order).index(PHOTOS.index("coffee")) + 1)
coffee_top = [(labels[j], round(float(X[qi, j]), 3)) for j in order[:5]]

top_for = {q: (PHOTOS[int(ti[i].argmax())], round(float(ti[i].max()), 3)) for i, q in enumerate(QUERIES)}

base = "The ingestion pipeline converts every uploaded file to text, " * 8
ca = base + "then sends images to the CLIP image encoder."
cb = base + "then deletes the original file after thirty days."
n_tok = len(tok.encode(ca))
cos_ab = float(T([ca]) @ T([cb]).T)

M = {
    "photo_first": photo_first, "mixed_first": mixed_first, "text_beats": text_beats,
    "max_photo": round(max_photo, 3), "text_over": text_over, "gold_min": round(float(gold.min()), 3),
    "gold_max": round(float(gold.max()), 3), "coffee_rank": coffee_rank, "coffee_top5": coffee_top,
    "top_for": top_for, "ctx": tok.context_length, "n_tok": n_tok, "cos_ab": round(cos_ab, 6),
    "dim": int(I.shape[1]), "text_dim": int(D.shape[1]),
}
if "--print" in sys.argv:
    print(json.dumps(M, indent=1)); sys.exit(0)

# ---- checks against the slides ----------------------------------------------------------------------------------
check("model registry: RN50-quickgelu / yfcc15m is an OpenCLIP pretrained tag",
      ("RN50-quickgelu", "yfcc15m") in open_clip.list_pretrained())
check("checkpoint sha256 starts with 455df137", hashlib.sha256(W.read_bytes()).hexdigest().startswith("455df137"))
check("image and text vectors share one size: 1024", M["dim"] == 1024 == M["text_dim"])

s = alltext(slide("This post's"))
check("setup slide: 1024 dims, 10 photos, 10 chunks", "1024" in s and "10 sample photos" in s and "10 short" in s)

s = alltext(slide("Text finds"))
for q in ["a photo of a cup of coffee", "galaxies in deep space", "a man with a camera"]:
    name, sc = top_for[q]
    check(f"text finds: {q} -> {name} {sc:.3f}", f"{sc:.3f}" in s)
check("text finds: 9 of 10 right photo 1st", photo_first == 9 and "9 of 10" in s)
check("text finds: right-photo scores 0.155 to 0.303", M["gold_min"] == 0.155 and M["gold_max"] == 0.303
      and "0.155" in s and "0.303" in s)

s = alltext(slide("Cross-modal / scores"))
for name, sc in coffee_top:
    check(f"coffee bars: {name[:30]} {sc:.3f}", f"{sc:.3f}" in s)
check("coffee photo ranked 5th in the mixed index", coffee_rank == 5 and "5th" in s)

s = alltext(slide("Mixed index"))
check("mixed index: photo-only 9 of 10, mixed 2 of 10", photo_first == 9 and mixed_first == 2
      and "9 of 10" in s and "2 of 10" in s)
check("mixed index: text chunk beat the right photo in 8 of 10", text_beats == 8 and "8 of 10" in s)
check("mixed index: no photo above 0.303", M["max_photo"] == 0.303 and "0.303" in s)

s = alltext(slide("One index"))
check("per-modality slide: 23 of 100 query-to-chunk scores above 0.303", text_over == 23 and "23 of 100" in s)

s = alltext(slide("77 tokens"))
check("77 tokens: context length 77", M["ctx"] == 77 and "77" in s)
check("77 tokens: 98-token chunks, cosine 1.000000", n_tok == 98 and M["cos_ab"] == 1.0 and "98" in s and "1.000000" in s)

if CAP:
    for key in ["9 of 10", "2 of 10", "0.566", "0.284"]:
        check(f"captions mention measured '{key}'", key in CAP)
    check("captions: 'Invite a colleague' was the top chunk", "Invite a colleague" in CAP and coffee_top[0][0].startswith("Invite a colleague"))
    check("captions: 400 million pairs (Radford et al., 2021)", "400 million" in CAP)

print("ALL PASS" if all(ok) else f"{ok.count(False)} FAILED")

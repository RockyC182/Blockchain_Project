"""Render docs/figures/architecture.png (light theme, print-safe)."""
from PIL import Image, ImageDraw, ImageFont

W, H = 1800, 1320
BG = "#ffffff"
INK = "#111827"
MUTED = "#6b7280"
BAND_X0, BAND_X1 = 56, 1548
ANN_X = 1568

F = "/System/Library/Fonts/Supplemental/"
def font(name, size):
    return ImageFont.truetype(F + name, size)

title_f   = font("Arial Bold.ttf", 46)
sub_f     = font("Arial.ttf", 21)
layer_f   = font("Arial Bold.ttf", 24)
tag_f     = font("Arial Bold.ttf", 15)
chip_f    = font("Arial.ttf", 19)
ann_f     = font("Arial Italic.ttf", 16)
small_f   = font("Arial.ttf", 17)
flow_f    = font("Arial Bold.ttf", 18)

LAYERS = [
    ("L6", "Application & UX", "#eef2ff", "#c7d2fe", "#3730a3",
     ["Web dashboard", "REST API", "Proof certificates", "CLI"],
     "passport + verify"),
    ("L5", "Integration", "#ecfeff", "#a5f3fc", "#155e75",
     ["IoT oracle 2-of-3", "ERP / CSV import", "Document store"],
     "signed readings"),
    ("L4", "Domain & provenance", "#f0fdf4", "#bbf7d0", "#166534",
     ["Asset lifecycle", "Event catalog", "Provenance", "Recall trace"],
     "journey + recall"),
    ("L3", "Contracts & rules", "#fffbeb", "#fde68a", "#92400e",
     ["Rule engine + gas", "JSON policy DSL", "Quality gate", "Escrow"],
     "quarantine + payment"),
    ("L2", "Consensus & network", "#fef2f2", "#fecaca", "#991b1b",
     ["Mempool", "PoA proposer / seals", "PoW baseline", "Peer sync"],
     "3 of 4 seals"),
    ("L1", "Ledger & data", "#f5f3ff", "#ddd6fe", "#5b21b6",
     ["Transaction", "Block + Merkle", "World state", "SQLite WAL"],
     "state root"),
    ("L0", "Trust & identity", "#f8fafc", "#cbd5e1", "#334155",
     ["Consortium / genesis", "DID + Ed25519", "Roles & certifications"],
     "who may sign"),
]

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

d.text((56, 46), "TraceLedger — 7-layer architecture", font=title_f, fill=INK)
d.text((56, 108), "Permissioned PoA blockchain for cold-chain pharmaceutical provenance  ·  CSCI2730",
       font=sub_f, fill=MUTED)

y = 168
BAND_H = 118
GAP = 14
for code, name, fill, edge, accent, chips, ann in LAYERS:
    d.rounded_rectangle((BAND_X0, y, BAND_X1, y + BAND_H), radius=14, fill=fill, outline=edge, width=2)
    # layer code badge
    d.rounded_rectangle((BAND_X0 + 14, y + 26, BAND_X0 + 84, y + 92), radius=10, fill=accent)
    bb = d.textbbox((0, 0), code, font=layer_f)
    d.text((BAND_X0 + 49 - (bb[2] - bb[0]) / 2, y + 59 - (bb[3] - bb[1]) / 2 - 2),
           code, font=layer_f, fill="#ffffff")
    d.text((BAND_X0 + 100, y + 26), name, font=tag_f, fill=accent)
    # chips
    cx = BAND_X0 + 100
    cy = y + 58
    for c in chips:
        tw = d.textlength(c, font=chip_f)
        cw = tw + 30
        d.rounded_rectangle((cx, cy, cx + cw, cy + 38), radius=19, fill="#ffffff", outline=edge, width=1)
        d.text((cx + 15, cy + 19), c, font=chip_f, fill=INK, anchor="lm")
        cx += cw + 10
    # right annotation
    d.text((ANN_X, y + BAND_H / 2), "→ " + ann, font=ann_f, fill=MUTED, anchor="lm")
    y += BAND_H + GAP

# cross-cutting bar
ybar = y + 6
d.rounded_rectangle((BAND_X0, ybar, BAND_X1, ybar + 52), radius=12, fill="#f3f4f6", outline="#d1d5db")
d.text((BAND_X0 + 18, ybar + 26), "Cross-cutting:", font=flow_f, fill=INK, anchor="lm")
d.text((BAND_X0 + 150, ybar + 26),
       "determinism  ·  security & threat model  ·  privacy  ·  performance  ·  testing  ·  documentation",
       font=small_f, fill=MUTED, anchor="lm")

# flow strip
fy = ybar + 76
d.text((BAND_X0, fy), "DATA FLOW", font=tag_f, fill=MUTED)
steps = ["signed tx", "mempool", "proposer executes", "merkle + state root",
         "3/4 seals", "commit", "Merkle proof"]
x = BAND_X0
for i, s in enumerate(steps):
    tw = d.textlength(s, font=small_f)
    w = tw + 34
    fill = "#eef2ff" if i in (0, 6) else "#f9fafb"
    d.rounded_rectangle((x, fy + 22, x + w, fy + 66), radius=10, fill=fill, outline="#d1d5db")
    d.text((x + w / 2, fy + 44), s, font=small_f, fill=INK, anchor="mm")
    x += w
    if i < len(steps) - 1:
        d.text((x + 4, fy + 36), "›", font=font("Arial Bold.ttf", 26), fill=MUTED)
        x += 22

d.text((BAND_X0, H - 26),
       "Each layer is a package in src/traceledger/  ·  elements, examples and acceptance tests: docs/FRAMEWORK.md",
       font=ann_f, fill=MUTED)

img.save("docs/figures/architecture.png", optimize=True)
print("saved", img.size)

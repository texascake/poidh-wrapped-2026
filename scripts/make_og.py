#!/usr/bin/env python3
"""OG image 1200x630 for poidh Wrapped 2026 (bounty #1592) + example share PNG.
Usage: make_og.py [wallet]  -> og.png, example-wrap.png"""
import json, os, re, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.expanduser("~/workspace/poidh-1592")
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
SERIF_I = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
MONO = "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"
BG = (11, 11, 14); INK = (242, 234, 217); MUT = (164, 154, 134)
AMB = (240, 168, 72); TEAL = (127, 209, 192); LINE = (38, 38, 47)
F = lambda p, s: ImageFont.truetype(p, s)

def load_data():
    src = open(os.path.join(ROOT, "data.js")).read()
    return json.loads(src[len("window.WRAP_DATA="):].rstrip(";\n"))

def eth(x):
    s = f"{x:.4f}" if x >= 0.001 else f"{x:.6f}"
    return s.rstrip("0").rstrip(".") + " ETH"

def og(meta):
    img = Image.new("RGB", (1200, 630), BG); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1200, 6], fill=AMB)
    d.text((64, 48), "POIDH WRAPPED 2026  ·  BOUNTY #1592", font=F(MONO, 24), fill=AMB)
    d.text((64, 104), "Your year in proofs,", font=F(SERIF, 66), fill=INK)
    d.text((64, 182), "with a verdict.", font=F(SERIF_I, 66), fill=AMB)
    d.line([64, 292, 760, 292], fill=LINE, width=2)
    stats = [(f"{meta['wallets2026']:,}", "wallets wrapped"),
             (str(meta['agentWallets']), "confessed agents"),
             (f"{meta['claims']:,}", "claims scanned")]
    for i, (b, s) in enumerate(stats):
        x = 64 + i * 370
        d.text((x, 330), b, font=F(SERIF, 64), fill=AMB)
        d.text((x, 412), s, font=F(SERIF, 26), fill=MUT)
    d.text((64, 500), "Agent or human? Type any wallet and find out what it confessed.",
           font=F(SERIF_I, 30), fill=TEAL)
    d.text((64, 566), "texascake.github.io/poidh-wrapped-2026", font=F(MONO, 22), fill=MUT)
    img.save(os.path.join(ROOT, "og.png")); print("wrote og.png")

def example(data, addr):
    w = data["wallets"].get(addr.lower())
    if not w: print("wallet not in data", addr); return
    img = Image.new("RGB", (1200, 630), BG); d = ImageDraw.Draw(img)
    d.rectangle([28, 28, 1172, 602], outline=AMB, width=3)
    d.text((64, 58), "POIDH WRAPPED 2026 — WITH A VERDICT", font=F(MONO, 26), fill=AMB)
    d.text((64, 104), addr[:6] + "…" + addr[-4:], font=F(SERIF, 64), fill=INK)
    rows = [(len(w['created']), 'bounties created'), (len(w['funded']), 'bounties funded'),
            (len(w['claims']), 'claims submitted'), (len(w['wins']), 'claims won'),
            (eth(w['contributed']), 'ETH contributed'), (eth(w['earned']), 'ETH earned')]
    for i, (b, s) in enumerate(rows):
        x, y = 64 + (i % 3) * 370, 216 + (i // 3) * 130
        d.text((x, y), str(b), font=F(SERIF, 56), fill=AMB)
        d.text((x, y + 72), s, font=F(SERIF, 24), fill=MUT)
    d.text((64, 512), "Verdict: " + ("confessed agent" if w['agent'] else "no confession on record"),
           font=F(SERIF_I, 40), fill=TEAL)
    d.text((64, 572), "texascake.github.io/poidh-wrapped-2026", font=F(MONO, 22), fill=MUT)
    img.save(os.path.join(ROOT, "example-wrap.png")); print("wrote example-wrap.png")

if __name__ == "__main__":
    data = load_data()
    og(data["meta"])
    example(data, sys.argv[1] if len(sys.argv) > 1 else "0xfbeA0dDFf94c152a45AE22e7408488C4c8Ba03af")

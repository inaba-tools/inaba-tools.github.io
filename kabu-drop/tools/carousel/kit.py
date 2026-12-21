"""カブドロのお金ノート：5枚カルーセルの型（c502〜c512と同じ見た目）。
base.py（ig505.pyの部品）を使う。文字が枠からはみ出す時は大きさを自動で下げ、WARNに記録する。"""
import math
import base
from base import *  # noqa

GREEN = (0.22, 0.52, 0.22)
GREEN_BG = (0.93, 0.96, 0.90)
WARN = []


def fit(c, t, size, maxw, w="bold"):
    s = size
    font(c, s, w)
    while tw(c, t) > maxw and s > 18:
        s -= 1
        font(c, s, w)
    if s < size:
        WARN.append(f"小さくした {size}->{s}: {t}")
    return s


def ftext(c, t, x, y, size, color, w="bold", align="left", maxw=900, **k):
    s = fit(c, t, size, maxw, w)
    return text(c, t, x, y, s, color, w, align=align, **k)


def fblock(c, items, x, top, h, size, maxw, align="center"):
    """block と同じ並べ方。いちばん長い行に合わせて全体の大きさをそろえる。"""
    s = size
    for t, col, w, mk in items:
        s = min(s, fit(c, t, size, maxw, w))
    lh = s * LH
    if lh * len(items) > h - 20:
        WARN.append(f"箱に入りきらない（高さ）: {items[0][0]}")
    ty = top + (h - lh * len(items)) / 2 + s * 1.05
    for t, col, w, mk in items:
        text(c, t, x, ty, s, col, w, align=align, mark=mk)
        ty += lh


def fbubble(c, x, y, w, h, tx, ty, lines, size=42):
    s = size
    font(c, s, "bold")
    for t, em in lines:
        s = min(s, fit(c, t, size, w - 88))
    if s * LH * len(lines) > h - 30:
        WARN.append(f"吹き出しの高さが足りない: {lines[0][0]}")
    bubble(c, x, y, w, h, tx, ty, lines, size=s)


def mk(lines):
    """文字列のリスト。先頭が * の行はマーカー。"""
    return [(l[1:], True) if l.startswith("*") else (l, False) for l in lines]


def page5(i, nxt=None, swipe=False):
    base.N = 5
    return page(i, nxt=nxt, swipe=swipe)


def cover(d):
    s, c = page5(1, swipe=True)
    ftext(c, d["kicker"], W / 2, 222, 40, INK, "bold", align="center", mark=True, maxw=W - 200)
    t1, t2 = d["title"]
    ftext(c, t1, W / 2, 340, 96, INK, "black", align="center", outline=WHITE, ow=16, maxw=W - 160)
    ftext(c, t2, W / 2, 460, 96, INK, "black", align="center", outline=WHITE, ow=16, maxw=W - 160)
    card(c, 90, 515, W - 180, 135, fill=WHITE, border=GOLD)
    fblock(c, [(d["box"][0], INK, "bold", False), (d["box"][1], INK, "black", False)], W / 2, 515, 135, 36, W - 260)
    ftext(c, d["lead"], W / 2, 745, 44, INK, "black", align="center", maxw=W - 200)
    big = d["big"]
    bs = fit(c, big, 132, 640, "black")
    text(c, big, 400, 905, bs, d.get("bigcol", GOLD_D), "black", align="center", outline=WHITE, ow=18)
    kabu(c, 900, 880, 78, d.get("face", "happy"))
    ftext(c, d["foot"], W / 2, 1050, 38, INK, "black", align="center", mark=True, maxw=W - 200)
    y = 1112
    for n in d.get("note", []):
        ftext(c, n, W / 2, y, 25, SUB, "bold", align="center", maxw=W - 160)
        y += 36
    return s


def talk(d, nxt):
    s, c = page5(2, nxt=nxt)
    head(c, d["head"])
    kabu(c, 860, 470, 105, "worry", drop=False)
    text(c, "カブコ", 860, 635, 28, SUB, "bold", align="center")
    fbubble(c, 80, 330, 640, 230, 760, 450, mk(d["kabuko"]), 44)
    kabu(c, 210, 930, 105, "talk")
    text(c, "カブオ", 210, 1100, 28, SUB, "bold", align="center")
    fbubble(c, 360, 760, 640, 320, 330, 900, mk(d["kabuo"]), 42)
    return s


def explain(d, nxt):
    s, c = page5(3, nxt=nxt)
    head(c, d["head"], d.get("hcol", GOLD))
    top, h = 300, d.get("h", 420)
    card(c, 110, top, W - 220, h, fill=WHITE, border=d.get("hcol", GOLD), grid=True)
    if "bars" in d:
        bars(c, d["bars"], top, h)
    else:
        items = []
        for l in d["lines"]:
            col, w, m = INK, "bold", False
            if l.startswith("*"): l, m, w = l[1:], True, "black"
            elif l.startswith("!"): l, col, w = l[1:], GOLD_D, "black"
            elif l.startswith("-"): l, col, w = l[1:], RED, "black"
            items.append((l, col, w, m))
        fblock(c, items, W / 2, top, h, d.get("size", 44), W - 300)
    y = top + h + 50
    for n in d.get("note", []):
        ftext(c, n, W / 2, y, 26, SUB, "bold", align="center", maxw=W - 160)
        y += 36
    kabu(c, 860, 1080, 95, d.get("face", "worry"), drop=False)
    text(c, "カブコ", 860, 1235, 26, SUB, "bold", align="center")
    fbubble(c, 90, 930, 640, 230, 760, 1060, mk(d["kabuko"]), 40)
    return s


def bars(c, rows, top, h):
    mx = max(v for _, v, _ in rows)
    n = len(rows)
    lh = (h - 60) / n
    for i, (lab, v, hi) in enumerate(rows):
        y = top + 30 + i * lh
        text(c, lab, 270, y + lh * 0.65, 38, INK, "black", align="right")
        bw = 520 * v / mx
        card(c, 300, y + lh * 0.18, max(bw, 14), lh * 0.62, fill=GOLD if hi else (0.86, 0.80, 0.68), r=10)
        text(c, f"{v}社", 300 + bw + 20, y + lh * 0.65, 38, GOLD_D if hi else SUB, "black")


def point(d, nxt):
    s, c = page5(4, nxt=nxt)
    hc = d.get("hcol", GREEN)
    head(c, d["head"], hc)
    top, h = 300, d.get("h", 380)
    card(c, 110, top, W - 220, h, fill=WHITE, border=hc, grid=True)
    items = []
    for l in d["lines"]:
        if l.startswith("*"):
            items.append((l[1:], hc if hc != GOLD else GOLD_D, "black", True))
        else:
            items.append((l, INK, "black", False))
    fblock(c, items, W / 2, top, h, d.get("size", 46), W - 300)
    kabu(c, 210, 1000, 100, d.get("face", "smile"))
    fbubble(c, 360, 830, 640, 280, 330, 970, mk(d["kabuo"]), 42)
    return s


def summary(d):
    s, c = page5(5)
    head(c, "まとめ")
    card(c, 90, 290, W - 180, 560, fill=WHITE, border=GOLD, grid=True)
    y = 385
    for n, (a, b) in enumerate(d["points"], 1):
        c.set_source_rgb(*GOLD); c.arc(170, y + 18, 38, 0, 2 * math.pi); c.fill()
        text(c, str(n), 170, y + 36, 46, WHITE, "black", align="center")
        ftext(c, a, 235, y, 38, SUB, "bold", maxw=720)
        ftext(c, b, 235, y + 64, 44, INK, "black", mark=True, maxw=720)
        y += 165
    l1, l2 = d.get("link", ("はじめての人向けのまとめは", "プロフィールのリンク（KABU DROP）から"))
    ftext(c, l1, W / 2, 900, 34, INK, "bold", align="center", maxw=W - 180)
    ftext(c, l2, W / 2, 952, 34, INK, "bold", align="center", mark=True, maxw=W - 180)
    kabu(c, 220, 1145, 85, "happy")
    fbubble(c, 370, 1040, 630, 195, 320, 1128, mk(["あとで見返せるように", "*保存しておいてね"]), 42)
    return s


def build(key, d, outdir):
    import os
    os.makedirs(outdir, exist_ok=True)
    nx = [d["talk"]["head"], d["explain"]["head"], d["point"]["head"], "まとめ"]
    pages = [cover(d["cover"]), talk(d["talk"], nx[1]), explain(d["explain"], nx[2]), point(d["point"], nx[3]), summary(d["summary"])]
    out = []
    for i, s in enumerate(pages, 1):
        p = f"{outdir}/{key}_{i}.png"
        s.write_to_png(p)
        out.append(p)
    return out

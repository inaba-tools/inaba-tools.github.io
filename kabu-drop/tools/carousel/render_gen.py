"""Geminiが書いた下書き（kabu-drop/gen/drafts/*.json）から、5枚のカルーセル画像を作る。
使い方: python3 render_gen.py kabu-drop/gen/drafts/g261221.json [...]
出力: kabu-drop/ig/<key>_1..5.jpg、一覧 kabu-drop/gen/sheets/<名前>.jpg、記録 kabu-drop/gen/reports/<名前>.txt
文字がはみ出しそうな時は kit が小さくして WARN に記録する。"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit  # noqa: E402
from base import RED  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
IG = os.path.join(ROOT, "kabu-drop", "ig")
GEN = os.path.join(ROOT, "kabu-drop", "gen")


def two(x):
    x = list(x or [])
    return (str(x[0]) if x else "", str(x[1]) if len(x) > 1 else "")


def norm(it):
    d = {k: dict(it[k]) for k in ("cover", "talk", "explain", "point", "summary")}
    d["cover"]["title"] = two(d["cover"].get("title"))
    d["cover"]["box"] = two(d["cover"].get("box"))
    d["cover"]["note"] = list(d["cover"].get("note") or [])
    d["explain"]["note"] = list(d["explain"].get("note") or [])
    d["summary"]["points"] = [two(p) if isinstance(p, (list, tuple)) else (p.get("a", ""), p.get("b", ""))
                              for p in d["summary"].get("points", [])][:3]
    if d["summary"].get("link"):
        d["summary"]["link"] = two(d["summary"]["link"])
    else:
        d["summary"].pop("link", None)
    if d["point"].pop("red", False):
        d["point"]["hcol"] = RED
    else:
        d["point"].pop("hcol", None)
    return d


def run(path):
    name = os.path.splitext(os.path.basename(path))[0]
    data = json.load(open(path, encoding="utf-8"))
    tmp = os.path.join("/tmp", "kg_" + name)
    os.makedirs(tmp, exist_ok=True)
    report, thumbs = [], []
    for it in data["items"]:
        key = it["key"]
        start = len(kit.WARN)
        try:
            pngs = kit.build(key, norm(it), tmp)
        except Exception as e:  # 1本が壊れても他は作る
            report.append(f"{key} 失敗: {e}")
            continue
        ims = []
        for i, p in enumerate(pngs, 1):
            im = Image.open(p).convert("RGB")
            im.save(os.path.join(IG, f"{key}_{i}.jpg"), quality=90, optimize=True)
            ims.append(im)
        w, h = ims[0].size
        sh = Image.new("RGB", (w * 5 + 80, h), (200, 200, 200))
        for i, im in enumerate(ims):
            sh.paste(im, (i * (w + 20), 0))
        thumbs.append(sh.resize((sh.width // 4, sh.height // 4)))
        for wv in kit.WARN[start:]:
            report.append(f"{key} {wv}")
        report.append(f"{key} OK {it.get('neta', '')}")
    if thumbs:
        tw, th = thumbs[0].size
        big = Image.new("RGB", (tw, (th + 10) * len(thumbs)), (255, 255, 255))
        for i, t in enumerate(thumbs):
            big.paste(t, (0, i * (th + 10)))
        big.save(os.path.join(GEN, "sheets", name + ".jpg"), quality=80)
    open(os.path.join(GEN, "reports", name + ".txt"), "w", encoding="utf-8").write("\n".join(report) + "\n")
    print("\n".join(report))
    bad = [r for r in report if " 失敗:" in r]
    return len(bad)


if __name__ == "__main__":
    fails = sum(run(p) for p in sys.argv[1:])
    sys.exit(1 if fails else 0)

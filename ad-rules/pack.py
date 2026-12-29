#!/usr/bin/env python3
"""配る形にまとめる：out/ads.json・track.json（確かめる用）と、配る .z と manifest.json。

使い方: pack.py <easylist.txt> <easyprivacy.txt> <前のmanifest.json か無い道> <outの場所>
前と中身が同じなら out/same を作る（配り直さない）。
"""
import datetime
import hashlib
import json
import sys
import zlib
from pathlib import Path

from build_rules import convert_list

HERE = Path(__file__).resolve().parent
easylist, easyprivacy, old_path, out = map(Path, sys.argv[1:5])
out.mkdir(parents=True, exist_ok=True)
old = json.loads(old_path.read_text()) if old_path.is_file() else {}
now = datetime.datetime.now(datetime.timezone.utc)
jst = now + datetime.timedelta(hours=9)
man = {"format": 1, "version": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "date": jst.strftime("%Y-%m-%d")}
for key, sources, least in (("ads", (easylist, HERE / "japan.txt"), 40000), ("track", (easyprivacy,), 40000)):
    rules, skipped = convert_list(*sources)
    before = old.get(key, {}).get("count", 0)
    # 元のリストが途中で切れた時などに、壊れた物を配らない
    if len(rules) < max(least, before * 0.8):
        raise SystemExit(f"{key}: 件数が少なすぎる（{len(rules)}件、前は{before}件）")
    raw = json.dumps(rules, ensure_ascii=True, separators=(",", ":")).encode()
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    z = c.compress(raw) + c.flush()
    (out / f"{key}.json").write_bytes(raw)
    (out / f"{key}.json.z").write_bytes(z)
    man[key] = {"file": f"{key}.json.z", "count": len(rules), "size": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(), "zsha256": hashlib.sha256(z).hexdigest()}
    print(f"{key}: {len(rules)}件（飛ばした行 {skipped}）{len(z) // 1024}KB")
(out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
if all(man[k]["sha256"] == old.get(k, {}).get("sha256") for k in ("ads", "track")):
    (out / "same").touch()
    print("前と同じ中身")

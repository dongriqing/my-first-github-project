# -*- coding: utf-8 -*-
"""给进仓库的六份数据算指纹，写到 data/manifest.json。

python code/manifest.py

posts.csv、eval_120.csv、label_overrides.csv 和 crawl_meta.json 按文件原样算；
stats.json 每次重算会写生成时间，先把 meta.generated 拿掉再算，所以只重跑
统计、没换数据时指纹不变。指纹是这六份文件各自 sha256 拼起来再算一次。
"""
import csv
import hashlib
import io
import json
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
FILES = ["posts.csv", "stats.json", "eval.json", "eval_120.csv",
         "crawl_meta.json", "label_overrides.csv"]


def canon(name, raw):
    """JSON 按固定规则去掉生成时间后重新序列化，其余按原字节。"""
    if name.endswith(".json"):
        obj = json.loads(raw.decode("utf-8"))
        if name == "stats.json" and isinstance(obj.get("meta"), dict):
            obj["meta"].pop("generated", None)
        raw = json.dumps(obj, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    return raw


def count_rows(name, raw):
    """CSV 数据行数，按 csv 规则数，引号内的换行不算新行。"""
    if not name.endswith(".csv"):
        return None
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
    return len(rows) - 1


def collect():
    files = {}
    for name in FILES:
        p = DATA / name
        raw = p.read_bytes()
        item = {"sha256": hashlib.sha256(canon(name, raw)).hexdigest(),
                "bytes": len(raw)}
        r = count_rows(name, raw)
        if r is not None:
            item["rows"] = r
        files["data/" + name] = item
    joined = "".join(f"{k} {v['sha256']}\n" for k, v in sorted(files.items()))
    fp = hashlib.sha256(joined.encode("utf-8")).hexdigest()
    return files, fp


def main():
    files, fp = collect()
    doc = {
        "generated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "algorithm": "sha256",
        "note": "CSV 与 crawl_meta.json 按原字节算；stats.json 去掉 meta.generated 后按固定规则序列化再算。"
                "指纹是下表各文件 sha256 按路径排序拼接后的 sha256，页脚显示前 8 位。",
        "files": files,
        "fingerprint": fp,
        "short": fp[:8],
    }
    out = DATA / "manifest.json"
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"写入 {out.relative_to(BASE)}")
    for k, v in files.items():
        extra = f"，{v['rows']} 行" if "rows" in v else ""
        print(f"  {k}  {v['sha256'][:12]}…  {v['bytes']} 字节{extra}")
    print(f"数据指纹 {doc['short']}（全长 {fp}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

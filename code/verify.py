# -*- coding: utf-8 -*-
"""核对 data/ 里几份文件对不对得上，一条命令跑完。

python code/verify.py

查的是三件事：行数一致、各类计数一致、月份和批次的合计一致。
任何一项不符就打印 ✗ 并以退出码 1 结束，方便交之前自己先跑一遍。
"""
import csv
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
LABELS = ["直接说情绪", "说身体", "自嘲和反讽", "和别人比", "求助或告别"]

ok = True


def check(name, cond, detail=""):
    global ok
    mark = "✓" if cond else "✗"
    print(f"  {mark} {name}" + (f"（{detail}）" if detail else ""))
    if not cond:
        ok = False


def main():
    posts = list(csv.DictReader(open(DATA / "posts.csv", encoding="utf-8-sig")))
    S = json.load(open(DATA / "stats.json", encoding="utf-8"))
    M = json.load(open(DATA / "crawl_meta.json", encoding="utf-8"))
    five = [r for r in posts if r["label"] != "无关"]
    n = S["kpi"]["notes"]

    print("行数")
    check("posts.csv 行数 = stats.meta.n_in", len(posts) == S["meta"]["n_in"],
          f"{len(posts)} / {S['meta']['n_in']}")
    check("剔除无关后 = stats.kpi.notes", len(five) == n, f"{len(five)} / {n}")

    print("分类")
    cnt = {l: sum(1 for r in five if r["label"] == l) for l in LABELS}
    share = {x["label"]: x["n"] for x in S["label_share"]}
    check("五类计数与 label_share 一致", cnt == share, f"{cnt}")
    check("五类占比合计 100%", abs(sum(x["pct"] for x in S["label_share"]) - 100) < 0.5,
          f"{sum(x['pct'] for x in S['label_share']):.1f}%")

    print("时间")
    ms = S["month_series"]
    check("月度合计 = trend_notes", sum(r["total"] for r in ms) == S["kpi"]["trend_notes"],
          f"{sum(r['total'] for r in ms)} / {S['kpi']['trend_notes']}")
    check("月度 = 各类之和", all(sum(r["by_label"].values()) == r["total"] for r in ms))

    print("危机与严重度")
    months = {r["month"] for r in ms}
    in_win = [r for r in five if r["publish_time"][:7] in months]
    check("危机月度合计 = 趋势窗口内的危机数",
          sum(x["n"] for x in S["crisis"]["monthly"]) == sum(int(r["is_crisis"]) for r in in_win),
          f"{sum(x['n'] for x in S['crisis']['monthly'])} / {sum(int(r['is_crisis']) for r in in_win)}")
    check("危机计数与原始表一致", sum(int(r["is_crisis"]) for r in five) == S["crisis"]["total"])
    check("按类危机合计 ≤ 总数", sum(S["crisis"]["by_label"].values()) <= S["crisis"]["total"])

    print("热力图")
    h = S["heat_wd"]
    for i, l in enumerate(h["labels"]):
        check(f"星期矩阵 · {l} 行合计 = 该类条数", sum(h["matrix"][i]) == cnt[l])
    hm = S["heat_ml"]
    check("月份×主题 每列合计 = 当月总数",
          [sum(col) for col in zip(*hm["matrix"])] == [r["total"] for r in ms])

    print("采集与评估")
    pb = M.get("per_batch", [])
    check("各批条数合计 = 抓取总数", sum(b["n"] for b in pb) == M["crawled"],
          f"{sum(b['n'] for b in pb)} / {M['crawled']}")
    ev = DATA / "eval.json"
    if ev.exists():
        E = json.load(open(ev, encoding="utf-8"))
        rows = list(csv.DictReader(open(DATA / "eval_120.csv", encoding="utf-8-sig")))
        check("评估样本 120 条", len(rows) == E["n"], f"{len(rows)} / {E['n']}")
        check("该入库 + 该剔除 = 全样本", E["n_kept"] + E["n_noise"] == E["n"])

    print()
    print("全部通过" if ok else "有不一致，先修好再提交")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

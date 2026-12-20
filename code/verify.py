# -*- coding: utf-8 -*-
"""核对 data/ 里几份文件对不对得上，一条命令跑完。

python code/verify.py

查的是几件事：行数一致、各类计数一致、月份和批次的合计一致、
data/manifest.json 的数据指纹与六份数据文件一致、含昵称的原始件没有被 git 跟踪、
公开数据里的隐私残留（具体校名、手机号、微信号、`@` 用户名）。
任何一项不符就打印 ✗ 并以退出码 1 结束，方便交之前自己先跑一遍。
"""
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "code"))
import manifest
DATA = BASE / "data"
LABELS = ["直接说情绪", "说身体", "自嘲和反讽", "和别人比", "求助或告别"]
FIELDS = ["post_id", "publish_time", "text", "char_len", "has_image", "like_count",
          "collect_count", "comment_count", "label", "severity", "is_crisis"]

# 隐私扫描：公开数据里不应再出现这些
SCHOOL_RE = re.compile(
    r"(?:北京|上海|天津|重庆|四川|陕西|西南|西北|华东|华南|华中|华北|东北|东南|中南|"
    r"山东|山西|河南|河北|湖南|湖北|广东|广西|江苏|浙江|安徽|福建|江西|云南|贵州|甘肃|"
    r"新疆|西藏|宁夏|内蒙古|辽宁|吉林|黑龙江|海南|三亚|成都|西安|武汉|南京|杭州|广州|"
    r"深圳|厦门|苏州|西华|川大|电子科|清华|北大|复旦|交大|浙大|南大|武大|厦大|中山|"
    r"暨南|太原理工|中央|中国|人民|师范|财经|政法|医科|中医药|外国语|农业|林业|科技|"
    r"理工|工业|海洋|民族)[\u4e00-\u9fff]{0,6}?(?:大学|学院)(?!生)")
PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
WX_RE = re.compile(r"(?:微信|wechat|weixin|vx|v信|薇信|wxid|qq)\s*[:：]?\s*"
                   r"[A-Za-z0-9][A-Za-z0-9_-]{4,}", re.I)
QQ_RE = re.compile(r"(?<![A-Za-z0-9])qq\s*[:：]?\s*[1-9]\d{4,10}(?!\d)", re.I)
AT_RE = re.compile(r"@\s*[^\s@，。！？、；：,.!?;:]{1,25}")


def privacy_hits(rows):
    """返回 [手机号数, 微信号/QQ 数, 校名列表, 未脱敏的 @ 提及列表]。"""
    phone = wx = 0
    school, at = [], []
    for r in rows:
        for v in r.values():
            if not v:
                continue
            phone += len(PHONE_RE.findall(v))
            wx += len(WX_RE.findall(v)) + len(QQ_RE.findall(v))
        t = r.get("text", "")
        school += SCHOOL_RE.findall(t)
        at += [m for m in AT_RE.findall(t) if m != "@某人"]
    return phone, wx, school, at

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
    check("posts.csv 字段 = 11 列且不含 tags", list(posts[0].keys()) == FIELDS,
          f"{len(posts[0])} 列")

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
    check("危机信号全部落在求助或告别",
          all(r["label"] == "求助或告别" for r in five if r["is_crisis"] == "1"))

    print("原话池")
    for l, d in S["topic_detail"].items():
        check(f"{l} 的原话不含危机条目",
              all(q.get("crisis", 0) == 0 for q in d["quotes"]), f"{len(d['quotes'])} 条")

    print("热力图")
    h = S["heat_wd"]
    for i, l in enumerate(h["labels"]):
        check(f"星期矩阵 · {l} 行合计 = 该类条数", sum(h["matrix"][i]) == cnt[l])
    hm = S["heat_ml"]
    check("月份×说法类别 每列合计 = 当月总数",
          [sum(col) for col in zip(*hm["matrix"])] == [r["total"] for r in ms])

    print("人工复核")
    ovp = DATA / "label_overrides.csv"
    if ovp.exists():
        ov = list(csv.DictReader(open(ovp, encoding="utf-8-sig")))
        ids = {r["post_id"] for r in posts}
        check("复核覆盖表的 post_id 都在 posts.csv 里",
              all(r["post_id"] in ids for r in ov), f"{len(ov)} 条")

    print("隐私")
    phone, wx, school, at = privacy_hits(posts)
    check("全部字段无 11 位手机号", phone == 0, f"{phone} 处" if phone else "")
    check("全部字段无微信号 / QQ 号", wx == 0, f"{wx} 处" if wx else "")
    check("正文无具体校名（不依赖生成脚本）", not school,
          f"{len(school)} 处：{'、'.join(sorted(set(school))[:3])}" if school else "")
    check("@ 提及都已替换成 @某人", not at,
          f"{len(at)} 处：{'、'.join(sorted(set(at))[:3])}" if at else "")
    ep = DATA / "eval_120.csv"
    if ep.exists():
        erows = list(csv.DictReader(open(ep, encoding="utf-8-sig")))
        ephone, ewx, eschool, eat = privacy_hits(erows)
        check("eval_120.csv 同样无手机号 / 微信号 / 校名 / @ 残留",
              ephone + ewx == 0 and not eschool and not eat,
              f"手机号 {ephone}、微信/QQ {ewx}、校名 {len(eschool)}、@ {len(eat)}")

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
        check("严重度混淆矩阵合计 = 复核样本数",
              sum(sum(r) for r in E["severity"]["confusion"]) == E["severity"]["n"])
        check("严重度评估口径齐全",
              all(k in E["severity"] for k in ("accuracy", "qwk", "severe")))

    print("数据指纹")
    mp = DATA / "manifest.json"
    if not mp.exists():
        check("data/manifest.json 存在（缺了就跑 python code/manifest.py）", False)
    else:
        MF = json.load(open(mp, encoding="utf-8"))
        files, fp = manifest.collect()
        check("manifest 登记的文件正好是六份", set(MF.get("files", {})) == set(files),
              f"{len(MF.get('files', {}))} 份")
        for k in sorted(files):
            g = MF.get("files", {}).get(k, {})
            same = (g.get("sha256") == files[k]["sha256"] and g.get("bytes") == files[k]["bytes"]
                    and g.get("rows") == files[k].get("rows"))
            check(f"{k} 与 manifest.json 一致", same)
        check("合并指纹与 manifest.json 一致",
              MF.get("fingerprint") == fp and MF.get("short") == fp[:8],
              f"页脚应显示 {fp[:8]}")

    print("仓库")
    if (BASE / ".git").exists():
        r0 = subprocess.run(["git", "ls-files", "--", "data/raw"], cwd=BASE,
                            capture_output=True, text=True)
        if r0.returncode == 0:
            check("data/raw/ 未被 git 跟踪（含作者昵称的原始件不进仓库）",
                  r0.stdout.strip() == "")
        r1 = subprocess.run(["git", "ls-files", "--", "data/posts_fake_1200.csv",
                             "data/real_posts.csv"], cwd=BASE, capture_output=True, text=True)
        if r1.returncode == 0:
            check("中间数据文件（real_posts.csv、posts_fake_1200.csv）未被跟踪",
                  r1.stdout.strip() == "")

    print()
    print("全部通过" if ok else "有不一致，先修好再提交")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

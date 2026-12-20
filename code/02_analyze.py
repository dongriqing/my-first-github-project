# -*- coding: utf-8 -*-
"""
02_analyze.py
把 data/posts.csv 算成 data/stats.json，供 app.py 直接读取。
图表要用到的数字都在这里算完，app.py 只负责画。

数据口径：全部可用的笔记（自述 + 待核，正文够长）。
做时间序列时只取最近 12 个完整月，更早的和当月未满月的只计入总量、不画趋势。
"""
import os
import json
import random
import re
from collections import Counter
from datetime import datetime

import pandas as pd
import jieba
import jieba.posseg as pseg

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")

df = pd.read_csv(os.path.join(DATA, "posts.csv"))
N_IN = len(df)
# 初标判为"无关"的是引流、营销、文案合集，按标注手册第五节剔除，不进五类统计
df = df[df["label"] != "无关"].copy()
EXCLUDED = N_IN - len(df)
df["dt"] = pd.to_datetime(df["publish_time"])
df["ym"] = df["dt"].dt.strftime("%Y-%m")

LABELS = ["直接说情绪", "说身体", "自嘲和反讽", "和别人比", "求助或告别"]

# 近 12 个完整月，用来画趋势（当月只有几天，不算完整月）
END = df["dt"].max().to_period("M") - 1
MONTHS = [str(p) for p in pd.period_range(END - 11, END, freq="M")]
MLABEL = {m: m[2:].replace("-", "/") for m in MONTHS}      # 25/12、26/01 …

trend = df[df["ym"].isin(MONTHS)]

# ---------------------------------------------------------------- 基础

n = len(df)
kpi = {
    "notes": n,
    "months": len(MONTHS),
    "trend_notes": int(len(trend)),
    "avg_len": round(df["char_len"].mean(), 1),
    "median_len": int(df["char_len"].median()),
    "img_share": round(df["has_image"].mean() * 100, 1),
    "crisis": int(df["is_crisis"].sum()),
    "crisis_pct": round(df["is_crisis"].mean() * 100, 2),
    "sev3_pct": round((df["severity"] == 3).mean() * 100, 1),
    "like_median": int(df["like_count"].median()),
    "span": f'{df["dt"].min():%Y-%m-%d} 至 {df["dt"].max():%Y-%m-%d}',
}

label_share = []
for l in LABELS:
    c = int((df["label"] == l).sum())
    label_share.append({"label": l, "n": c, "pct": round(c / n * 100, 1)})
label_share.sort(key=lambda x: -x["n"])

# 与常规量表核心条目的覆盖对照（报告 2.1 命题一）
covered = sum(x["n"] for x in label_share if x["label"] == "直接说情绪")
kpi["scale_covered_pct"] = round(covered / n * 100, 1)

# ---------------------------------------------------------------- 月度序列

month_series = []
for m in MONTHS:
    sub = trend[trend["ym"] == m]
    month_series.append({
        "month": m,
        "label": MLABEL[m],
        "total": int(len(sub)),
        "by_label": {l: int((sub["label"] == l).sum()) for l in LABELS},
        "sev_mean": round(float(sub["severity"].mean()), 2) if len(sub) else 0,
        "crisis": int(sub["is_crisis"].sum()),
        "heavy_pct": round(float((sub["severity"] == 3).mean() * 100), 1) if len(sub) else 0,
        "len_mean": round(float(sub["char_len"].mean()), 1) if len(sub) else 0,
    })

# 最后两个月 vs 前两个月
delta = []
for l in LABELS:
    last = sum(r["by_label"][l] for r in month_series[-2:])
    prev = sum(r["by_label"][l] for r in month_series[-4:-2])
    pct = round((last - prev) / prev * 100, 1) if prev else 0
    delta.append({"label": l, "last": last, "prev": prev, "pct": pct})

# ---------------------------------------------------------------- 热力图

heat_ml = {"months": [MLABEL[m] for m in MONTHS], "labels": LABELS, "matrix": []}
for l in LABELS:
    heat_ml["matrix"].append([r["by_label"][l] for r in month_series])

days = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
df["wd"] = df["dt"].dt.weekday
wd_m = [[int(((df["wd"] == i) & (df["label"] == l)).sum()) for i in range(7)] for l in LABELS]
wd_pct = [[round(v / max(sum(row), 1) * 100) for v in row] for row in wd_m]
heat_wd = {"days": days, "labels": LABELS, "matrix": wd_m, "pct": wd_pct}

# ---------------------------------------------------------------- 词频

STOP = set("""
的 了 是 我 也 就 在 有 和 都 不 你 她 他 这 那 一个 什么 还 会 又 到 说 上 去 里
很 但 没 没有 地 得 着 过 自己 我们 你们 他们 现在 时候 感觉 觉得 真的 好像 已经
一直 知道 因为 所以 但是 而且 然后 就是 一点 有点 其实 还是 可以 这样 那样 不是
如果 后来 今天 昨天 明天 别人 事情 东西 一些 这个 那个 一下 起来 出来 下来
有时候 突然 发生 进去 不肯 要死 摆在 过得 很久没 没什么 小时 根本 不该 没事 奇怪 提前 可能 开始 之后 之前 以后 以前 一样 这种 那么 这么 多少
情绪 不想 不会 大家 时间 生活 学校 喜欢 我会 还有 不用 方法 状态 感受 什么样 现在 真的吗
""".split())

KEEP = ("n", "v", "a", "i", "l")   # 名词、动词、形容词、成语、习用语

for _w in ["内耗", "躯体化", "保研", "绩点", "期末周", "情绪价值", "上岸", "延毕",
           "自习室", "宿舍关系", "空心病", "精神内耗"]:
    jieba.add_word(_w)


def words_of(texts):
    c = Counter()
    for t in texts:
        for item in pseg.cut(str(t)):
            w, flag = item.word.strip(), item.flag
            if len(w) < 2 or w in STOP or not flag.startswith(KEEP):
                continue
            if re.fullmatch(r"[\d\W_a-zA-Z]+", w):
                continue
            c[w] += 1
    return c


# 原话池：先去掉危机条目（危机只做群体计数，不指向任何一条原话），
# 再去掉成人/家长、文案科普和职场线索（一眼能看出不是学生自述或不是本人倾诉），
# 且必须是第一人称（含“我”）。优先取带校园语境的帖子；小类不够 6 条时退回不要求校园词。
# 最后在池内按固定随机种子抽 6 条，不按严重度或点赞挑，避免默认偏向重度。
QUOTE_DROP = re.compile(
    r"宝宝|孩子|女儿|儿子|备孕|怀孕|孕期|月子|婆婆|公公|老公|老婆|"
    r"家长会|中考|幼儿园|小学|辅导作业|产检|奶粉|尿不湿|房贷|车贷|相亲|"
    r"宝妈|带娃|育儿|答疑|无偿|博主|私信|橱窗|报名|"
    r"主管|老板|公司|上班|下班|工位|工资|绩效|同事|领导|裁员|离职|写字楼|加班|职场|"
    r"关注|点开|主页|留言|评论区|接单|好物|公众号|直播|资料|免费领|领取|链接|"
    r"方法|技巧|建议|指南|攻略|教你|亲测|推荐|合集|文案|心理学|概念|科普|干货|"
    r"码住|收藏|愿你|希望你|姐妹们|宝子|家人们|宝宝们|朋友们|同学们|成年人|我们每天|"
    r"如果你也|其实你|你会发现|记住|分享|这篇|我想说|但我想说|解决|治愈|观点|欢迎|投稿|"
    r"演唱会|综艺|明星|粉丝|爱豆|追星|颁奖|电视剧|电影|歌曲"
)
SCHOOL = re.compile(
    r"大学|学院|学校|宿舍|室友|舍友|辅导员|保研|考研|考公|期末|挂科|绩点|学分|"
    r"上课|教室|图书馆|食堂|社团|学生会|大[一二三四]|研[一二三]|高[一二三]|高中|初中|"
    r"班主任|作业|论文|导师|答辩|实习|秋招|春招|校招|专业|课程|考试|成绩|同桌|同学|"
    r"班里|班级|大一|大二|大三|大四|研究生|读研|读博|毕业"
)

topic_detail = {}
for _i, l in enumerate(LABELS):
    sub = df[df["label"] == l]
    c = words_of(sub["text"])
    top = [{"w": w, "n": k} for w, k in c.most_common(26)]
    sev = [int((sub["severity"] == i).sum()) for i in (1, 2, 3)]
    base = sub[(sub["is_crisis"] == 0)
               & (sub["text"].str.contains("我", regex=False, na=False))
               & (~sub["text"].str.contains(QUOTE_DROP, regex=True, na=False))]
    school = base[base["text"].str.contains(SCHOOL, regex=True, na=False)]
    pool = school if len(school) >= 6 else base
    rng = random.Random(20261216 + _i)
    idxs = list(pool.index)
    rng.shuffle(idxs)
    q, seen = [], set()
    for idx in idxs:
        r = pool.loc[idx]
        t = str(r["text"]).replace("\n", " ")
        t = t if len(t) <= 62 else t[:62] + "…"
        key = t[:14]
        if key in seen:
            continue
        seen.add(key)
        q.append({"t": t, "sev": int(r["severity"]), "crisis": int(r["is_crisis"]),
                  "len": int(r["char_len"])})
        if len(q) >= 6:
            break
    topic_detail[l] = {
        "n": int(len(sub)),
        "words": top,
        "sev": sev,
        "heavy_pct": round(sev[2] / len(sub) * 100, 1) if len(sub) else 0,
        "quotes": q,
        "quotes_pool": int(len(pool)),
        "month": [r["by_label"][l] for r in month_series],
        "avg_len": round(float(sub["char_len"].mean()), 1) if len(sub) else 0,
        "crisis": int(sub["is_crisis"].sum()),
    }

# ---------------------------------------------------------------- 危机线

crisis_monthly = [{"month": r["month"], "label": r["label"], "n": r["crisis"]}
                  for r in month_series]
crisis_detail = {
    "total": int(df["is_crisis"].sum()),
    "by_label": {l: int(((df["label"] == l) & (df["is_crisis"] == 1)).sum()) for l in LABELS},
    "peak_month": max(crisis_monthly, key=lambda x: x["n"])["label"],
    "peak_n": max(x["n"] for x in crisis_monthly),
}

CRAWL_META = os.path.join(DATA, "crawl_meta.json")
crawled = n
if os.path.exists(CRAWL_META):
    crawled = json.load(open(CRAWL_META, encoding="utf-8")).get("crawled", n)

stats = {
    "meta": {
        "crawled": crawled,
        "title": "大学生在小红书上的情绪表达",
        "sub": f"从日常抱怨到危机求助 · {n} 条笔记观察",
        "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "data_note": f"{n} 条公开笔记（{df['dt'].min():%Y-%m-%d} 至 {df['dt'].max():%Y-%m-%d}），已脱敏",
        "trend_note": (f"时间序列取近 12 个完整月（{MONTHS[0]} 至 {MONTHS[-1]}，{len(trend)} 条）；"
                       f"更早的月份条数太少，当月还没过完，这 {n - len(trend)} 条只计入总量，不画趋势。"),
        "n": n,
        "n_in": N_IN,
        "excluded": int(EXCLUDED),
    },
    "kpi": kpi,
    "label_share": label_share,
    "month_series": month_series,
    "delta": delta,
    "heat_ml": heat_ml,
    "heat_wd": heat_wd,
    "topic_detail": topic_detail,
    "crisis": {"monthly": crisis_monthly, **crisis_detail},
}

out = os.path.join(DATA, "stats.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(stats, f, ensure_ascii=False)

print("已写入", out)
print("总量", n, "趋势段", len(trend))
print(json.dumps(label_share, ensure_ascii=False))
print("重度占比", kpi["sev3_pct"], "% / 危机", kpi["crisis"], "条")
print("月度条数", [(r["label"], r["total"]) for r in month_series])

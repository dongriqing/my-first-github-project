# -*- coding: utf-8 -*-
"""
情绪笔记 · 大学生在小红书上的情绪表达观察
课程个人项目 / Streamlit 应用入口
"""
import json
import re
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="情绪笔记 · 小红书情绪表达观察",
                   page_icon="🪺", layout="wide")

BASE = Path(__file__).parent
DATA = BASE / "data"

LABELS = ["直接说情绪", "说身体", "自嘲和反讽", "和别人比", "求助或告别"]
COLORS = {
    "直接说情绪": "#c2543f",
    "说身体": "#bf8f2a",
    "自嘲和反讽": "#6c6ba8",
    "和别人比": "#3a7d8c",
    "求助或告别": "#8c2f39",
}
FONT = "Microsoft YaHei, PingFang SC, Noto Sans CJK SC, sans-serif"
INK = "#1c1b19"
MUTED = "#77736d"
GRID = "#ece7db"
SEV_COLORS = ["#d9cfb8", "#c08a63", "#8c2f39"]


@st.cache_data
def load_all():
    posts = pd.read_csv(DATA / "posts.csv")
    posts["dt"] = pd.to_datetime(posts["publish_time"])
    posts = posts[posts["label"] != "无关"].reset_index(drop=True)
    stats = json.load(open(DATA / "stats.json", encoding="utf-8"))
    meta = json.load(open(DATA / "crawl_meta.json", encoding="utf-8"))
    ev = None
    p = DATA / "eval.json"
    if p.exists():
        ev = json.load(open(p, encoding="utf-8"))
    return posts, stats, meta, ev


df, S, M, EV = load_all()

# 展示原话时先滤掉一眼能看出不是学生自述的（育儿、答疑、引流），
# 规则判不准的少量漏网帖仍在统计里，页面上说明这一点
DISPLAY_DROP = "宝宝|孩子|女儿|儿子|中考|答疑|无偿|博主|私信|橱窗|报名"
df_show = df[~df["text"].str.contains(DISPLAY_DROP, regex=True, na=False)]
k = S["kpi"]
GEN = S["meta"]["generated"]
N = k["notes"]
CRAWLED = M.get("crawled", N)
PER_BATCH = M.get("per_batch", [])
CS = M.get("class_stat", {})


def rgba(hexs, a=1.0):
    h = hexs.lstrip("#")
    return f"rgba({int(h[0:2],16)},{int(h[2:4],16)},{int(h[4:6],16)},{a})"


def base_layout(fig, height=380, **kw):
    fig.update_layout(
        height=height, font=dict(family=FONT, size=12, color=INK),
        margin=dict(l=10, r=10, t=30, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(font=dict(family=FONT, size=12)), **kw)
    if "showlegend" not in kw:
        fig.update_layout(showlegend=False)
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont=dict(color=MUTED, size=11))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont=dict(color=MUTED, size=11))
    return fig


def card(title, value, desc, color):
    st.markdown(
        f"<div style='border-left:3px solid {color};padding:4px 0 4px 12px;"
        f"margin-bottom:6px;min-height:118px'>"
        f"<div style='font-size:12px;color:{MUTED};letter-spacing:.04em'>{title}</div>"
        f"<div style='font-size:24px;font-weight:600;color:{INK};line-height:1.35'>{value}</div>"
        f"<div style='font-size:12.5px;color:{MUTED};line-height:1.75'>{desc}</div></div>",
        unsafe_allow_html=True)


# ---------------------------------------------------------------- 侧栏
with st.sidebar:
    st.markdown("### 情绪笔记")
    st.caption(f"大学生在小红书上的情绪表达\n\n{N} 条笔记 · 近 12 个月走势")
    page = st.radio("看哪一块", ["① 总览", "② 主题", "③ 节律", "④ 方法与数据"],
                    label_visibility="collapsed")
    st.divider()
    st.caption(S["meta"]["data_note"] + "。入库时已替换用户名、学校、地名，"
               "危机信号只在群体层面计数。")
    st.divider()
    st.caption("**如果你正在难受**")
    st.caption("全国心理援助热线 12356\n\n校心理中心工作日可预约")
    st.caption(f"<span style='font-size:11px;color:{MUTED}'>数据更新于 {GEN}</span>",
               unsafe_allow_html=True)

# ---------------------------------------------------------------- ① 总览
if page.startswith("①"):
    st.markdown("## 大学生在小红书上的情绪表达")
    st.markdown(
        f"<div style='font-size:14px;color:{MUTED};line-height:1.9;margin-top:-6px'>"
        f"从 {CRAWLED} 条公开笔记里整理出 {N} 条第一人称的情绪记录，"
        f"看他们用什么方式说难受、哪一种说法里藏着更重的信号。"
        f"时间跨度 {k['span']}。</div>", unsafe_allow_html=True)
    st.write("")

    help_row = S["topic_detail"]["求助或告别"]
    base_row = S["topic_detail"]["直接说情绪"]
    off = round(100 - k["scale_covered_pct"], 1)
    c1, c2, c3 = st.columns(3)
    with c1:
        card("命题一 · 说法够不够宽",
             f"{k['scale_covered_pct']}% 是直接说情绪",
             f"其余 {off}% 靠身体、反讽、比较和求助来说，"
             f"量表只问得到前一类。",
             COLORS["直接说情绪"])
    with c2:
        card("命题二 · 重不重看哪一类",
             f"{k['crisis']} 条危机信号",
             f"全在“求助或告别”这 {help_row['n']} 条里；"
             f"直接说情绪 {base_row['n']} 条一条没有。",
             COLORS["求助或告别"])
    with c3:
        peak = max(S["month_series"], key=lambda d: d["total"])
        prev = S["month_series"][-2]["total"]
        card("命题三 · 曲线能不能读",
             f"11 月 {peak['total']} 条",
             f"是上月的 {peak['total']/max(prev,1):.1f} 倍。抓取集中在 11 月下旬到 12 月中旬，"
             "搜索按最新排序，峰是采集造成的。曲线只看结构，不读高低。",
             COLORS["和别人比"])

    st.divider()
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("笔记总量", f"{N:,} 条")
    c2.metric("平均正文", f"{k['avg_len']} 字")
    c3.metric("重度表达", f"{k['sev3_pct']}%")
    c4.metric("含危机信号", f"{k['crisis']} 条")
    c5.metric("中位点赞", f"{k['like_median']:,}")
    st.caption(f"样本 {N} 条（自述与待核，正文不少于 15 字），时间 {k['span']}。"
               f"{S['meta']['trend_note']}")

    ws = pd.DataFrame(S["month_series"])
    left, right = st.columns([1.55, 1])

    with left:
        st.markdown("**每月笔记量 · 按说法拆分**")
        fig = go.Figure()
        for l in LABELS:
            fig.add_trace(go.Scatter(
                x=ws["label"], y=[d[l] for d in ws["by_label"]],
                name=l, mode="lines", stackgroup="one",
                line=dict(width=0.6, color=COLORS[l]), fillcolor=COLORS[l],
                hovertemplate=f"{l}<br>%{{x}}：%{{y}} 条<extra></extra>"))
        base_layout(fig, height=400, showlegend=True,
                    legend=dict(orientation="h", y=-0.16, font=dict(size=11)))
        st.plotly_chart(fig, width="stretch")
        st.caption(f"{int(GEN[5:7])} 月还没过完，不足一个完整月，不计入趋势窗口；"
                   f"横轴这 {len(ws)} 个月是最近 12 个完整月。")

    with right:
        st.markdown("**五类说法的占比**")
        share = pd.DataFrame(S["label_share"]).sort_values("pct")
        fig = go.Figure(go.Bar(
            x=share["pct"], y=share["label"], orientation="h",
            marker_color=[COLORS[l] for l in share["label"]],
            text=[f"{p}%" for p in share["pct"]], textposition="outside",
            hovertemplate="%{y}：%{x}%（%{customdata} 条）<extra></extra>",
            customdata=share["n"]))
        fig.update_xaxes(range=[0, share["pct"].max() * 1.3], showgrid=True, gridcolor=GRID)
        base_layout(fig, height=248)
        st.plotly_chart(fig, width="stretch")

        st.markdown("**五类里重度的占比**")
        hp = pd.DataFrame([{"label": l, "pct": S["topic_detail"][l]["heavy_pct"],
                            "n": S["topic_detail"][l]["n"]} for l in LABELS]).sort_values("pct")
        fig = go.Figure(go.Bar(
            x=hp["pct"], y=hp["label"], orientation="h",
            marker_color=[COLORS[l] for l in hp["label"]],
            text=[f"{v}%" for v in hp["pct"]], textposition="outside",
            hovertemplate="%{y}：重度 %{x}%（n=%{customdata}）<extra></extra>",
            customdata=hp["n"]))
        fig.update_xaxes(range=[0, max(hp["pct"].max() * 1.45, 22)],
                         showgrid=True, gridcolor=GRID)
        base_layout(fig, height=248)
        st.plotly_chart(fig, width="stretch")
        _hr = S["topic_detail"]["求助或告别"]
        st.caption("重度＝出现“撑不下去”“没有意义”“想消失”，或写明持续两周以上没有好转。"
                   f"“求助或告别”只有 {_hr['n']} 条，{_hr['heavy_pct']}% 这个比例的分母很小。")

    st.divider()
    a, b = st.columns([1.4, 1])
    with a:
        st.markdown("**情绪强度 · 均值与重度占比**")
        sev = [d["sev_mean"] for d in S["month_series"]]
        heavy = [d["heavy_pct"] for d in S["month_series"]]
        fig = go.Figure()
        fig.add_trace(go.Bar(x=ws["label"], y=heavy, name="重度占比(%)",
                             marker_color="#e0cdb4",
                             hovertemplate="%{x} 重度 %{y}%<extra></extra>"))
        fig.add_trace(go.Scatter(x=ws["label"], y=sev, name="平均严重度",
                                 mode="lines+markers", line=dict(color="#8c2f39", width=2.2),
                                 marker=dict(size=6), yaxis="y2",
                                 hovertemplate="%{x} 均值 %{y:.2f}<extra></extra>"))
        base_layout(fig, height=330, showlegend=True,
                    legend=dict(orientation="h", y=1.1, font=dict(size=11)))
        fig.update_xaxes(tickmode="array", tickvals=list(ws["label"])[::2])
        smin, smax = min(sev), max(sev)
        pad = max(0.08, (smax - smin) * 0.35)
        fig.update_layout(yaxis=dict(title="重度占比 %", gridcolor=GRID),
                          yaxis2=dict(title="平均严重度", overlaying="y", side="right",
                                      showgrid=False,
                                      range=[round(smin - pad, 2), round(smax + pad, 2)],
                                      tickformat=".2f"))
        st.plotly_chart(fig, width="stretch")
    with b:
        st.markdown("**这三个数怎么读**")
        top = peak
        st.markdown(
            f"一，{N} 条里 {top['total']} 条落在最右那个月，往前每个月只有十几到几十条。"
            f"这是检索按最新排序的结果，不是那一个月大家突然更难受。\n\n"
            f"二，“直接说情绪”占 {k['scale_covered_pct']}%，是问卷题项能问到的部分；"
            f"另外四类合计 {off}%，问卷问不到，也是这个题目想补上的缺口。\n\n"
            f"三，重度表达集中在“求助或告别”一类（{help_row['heavy_pct']}%），"
            f"是“直接说情绪”（{base_row['heavy_pct']}%）的好几倍。真正写下“有人能说说话”的人，"
            f"往往已经拖了一段时间。")

# ---------------------------------------------------------------- ② 主题
elif page.startswith("②"):
    st.markdown("## 五类说法各自长什么样")
    st.caption("选一类，看它的走势、用词和原话。判定顺序写在仓库的标注手册里，"
               "同一段话按顺序问，问到哪一步“是”就停下来。")

    cur = st.radio("选一类", LABELS, horizontal=True, label_visibility="collapsed")
    d = S["topic_detail"][cur]
    c = COLORS[cur]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("这一类共", f"{d['n']} 条")
    c2.metric("占全部样本", f"{d['n']/N*100:.1f}%")
    c3.metric("平均长度", f"{d['avg_len']} 字")
    c4.metric("含危机信号", f"{d['crisis']} 条")

    if d["n"] < 30:
        st.caption(f"这一类只有 {d['n']} 条，下面所有比例都只当量级看，不要当结论。")

    left, right = st.columns([1, 1])
    with left:
        st.markdown(f"**{cur} · 每月条数**")
        fig = go.Figure(go.Scatter(
            x=[r["label"] for r in S["month_series"]], y=d["month"], mode="lines+markers",
            line=dict(color=c, width=2.2), marker=dict(size=6),
            fill="tozeroy", fillcolor=rgba(c, 0.12),
            hovertemplate="%{x}：%{y} 条<extra></extra>"))
        base_layout(fig, height=250)
        fig.update_xaxes(tickmode="array",
                         tickvals=[r["label"] for r in S["month_series"]][::2])
        st.plotly_chart(fig, width="stretch")

        st.markdown("**严重程度分布**")
        fig = go.Figure(go.Bar(
            x=["轻度", "中度", "重度"], y=d["sev"], marker_color=SEV_COLORS,
            text=[f"{v}" for v in d["sev"]], textposition="outside",
            hovertemplate="%{x}：%{y} 条<extra></extra>"))
        base_layout(fig, height=230)
        st.plotly_chart(fig, width="stretch")

    with right:
        st.markdown("**这一类的常见用词**")
        w = pd.DataFrame(d["words"][:12]).sort_values("n")
        fig = go.Figure(go.Bar(
            x=w["n"], y=w["w"], orientation="h", marker_color=c,
            text=w["n"], textposition="outside",
            hovertemplate="%{y}：出现 %{x} 次<extra></extra>"))
        fig.update_xaxes(showgrid=True, gridcolor=GRID, range=[0, w["n"].max() * 1.2])
        base_layout(fig, height=330)
        st.plotly_chart(fig, width="stretch")

        tot = sum(d["sev"]) or 1
        sev3 = d["sev"][2] / tot * 100
        st.caption(f"这一类的重度表达占 {sev3:.1f}%，总体是 {k['sev3_pct']}%，"
                   f"{'高' if sev3 > k['sev3_pct'] else '低'}"
                   f"{abs(sev3 - k['sev3_pct']):.1f} 个百分点。")

    st.divider()
    h1, h2 = st.columns([3, 1])
    h1.markdown("**这一类的几条原话**")
    h1.caption("已删去用户名、校名、地名与人名；只作群体观察，不作个体判断。")
    with h2:
        if st.button("换一批", width="stretch"):
            st.session_state["seed"] = st.session_state.get("seed", 0) + 1
    seed = st.session_state.get("seed", 0)

    pool = df_show[df_show["label"] == cur]
    if seed:
        pool = pool.sample(frac=1, random_state=seed).head(6)
    quotes = [q for q in d["quotes"] if not re.search(DISPLAY_DROP, q["t"])]
    if seed:
        quotes = [{"t": t[:62] + ("…" if len(t) > 62 else ""), "sev": int(s),
                   "crisis": int(cr), "len": int(ln)}
                  for t, s, cr, ln in zip(pool["text"], pool["severity"],
                                          pool["is_crisis"], pool["char_len"])]
    cols = st.columns(2)
    for i, q in enumerate(quotes[:6]):
        with cols[i % 2]:
            tag = "　·　含危机信号" if q["crisis"] else ""
            st.markdown(
                f"> {q['t']}\n>\n> <span style='color:{MUTED};font-size:12px'>"
                f"严重度 {q['sev']}　{q['len']} 字{tag}</span>",
                unsafe_allow_html=True)

    with st.expander("从全部样本里随机看五条"):
        st.caption("随机抽的，抽之前先滤掉明显的育儿帖和答疑帖；"
                   "规则做不到全对，偶尔仍会碰到不相关的，那也是样本的一部分。")
        if st.button("再抽一次"):
            st.session_state["seed_all"] = st.session_state.get("seed_all", 0) + 3
        sa = st.session_state.get("seed_all", 1)
        for t, lb, s, ln in zip(*(df_show.sample(5, random_state=sa)[c2]
                                  for c2 in ["text", "label", "severity", "char_len"])):
            st.markdown(f"> {str(t)[:70]}\n>\n> <span style='color:{MUTED};font-size:12px'>"
                        f"{lb}　严重度 {s}　{ln} 字</span>", unsafe_allow_html=True)

# ---------------------------------------------------------------- ③ 节律
elif page.startswith("③"):
    st.markdown("## 什么时候写，哪一类在动")
    st.caption("把月份、星期和主题交叉起来看，比只看总数更容易看出结构。")

    left, right = st.columns([1.15, 1])
    with left:
        st.markdown("**月份 × 主题**")
        hw = S["heat_ml"]
        fig = go.Figure(go.Heatmap(
            z=hw["matrix"], x=hw["months"], y=hw["labels"],
            text=[[str(v) for v in row] for row in hw["matrix"]], texttemplate="%{text}",
            textfont=dict(size=11, family=FONT),
            colorscale=[[0, "#f5f1e8"], [1, "#7d2a33"]],
            hovertemplate="%{y} · %{x}：%{z} 条<extra></extra>",
            colorbar=dict(title="条数", thickness=10, len=0.7)))
        base_layout(fig, height=340)
        fig.update_xaxes(tickangle=-45, tickfont=dict(size=10))
        st.plotly_chart(fig, width="stretch")

    with right:
        st.markdown("**危机信号 · 每月条数**")
        cw = pd.DataFrame(S["crisis"]["monthly"])
        fig = go.Figure(go.Bar(
            x=cw["label"], y=cw["n"], marker_color="#8c2f39",
            text=cw["n"], textposition="outside",
            hovertemplate="%{x}：%{y} 条<extra></extra>"))
        base_layout(fig, height=340)
        st.plotly_chart(fig, width="stretch")

        cs = S["crisis"]
        st.caption(f"全部 {cs['total']} 条带危机信号，占 {k['crisis_pct']}%；"
                   f"最多的是 {cs['peak_month']}（{cs['peak_n']} 条），那正是集中采集的月份。"
                   f"这里只做群体计数，不能用来判断任何一个人。")

    st.divider()
    st.markdown("**星期 × 主题**")
    hwd = S["heat_wd"]
    fig = go.Figure(go.Heatmap(
        z=hwd["pct"], x=hwd["days"], y=hwd["labels"],
        text=[[f"{v}%" for v in row] for row in hwd["pct"]], texttemplate="%{text}",
        textfont=dict(size=11, family=FONT),
        customdata=hwd["matrix"],
        colorscale=[[0, "#fbf9f4"], [1, "#3f4b6e"]],
        hovertemplate="%{y} · %{x}：%{customdata} 条，占本类 %{z}%<extra></extra>",
        colorbar=dict(title="行内占比 %", thickness=10, len=0.7)))
    base_layout(fig, height=300)
    st.plotly_chart(fig, width="stretch")
    _hn = S["topic_detail"]["求助或告别"]["n"]
    _bn = S["topic_detail"]["直接说情绪"]["n"]
    _wd_tot = [sum(col) for col in zip(*hwd["matrix"])]
    _help_row = hwd["matrix"][hwd["labels"].index("求助或告别")]
    st.caption(f"每行内部算占比，才能把 {_hn} 条的“求助或告别”和 {_bn} 条的“直接说情绪”放在一起看。"
               "发布时间只精确到天，小时是补的，所以不做小时分析。星期是可靠的："
               f"全样本在周末反而略少（周六 {_wd_tot[5]}、周日 {_wd_tot[6]}，"
               f"工作日 {min(_wd_tot[:5])} 到 {max(_wd_tot[:5])}），"
               f"但“求助或告别”这一类有 {_help_row[5]} 条落在周六，"
               f"占这一类的 {round(_help_row[5] / max(_hn, 1) * 100)}%——"
               f"这是这一类自己的形状，不是全样本的规律，{_hn} 条的样本只当线索看。")

    st.divider()
    st.markdown(f"**这批评分是怎么来的：{len(PER_BATCH)} 轮采集**")
    bd = pd.DataFrame(PER_BATCH)
    if len(bd):
        bd = bd.rename(columns={"batch": "批次", "kw_n": "关键词", "n": "抓到",
                                "self": "自述", "self_pct": "自述率 %", "top_kw": "命中最多的词"})
        bd["命中最多的词"] = bd["命中最多的词"].map(lambda x: "、".join(x))
        st.dataframe(bd[["批次", "关键词", "抓到", "自述", "自述率 %", "命中最多的词"]],
                     width="stretch", hide_index=True,
                     height=min(35 * len(bd) + 38, 720))
    st.caption(f"合计 {CRAWLED} 条。前两轮用的关键词偏抽象（失眠、内耗、期末），"
               f"撞上教辅和科普的多，自述率只有五成；后面换成带具体处境的说法"
               f"（我妈打电话我不敢接、室友一句话我就想哭），自述率才稳在六成以上。")

# ---------------------------------------------------------------- ④ 方法与数据
else:
    st.markdown("## 数据怎么来的，能说到哪一步")
    st.caption("这一页是给要看数字来源的人准备的。看板上的每个数都能从 data/posts.csv 一步步算回来。")

    st.markdown("**一 · 从抓取到入库**")
    steps = [
        ("抓", f"{CRAWLED} 条",
         "接管已登录的浏览器，按关键词搜，逐条点开笔记读正文后存下；"
         "每条之间停 6 到 9 秒，不并发、不刷接口。"),
        ("筛", f"{CS.get('自述', 0) + CS.get('待核', 0)} 条",
         "只留第一人称讲自己感受的（自述）和规则判不准的（待核）；"
         "剔掉教辅真题、影视追剧、营销科普、育儿帖。"),
        ("清", f"{S['meta']['n_in']} 条",
         "去掉话题标签残留和不足 15 字的纯标签帖，按笔记编号去重，"
         "再做脱敏，写成 posts.csv。"),
        ("定", f"{N} 条",
         f"按标注手册判五类、严重度和危机信号；判为引流的 {S['meta'].get('excluded', 0)} 条剔除，不进统计。"),
    ]
    cols = st.columns(4)
    for col, (tag, num, desc) in zip(cols, steps):
        with col:
            card(tag, num, desc, MUTED)

    st.write("")
    left, right = st.columns([1.1, 1])
    with left:
        st.markdown("**五类的判定顺序**")
        st.markdown(
            "一，有没有指向结束、告别、求救的话 → 求助或告别\n\n"
            "二，是不是拿自己开玩笑、说反话 → 自嘲和反讽\n\n"
            "三，身体是不是叙述主体 → 说身体\n\n"
            "四，有没有具体的比较对象（室友保研了、同学拿了国奖） → 和别人比\n\n"
            "五，以上都不是，直接讲自己的情绪 → 直接说情绪")
        st.caption("问到哪一步“是”就停下来，不往下走。完整判据和边界案例在 code/标注手册.md。")
    with right:
        st.markdown("**严重程度与危机信号**")
        st.markdown(
            "严重程度看功能受损，不看情绪词有多重：还上得了课是轻度；"
            "已经连续失眠、旷课、作业交不上是中度；出现“撑不下去”“没有意义”"
            "或写明两周以上没有好转是重度。\n\n"
            "危机信号单独一项，只认四种：明确说到死或消失、交代后事、告别语、直接求助。"
            "抱怨累、说想休学不算。这一项只在群体层面计数，不落到任何一条笔记，也不做个体预警。")

    st.divider()
    st.markdown("**二 · 标注准不准**")
    if EV:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("人工复核样本", f"{EV['n']} 条")
        c2.metric("五类宏平均 F1", f"{EV['macro_f1_5_kept']:.2f}")
        c3.metric("Cohen's Kappa", f"{EV['kappa_5_kept']:.2f}")
        c4.metric("危机召回 / 精确", f"{EV['crisis']['recall']:.2f} / {EV['crisis']['precision']:.2f}")

        pc = pd.DataFrame([{"类别": l, "F1": v["f1"], "样本": v["support"]}
                           for l, v in EV["per_class"].items()]).sort_values("F1", ascending=False)
        st.dataframe(pc, hide_index=True, width="stretch")
        st.caption(
            f"做法：分层抽 {EV['n']} 条，人工逐条判一遍，再和规则的结果对。"
            f"其中 {EV['n_noise']} 条人工认为根本不该入库（引流、文案合集、亲子、教辅），"
            f"这属于上游筛选的问题，所以五类的 F1 只在人工认为该入库的 {EV['n_kept']} 条上算。"
            f"“直接说情绪”这类 F1 到 0.79，因为样本多；反讽 4 条、求助 4 条，"
            f"F1 只有零点几，小类别上规则不稳。危机信号人工只判出 2 条，"
            f"召回 0.5，说明关键词式判定会漏，这一项只能当粗略下界看。")
        st.caption("复算：python code/04_eval.py")

    st.divider()
    st.markdown("**三 · 偏在哪**")
    b1, b2, b3, b4 = st.columns(4)
    b1.markdown("**关键词决定看见什么**\n\n用第一人称的说法去搜，搜到的自然是愿意直接说出口的人。"
                "只发图不发字的那部分，进不来。")
    b2.markdown("**时点偏差**\n\n搜索默认按最新排序，抓的时候近几天的帖子占绝大多数。"
                "11 月那个峰是采集造成的。")
    b3.markdown("**平台单一**\n\n只有小红书。用户偏年轻、偏城市、偏女性，"
                "男性与非城市的学生在这个样本里被低估。")
    b4.markdown("**时间不均衡**\n\n搜索会带出几年前的老帖，哪个月有几条取决于搜索带出了什么，"
                "所以趋势只画最近 12 个完整月。")
    st.caption("结论只在“这样搜出来的内容里”成立，不外推到“大学生”这个总体。")

    st.divider()
    st.markdown("**四 · 脱敏与边界**")
    d1, d2 = st.columns(2)
    d1.markdown(
        "入库前做的：\n\n"
        "学校名 → 某财经院校、某高校；城市省份 → 某市、某省；\n\n"
        "@用户名 → @某人；手机号和微信号 → 已隐去；宿舍楼栋 → 某栋；\n\n"
        "零宽字符和 BOM 清掉。笔记编号换成不可逆的哈希，回不到原帖。")
    d2.markdown(
        "没做的：专业、年级、社团名保留，单独看不指向具体的人，"
        "但和专业加院校组合起来可能缩小范围，这一点写在报告局限里。\n\n"
        "只采公开可见的内容，不登录他人账号、不抓私信；"
        "危机内容只做群体计数，不做个人识别，也不推送任何干预。")

    st.divider()
    st.markdown("**五 · 数据与代码**")
    dl1, dl2 = st.columns([1, 1])
    with dl1:
        st.download_button("下载 posts.csv（已脱敏）",
                           (DATA / "posts.csv").read_bytes(),
                           file_name="posts.csv", mime="text/csv", width="stretch")
    with dl2:
        st.markdown("复算：`python code/02_analyze.py` 出统计，"
                    "`python code/04_eval.py` 出指标。")
    st.code(
        "@misc{dong2026emotion,\n"
        "  author = {丁瑞祺},\n"
        "  title  = {情绪笔记：大学生在小红书上的情绪表达方式观察},\n"
        "  year   = {2026},\n"
        "  note   = {西南财经大学会计学院课程项目},\n"
        "  url    = {https://github.com/dongriqing/my-first-github-project}\n"
        "}", language="bibtex")

st.divider()
st.caption(f"只采公开可见内容 · 入库即脱敏 · 危机信号只做群体计数 · 不做个体预警"
           f"　|　如果你正在难受，请拨 12356　|　数据更新于 {GEN}")

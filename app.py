# -*- coding: utf-8 -*-
"""
情绪笔记 · 大学生在小红书上的情绪表达观察
课程个人项目 / Streamlit 应用入口
"""
import html
import json
import re
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="情绪笔记 · 小红书情绪表达观察",
                   page_icon="🪺", layout="wide",
                   initial_sidebar_state="collapsed")

BASE = Path(__file__).parent
DATA = BASE / "data"

LABELS = ["直接说情绪", "说身体", "自嘲和反讽", "和别人比", "求助或告别"]
COLORS = {
    "直接说情绪": "#c2543f",   # 砖红
    "说身体": "#b07a1e",       # 赭黄
    "自嘲和反讽": "#6c63a6",   # 紫
    "和别人比": "#2f7d9a",     # 蓝绿
    "求助或告别": "#3f7a55",   # 墨绿，和砖红分开
}
FONT = "Microsoft YaHei, PingFang SC, Noto Sans CJK SC, sans-serif"
INK = "#1c1b19"
MUTED = "#5f5b54"
GRID = "#e6e0d4"
PAPER = "#fbfaf7"
SEV_COLORS = ["#d9cfb8", "#c08a63", "#8c2f39"]
PLOT_CFG = {"displayModeBar": False, "responsive": True}

PAGE_ITEMS = [("overview", "① 总览"), ("topic", "② 说法"),
              ("rhythm", "③ 节律"), ("method", "④ 方法与数据")]
PAGE_BY_LABEL = {lab: code for code, lab in PAGE_ITEMS}
LABEL_BY_PAGE = {code: lab for code, lab in PAGE_ITEMS}

GLOBAL_CSS = """
<style>
html, body, .stApp { background: #fbfaf7; }
header[data-testid="stHeader"] { display: none !important; }
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer { display: none !important; }
.block-container, [data-testid="stMainBlockContainer"] {
    max-width: 1120px; padding-top: 0.9rem !important; padding-bottom: 2.2rem !important;
}
[data-testid="stVerticalBlock"] { gap: 0.55rem !important; }
.block-container p, .block-container li { font-size: 15px; line-height: 1.72; }
.block-container h2 {
    font-size: 1.62rem !important; padding-top: 0 !important; margin-top: 2px !important;
    margin-bottom: 2px !important; letter-spacing: -0.01em; line-height: 1.25;
}
.block-container h3 { font-size: 1.06rem; letter-spacing: -0.005em; }
[data-testid="stCaptionContainer"] p, .stCaption p, .stCaption {
    font-size: 12.8px !important; line-height: 1.58 !important; color: #5f5b54 !important;
}
[data-testid="stDivider"] { margin: 0.55rem 0; }

/* 品牌与顶部导航 */
.brand-line { display: flex; align-items: baseline; gap: 8px; white-space: nowrap; padding-top: 4px; }
.brand-name { font-size: 16px; font-weight: 700; color: #1c1b19; letter-spacing: .02em; }
.brand-sub { font-size: 11.5px; color: #5f5b54; }
.st-key-topnav div[data-testid="stRadioGroup"],
.st-key-labelpick div[data-testid="stRadioGroup"],
.st-key-quotebar div[data-testid="stRadioGroup"] { gap: .38rem !important; flex-wrap: wrap; }
.st-key-topnav label[data-testid="stRadioOption"],
.st-key-labelpick label[data-testid="stRadioOption"],
.st-key-quotebar label[data-testid="stRadioOption"] {
    background: #f0ece2; border: 1px solid #ded5c4; border-radius: 999px;
    padding: .2rem .82rem; margin: 0 !important; cursor: pointer;
    transition: background .15s, border-color .15s;
}
.st-key-topnav label[data-testid="stRadioOption"]:has(input:checked),
.st-key-labelpick label[data-testid="stRadioOption"]:has(input:checked),
.st-key-quotebar label[data-testid="stRadioOption"]:has(input:checked) {
    background: #1c1b19; border-color: #1c1b19;
}
.st-key-topnav label[data-testid="stRadioOption"]:has(input:checked) p,
.st-key-labelpick label[data-testid="stRadioOption"]:has(input:checked) p,
.st-key-quotebar label[data-testid="stRadioOption"]:has(input:checked) p {
    color: #fbfaf7 !important; font-weight: 600;
}
.st-key-topnav label[data-testid="stRadioOption"] p,
.st-key-labelpick label[data-testid="stRadioOption"] p,
.st-key-quotebar label[data-testid="stRadioOption"] p {
    font-size: 14px !important; margin: 0 !important; line-height: 1.45 !important;
}
.st-key-topnav label[data-testid="stRadioOption"] > div > div:first-child,
.st-key-labelpick label[data-testid="stRadioOption"] > div > div:first-child,
.st-key-quotebar label[data-testid="stRadioOption"] > div > div:first-child { display: none !important; }

/* 热线提示 */
.help-strip {
    background: #fff3e2; border: 1px solid #f0d3a8; border-left: 4px solid #c08a63;
    border-radius: 8px; padding: 5px 12px; margin: 6px 0 10px;
    font-size: 13px; line-height: 1.5; color: #4a3520;
}
.help-strip b { color: #8c3b2e; }
.help-note { color: #6b5a45; margin-left: 6px; }

/* 研究背景 */
.bg-note { margin: 2px 0 8px; padding-bottom: 9px; border-bottom: 1px dashed #e3dccd; }
.bg-note p { font-size: 15px !important; line-height: 1.72 !important; color: #35322d; margin: 0 0 7px; }
.bg-note p:last-child { margin-bottom: 0; }

/* 页面导语 */
.lead { font-size: 14px; color: #5f5b54; line-height: 1.55; margin: -2px 0 1px; }

/* 统一卡片 */
.stat-card { padding: 4px 0 5px 12px; margin-bottom: 4px; }
.stat-card.compact { padding: 2px 0 2px 12px; margin-bottom: 7px; }
.stat-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.stat-title { font-size: 12.8px; color: #5f5b54; letter-spacing: .03em; }
.stat-badge {
    font-size: 11px; color: #5f5b54; background: #f3eee3;
    border: 1px solid #ddd3c1; border-radius: 999px; padding: 1px 8px; white-space: nowrap;
}
.stat-value { font-size: 27px; font-weight: 650; color: #1c1b19; line-height: 1.32; margin-top: 2px; }
.stat-card.compact .stat-value { font-size: 23px; margin-top: 0; }
.stat-desc { font-size: 13.2px; color: #5f5b54; line-height: 1.6; margin-top: 1px; }

/* 原话卡 */
.quote-card {
    border-left: 3px solid #d8cfbd; padding: 2px 0 6px 12px; margin: 0 0 12px;
    line-height: 1.85; font-size: 15px; word-break: break-word;
}
.quote-meta { color: #5f5b54; font-size: 12.5px; line-height: 1.6; margin-top: 4px; }
.quote-more { margin-top: 4px; }
.quote-more summary {
    cursor: pointer; color: #8c2f39; font-size: 12.5px; font-weight: 600;
    list-style-position: inside;
}
.quote-full {
    margin-top: 6px; padding-top: 6px; border-top: 1px dashed #e0d9c9;
    color: #1c1b19; line-height: 1.85;
}

/* 控件 */
[data-testid="stButton"] button {
    border-radius: 999px; border: 1px solid #d8cfbd; background: #fffdf8;
    color: #1c1b19; font-weight: 600; padding: .22rem .9rem; min-height: 36px;
}
[data-testid="stButton"] button:hover { border-color: #c2543f; color: #c2543f; }
[data-testid="stExpander"] {
    background: #fffdf8; border: 1px solid #e6e0d4; border-radius: 10px;
}
details summary { cursor: pointer; font-weight: 600; color: #1c1b19; }
[data-testid="stDataFrame"] { border: 1px solid #e6e0d4; border-radius: 8px; }
</style>
"""
st.markdown(GLOBAL_CSS, unsafe_allow_html=True)


def _data_sig():
    # 数据文件一变（改规则重算后），缓存就跟着失效，避免页面还停在旧数字
    parts = []
    for name in ("posts.csv", "stats.json", "eval.json", "crawl_meta.json", "label_overrides.csv"):
        p = DATA / name
        parts.append(f"{name}:{p.stat().st_size}:{int(p.stat().st_mtime)}" if p.exists() else f"{name}:-")
    return "|".join(parts)


@st.cache_data
def load_all(sig=None):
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


df, S, M, EV = load_all(_data_sig())

# 展示原话时先滤掉一眼能看出不是学生自述的（育儿、家长、职场、文案科普）；
# 规则判不准的少量漏网帖仍在统计里，页面上说明这一点
DISPLAY_DROP = (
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
df_show = df[~df["text"].str.contains(DISPLAY_DROP, regex=True, na=False)]
OVN = len(pd.read_csv(DATA / "label_overrides.csv")) if (DATA / "label_overrides.csv").exists() else 0
k = S["kpi"]
GEN = S["meta"]["generated"]
_MF = DATA / "manifest.json"
FP = json.loads(_MF.read_text(encoding="utf-8")).get("short", "") if _MF.exists() else ""
N = k["notes"]
CRAWLED = M.get("crawled", N)
PER_BATCH = M.get("per_batch", [])
CS = M.get("class_stat", {})
CRAWL_END = PER_BATCH[-1]["batch"].split()[0] if PER_BATCH else ""
PEAK = max(S["month_series"], key=lambda d: d["total"])
OFF = round(100 - k["scale_covered_pct"], 1)
NM = len(S["month_series"])
PKM = f"{int(PEAK['label'].split('/')[1])} 月"


def rgba(hexs, a=1.0):
    h = hexs.lstrip("#")
    return f"rgba({int(h[0:2],16)},{int(h[2:4],16)},{int(h[4:6],16)},{a})"


def esc(x):
    """任何要拼进 HTML 的文本先按字面转义。"""
    return html.escape(str(x), quote=True)


def quote_html(text, meta, limit=62):
    """原话按字面放进 HTML：先转义，换行换 <br>；超出截断的卡片可点开看全文。"""
    t = str(text)
    full = esc(t).replace("\n", "<br>")
    if len(t) <= limit:
        body = full
        more = ""
    else:
        body = esc(t[:limit]).rstrip() + "…"
        more = ("<details class='quote-more'><summary>展开全文（共 "
                f"{len(t)} 字）</summary>"
                f"<div class='quote-full'>{full}</div></details>")
    return (f"<div class='quote-card'><div>{body}</div>{more}"
            f"<div class='quote-meta'>{esc(meta)}</div></div>")


def stat_card(title, value, desc="", color=MUTED, badge=None, compact=False):
    """页面上唯一的卡片样式：命题卡、指标、方法步骤共用。"""
    cls = "stat-card compact" if compact else "stat-card"
    badge_html = f"<span class='stat-badge'>{esc(badge)}</span>" if badge else ""
    desc_html = f"<div class='stat-desc'>{esc(desc)}</div>" if desc else ""
    st.markdown(
        f"<div class='{cls}' style='border-left:3px solid {color}'>"
        f"<div class='stat-head'><span class='stat-title'>{esc(title)}</span>{badge_html}</div>"
        f"<div class='stat-value'>{esc(value)}</div>{desc_html}</div>",
        unsafe_allow_html=True)


def kpi(title, value, desc="", color=MUTED):
    stat_card(title, value, desc, color=color, compact=True)


def base_layout(fig, height=360, showlegend=False, top=32, bottom=40, **kw):
    top = 78 if (showlegend and top == 32 and "legend" not in kw) else top
    fig.update_layout(
        height=height, font=dict(family=FONT, size=13, color=INK),
        margin=dict(l=12, r=14, t=top, b=bottom),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(font=dict(family=FONT, size=12.5),
                        bgcolor="#fffdf8", bordercolor="#d8cfbd"),
        showlegend=showlegend, **kw)
    if showlegend and "legend" not in kw:
        fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.10, x=0,
                                      font=dict(size=12), bgcolor="rgba(0,0,0,0)"))
    fig.update_xaxes(showgrid=False, linecolor=GRID,
                     tickfont=dict(color=MUTED, size=12),
                     title_font=dict(size=12.5, color=MUTED))
    fig.update_yaxes(gridcolor=GRID, zeroline=False,
                     tickfont=dict(color=MUTED, size=12),
                     title_font=dict(size=12.5, color=MUTED))
    return fig


def show_plot(fig):
    st.plotly_chart(fig, width="stretch", config=PLOT_CFG)


# ---------------------------------------------------------------- 顶部导航（写法同步到 URL）
def _read_page_param():
    q = st.query_params.get("page", "")
    if isinstance(q, list):
        q = q[0] if q else ""
    return q if q in LABEL_BY_PAGE else "overview"


_q = _read_page_param()
if "_nav" not in st.session_state:
    st.session_state["_nav"] = LABEL_BY_PAGE[_q]
    st.session_state["_nav_qp"] = _q
elif st.session_state.get("_nav_qp") != _q:
    # 浏览器前进/后退或直接改 URL：把导航控件同步过去（在控件创建前赋值）
    st.session_state["_nav"] = LABEL_BY_PAGE[_q]
    st.session_state["_nav_qp"] = _q

top_l, top_r = st.columns([1.05, 3.0], vertical_alignment="center")
with top_l:
    st.markdown(
        "<div class='brand-line'><span class='brand-name'>情绪笔记</span>"
        "<span class='brand-sub'>／ 课程项目 · 公开笔记观察</span></div>",
        unsafe_allow_html=True)
with top_r:
    with st.container(key="topnav"):
        nav_label = st.radio("页面", [lab for _, lab in PAGE_ITEMS], key="_nav",
                             horizontal=True, label_visibility="collapsed")
page = PAGE_BY_LABEL[nav_label]
if st.session_state.get("_nav_qp") != page:
    st.session_state["_nav_qp"] = page
if st.query_params.get("page") != page:
    st.query_params["page"] = page

st.markdown(
    "<div class='help-strip'><strong>如果你正在难受：</strong>"
    "全国心理援助热线 <b>12356</b>（24 小时）· 校心理中心工作日可预约"
    "<span class='help-note'>本页不做个体预警或干预，只观察群体表达</span></div>",
    unsafe_allow_html=True)


# ---------------------------------------------------------------- 原话抽样（单一入口；局部刷新）
@st.fragment
def quotes_section(cur):
    d = S["topic_detail"][cur]
    head_l, head_r = st.columns([1.9, 1.5], vertical_alignment="bottom")
    with head_l:
        st.markdown("**原话卡 · 随机抽样**")
        st.caption("随机抽取，非按严重度挑选；已删去用户名、校名、地名与人名，"
                   "并滤掉营销、文案等不是本人自述的内容。含危机信号的条目不进入原话池，只做群体计数。")
    with head_r:
        with st.container(key="quotebar"):
            s1, s2 = st.columns([1.65, 0.8], vertical_alignment="center")
            with s1:
                scope_label = st.radio("抽样范围", ["本类", "全部非危机"], horizontal=True,
                                       key=f"qscope_{cur}", label_visibility="collapsed")
            seed_key = f"qseed_{cur}_{scope_label}"
            with s2:
                if st.button("换一批", key=f"qbtn_{cur}", width="stretch"):
                    st.session_state[seed_key] = st.session_state.get(seed_key, 0) + 1
    seed = st.session_state.get(seed_key, 0)

    pool = df_show[df_show["is_crisis"] == 0]
    if scope_label == "本类":
        pool = pool[pool["label"] == cur]
    if len(pool) == 0:
        if scope_label == "本类":
            st.caption(f"“{cur}”的 {d['n']} 条都带危机信号，按口径不展示原文，只参与群体计数。")
        else:
            st.caption("没有可展示的条目。")
        return
    samp = pool.sample(frac=1, random_state=seed).head(6)
    cols = st.columns(2)
    for i, (_, row) in enumerate(samp.iterrows()):
        with cols[i % 2]:
            st.markdown(
                quote_html(row["text"],
                           f"{row['label']}　严重度 {int(row['severity'])}（规则初判）"
                           f"　{int(row['char_len'])} 字"),
                unsafe_allow_html=True)


# ---------------------------------------------------------------- ① 总览
if page == "overview":
    st.markdown("## 大学生在小红书上的情绪表达")
    st.markdown(
        "<div class='bg-note'>"
        "<p>高校的心理咨询中心、心理委员、心理问卷调查、危机干预流程基本都配了。"
        "可学生真撑不住时，往往不去预约咨询，也不跟熟人说，而是到没人认识的平台上发一句吐槽，"
        "因为怕辅导员通知家长，怕同学议论，也怕被当成「心理有问题」。</p>"
        "<p>于是问题来了：辅导员能看到缺勤、成绩下滑，却看不到学生早就发在网上的信号。"
        "小红书上「我难过」少见，但是「睡不着、掉头发」「室友保研了我却一事无成」这样的表达很常见；"
        "旁人眼里是玩梗、抱怨，容易划过去，但更重的信号可能就藏在里面。</p>"
        "</div>",
        unsafe_allow_html=True)
    st.markdown(
        f"<div class='lead'>从 {CRAWLED} 条公开笔记里整理出 {N} 条第一人称的情绪记录，"
        f"看他们用什么方式说难受、哪一种说法里藏着更重的信号。"
        f"时间跨度 {esc(k['span'])}。</div>", unsafe_allow_html=True)
    st.caption("第一人称公开笔记，已滤掉明显不是学生自述的内容（育儿、职场、文案等）。")

    help_row = S["topic_detail"]["求助或告别"]
    base_row = S["topic_detail"]["直接说情绪"]
    c1, c2, c3 = st.columns(3)
    with c1:
        stat_card("命题一 · 说法够不够宽",
                  f"{k['scale_covered_pct']}% 是直接说情绪",
                  f"其余 {OFF}% 靠身体、反讽、比较和求助来说。量表核心条目只覆盖第一类；"
                  f"躯体条目与“说身体”部分重叠，反讽、比较、求助覆盖不到。",
                  COLORS["直接说情绪"], badge="证据强度：描述性")
    with c2:
        stat_card("命题二 · 重不重怎么判",
                  f"{k['crisis']} 条危机信号",
                  "规则规定：命中危机信号就归入“求助或告别”并记为重度。"
                  "这是标注口径的自洽，不是独立发现；严重度与人工的一致率见“方法与数据”页。",
                  COLORS["求助或告别"], badge="证据强度：弱 · 规则自洽")
    with c3:
        prev = S["month_series"][-2]["total"]
        stat_card("命题三 · 曲线能不能读",
                  f"{PKM} {PEAK['total']} 条",
                  f"是上月的 {PEAK['total']/max(prev,1):.1f} 倍。抓取集中在 11 月下旬到 12 月中旬，"
                  "搜索按最新排序，峰是采集造成的。曲线只看结构，不读高低。",
                  COLORS["和别人比"], badge="证据强度：弱 · 采集偏差")

    ws = pd.DataFrame(S["month_series"])
    left, right = st.columns([1.55, 1])

    with left:
        st.markdown("**每月说法构成（100% 堆叠）**")
        totals = ws["total"].tolist()
        fig = go.Figure()
        for l in LABELS:
            counts = [r["by_label"][l] for r in S["month_series"]]
            pcts = [round(c / t * 100, 1) if t else 0 for c, t in zip(counts, totals)]
            fig.add_trace(go.Bar(
                x=ws["label"], y=pcts, name=l, marker_color=COLORS[l],
                customdata=counts,
                hovertemplate=f"{l}：%{{customdata}} 条（%{{y:.1f}}%）<extra></extra>"))
        base_layout(fig, height=310, showlegend=True)
        fig.update_layout(barmode="stack", bargap=0.18)
        fig.update_yaxes(title_text="占当月 %", range=[0, 100], dtick=25, ticksuffix="%")
        fig.update_xaxes(title_text=f"月份（近 {NM} 个完整月）",
                         tickmode="array", tickvals=list(ws["label"])[::2])
        show_plot(fig)
        st.caption(f"每月内部按五类占比看，不被总量峰压扁；{PKM}深色块变大是“直接说情绪”随采集量一起涨，"
                   "不能读成那一个月整体更难受。")

    with right:
        st.markdown("**每月条数（条）**")
        bar_colors = [COLORS["直接说情绪"] if t == PEAK["total"] else "#d8cbb4"
                      for t in totals]
        fig = go.Figure(go.Bar(
            x=ws["label"], y=totals, marker_color=bar_colors,
            text=totals, textposition="outside",
            hovertemplate="%{x}：%{y} 条<extra></extra>"))
        base_layout(fig, height=310, top=42)
        fig.update_yaxes(title_text="条", range=[0, max(totals) * 1.18])
        fig.update_xaxes(title_text="月份", tickmode="array",
                         tickvals=list(ws["label"])[::2])
        show_plot(fig)
        st.caption(f"近 {NM} 个完整月共 {k['trend_notes']:,} 条；更早月份太少或当月未满，"
                   f"这 {N - k['trend_notes']} 条只计总量、不画趋势。{PKM}峰是采集集中造成的。")

    m1, m2, m3 = st.columns(3)
    with m1:
        kpi("笔记总量", f"{N:,} 条", f"近 {NM} 个完整月 {k['trend_notes']:,} 条")
    with m2:
        kpi("规则判重度", f"{k['sev3_pct']}%", "规则初判，只当量级参考")
    with m3:
        kpi("含危机信号", f"{k['crisis']} 条", f"占 {k['crisis_pct']}%，只做群体计数")
    st.divider()
    st.markdown("**五类说法的占比**")
    share = pd.DataFrame(S["label_share"]).sort_values("pct")
    fig = go.Figure(go.Bar(
        x=share["pct"], y=share["label"], orientation="h",
        marker_color=[COLORS[l] for l in share["label"]],
        text=[f"{p}%（{n:,} 条）" for p, n in zip(share["pct"], share["n"])],
        textposition="outside",
        hovertemplate="%{y}：%{x}%（%{customdata} 条）<extra></extra>",
        customdata=share["n"]))
    fig.update_xaxes(range=[0, share["pct"].max() * 1.42], showgrid=True, gridcolor=GRID,
                     title_text="占全部样本 %", ticksuffix="%")
    base_layout(fig, height=268)
    show_plot(fig)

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
                     showgrid=True, gridcolor=GRID, title_text="重度占比 %", ticksuffix="%")
    base_layout(fig, height=268)
    show_plot(fig)
    _hr = S["topic_detail"]["求助或告别"]
    _sn = (f"人工复核里和规则完全同一档的只有 {EV['severity']['accuracy']:.1%}，规则明显判轻，"
           f"严重度只能当规则初判的量级参考；" if EV else "")
    st.caption("重度＝出现“撑不下去”“没有意义”“想消失”，或写明持续两周以上没有好转。"
               + _sn +
               f"按标注规则，命中危机信号就归“求助或告别”并记重度，所以这里的 {_hr['heavy_pct']}% "
               f"是定义带来的，不是独立发现；分母也只有 {_hr['n']} 条。")

    st.divider()
    a, b = st.columns([1.45, 1])
    with a:
        st.markdown("**每月规则判重度占比（%）**")
        heavy = [d["heavy_pct"] for d in S["month_series"]]
        fig = go.Figure(go.Bar(
            x=ws["label"], y=heavy, marker_color="#c08a63",
            text=[f"{v:.1f}" if v > 0 else "" for v in heavy], textposition="outside",
            hovertemplate="%{x}：%{y:.1f}%<extra></extra>"))
        base_layout(fig, height=190, top=26)
        fig.update_yaxes(title_text="%", range=[0, max(max(heavy) * 1.32, 1)])
        fig.update_xaxes(tickmode="array", tickvals=list(ws["label"])[::2], title_text="月份")
        show_plot(fig)

        st.markdown("**每月平均严重度（1–3，规则初判）**")
        sev = [d["sev_mean"] for d in S["month_series"]]
        fig = go.Figure(go.Scatter(
            x=ws["label"], y=sev, mode="lines+markers",
            line=dict(color="#8c2f39", width=2.2), marker=dict(size=6),
            fill="tozeroy", fillcolor=rgba("#8c2f39", 0.08),
            hovertemplate="%{x}：均值 %{y:.2f}<extra></extra>"))
        base_layout(fig, height=190, top=26)
        smin, smax = min(sev), max(sev)
        pad = max(0.08, (smax - smin) * 0.35)
        fig.update_yaxes(title_text="均值（1–3）",
                         range=[round(smin - pad, 2), round(smax + pad, 2)],
                         tickformat=".2f")
        fig.update_xaxes(tickmode="array", tickvals=list(ws["label"])[::2], title_text="月份")
        show_plot(fig)
        st.caption("两张图分开读：上图看极端值，下图看整体位置；两者都受规则偏轻影响，只当量级。")
    with b:
        st.markdown("**这三个数怎么读**")
        top = PEAK
        st.markdown(
            f"一，{N} 条里 {top['total']} 条落在最右那个月，往前每个月只有二十几到一百多条。"
            f"这是检索按最新排序的结果，不是那一个月大家突然更难受。\n\n"
            f"二，“直接说情绪”占 {k['scale_covered_pct']}%，和常规量表的核心情绪条目"
            f"（情绪低落、兴趣减退）直接对得上；其余 {OFF}% 里，“说身体”和量表的睡眠、食欲、"
            f"疲劳等躯体条目部分重叠但不等同，反讽、比较、求助或告别这三类则基本覆盖不到，"
            f"也是这个题目想补上的缺口。\n\n"
            f"三，“求助或告别”的重度占比 {help_row['heavy_pct']}%、“直接说情绪”{base_row['heavy_pct']}%，"
            f"差距来自判定规则（命中危机信号即记重度并归入求助类），不能当作“哪类更重”的独立证据；"
            f"严重度本身是规则初判，人工一致率见“方法与数据”页。")

# ---------------------------------------------------------------- ② 说法
elif page == "topic":
    st.markdown("## 五类说法各自长什么样")
    st.caption("选一类，看它的走势、用词和原话。判定顺序写在仓库的标注手册里，"
               "同一段话按顺序问，问到哪一步“是”就停下来。")

    with st.container(key="labelpick"):
        cur = st.radio("选一类", LABELS, horizontal=True, label_visibility="collapsed")
    d = S["topic_detail"][cur]
    c = COLORS[cur]

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi("这一类共", f"{d['n']} 条", color=c)
    with c2:
        kpi("占全部样本", f"{d['n']/N*100:.1f}%", color=c)
    with c3:
        kpi("平均长度", f"{d['avg_len']} 字", color=c)
    with c4:
        kpi("含危机信号", f"{d['crisis']} 条", color=c)

    if d["n"] < 30:
        st.caption(f"这一类只有 {d['n']} 条，下面所有比例都只当量级看，不要当结论。")

    left, right = st.columns([1, 1])
    with left:
        st.markdown(f"**{cur} · 每月条数（条）**")
        months = [r["label"] for r in S["month_series"]]
        fig = go.Figure(go.Bar(
            x=months, y=d["month"], marker_color=c,
            text=[str(v) if v > 0 else "" for v in d["month"]], textposition="outside",
            hovertemplate="%{x}：%{y} 条<extra></extra>"))
        base_layout(fig, height=245, top=26)
        fig.update_yaxes(title_text="条", range=[0, max(d["month"]) * 1.22 + 0.6])
        fig.update_xaxes(tickmode="array", tickvals=months[::2], title_text="月份")
        show_plot(fig)
        if d["n"] < 60:
            st.caption(f"这一类合计只有 {d['n']} 条，多数月份是个位数，柱高只当分布线索，不读走势。")

        st.markdown("**严重程度分布（规则初判）**")
        fig = go.Figure(go.Bar(
            x=["轻度", "中度", "重度"], y=d["sev"], marker_color=SEV_COLORS,
            text=[f"{v}" for v in d["sev"]], textposition="outside",
            hovertemplate="%{x}：%{y} 条<extra></extra>"))
        base_layout(fig, height=220, top=26)
        fig.update_yaxes(title_text="条", range=[0, max(d["sev"]) * 1.2 + 1])
        show_plot(fig)

    with right:
        st.markdown("**这一类的常见用词（出现次数）**")
        w = pd.DataFrame(d["words"][:12]).sort_values("n")
        fig = go.Figure(go.Bar(
            x=w["n"], y=w["w"], orientation="h", marker_color=c,
            text=w["n"], textposition="outside",
            hovertemplate="%{y}：出现 %{x} 次<extra></extra>"))
        fig.update_xaxes(showgrid=True, gridcolor=GRID, range=[0, w["n"].max() * 1.22],
                         title_text="出现次数")
        base_layout(fig, height=340)
        show_plot(fig)

        tot = sum(d["sev"]) or 1
        sev3 = d["sev"][2] / tot * 100
        st.caption(f"这一类的重度表达占 {sev3:.1f}%，总体是 {k['sev3_pct']}%，"
                   f"{'高' if sev3 > k['sev3_pct'] else '低'}"
                   f"{abs(sev3 - k['sev3_pct']):.1f} 个百分点。严重度为规则初判，"
                   f"人工一致率与两张对照图见“方法与数据”页，差异只当量级看。")

    st.divider()
    quotes_section(cur)

# ---------------------------------------------------------------- ③ 节律
elif page == "rhythm":
    st.markdown("## 什么时候写，哪一类在动")
    st.caption("把月份、星期和五类说法交叉起来看，比只看总数更容易看出结构。")

    left, right = st.columns([1.15, 1])
    with left:
        st.markdown("**月份 × 说法类别（每行按本类占：%）**")
        hw = S["heat_ml"]
        row_tot = [sum(row) or 1 for row in hw["matrix"]]
        pct = [[round(v / tot * 100, 1) for v in row] for row, tot in zip(hw["matrix"], row_tot)]
        txt = [["" if v == 0 else ("<1%" if p < 1 else f"{p:.0f}%")
                for v, p in zip(row, prow)]
               for row, prow in zip(hw["matrix"], pct)]
        zmax = max(max(r) for r in pct) or 1
        fig = go.Figure(go.Heatmap(
            z=pct, x=hw["months"], y=hw["labels"],
            text=txt, texttemplate="%{text}", customdata=hw["matrix"],
            textfont=dict(size=12, family=FONT, color=INK),
            colorscale=[[0, "#faf7f1"], [0.5, "#f0d6c6"], [1, "#dfa98f"]],
            zmin=0, zmax=zmax, xgap=2, ygap=2,
            hovertemplate="%{y} · %{x}：%{customdata} 条，占本类 %{z:.1f}%<extra></extra>",
            colorbar=dict(title="占本类 %", thickness=10, len=0.75,
                          tickfont=dict(size=11))))
        base_layout(fig, height=345, top=26)
        fig.update_xaxes(tickangle=-45, tickfont=dict(size=11), title_text="月份")
        show_plot(fig)
        st.caption(f"每行按本类在近 {NM} 个完整月内的条数算占比（行内合计 100%），小类也能看出月份形状；"
                   f"每行条数不同（最少 {min(row_tot)} 条），只读形状，不拿颜色深浅跨行比较；"
                   f"{PKM}那列普遍偏深是采集集中造成的。")

    with right:
        st.markdown("**危机信号 · 每月条数（条）**")
        cw = pd.DataFrame(S["crisis"]["monthly"])
        fig = go.Figure(go.Bar(
            x=cw["label"], y=cw["n"], marker_color="#8c2f39",
            text=cw["n"], textposition="outside",
            hovertemplate="%{x}：%{y} 条<extra></extra>"))
        base_layout(fig, height=345, top=26)
        fig.update_yaxes(title_text="条", range=[0, max(cw["n"]) * 1.25 + 0.5])
        fig.update_xaxes(tickmode="array", tickvals=list(cw["label"])[::2], title_text="月份")
        show_plot(fig)

        cs = S["crisis"]
        st.caption(f"全部 {cs['total']} 条带危机信号，占 {k['crisis_pct']}%；"
                   f"最多的是 {cs['peak_month']}（{cs['peak_n']} 条），那正是集中采集的月份。"
                   f"这里只做群体计数，不能用来判断任何一个人。")

    st.divider()
    st.markdown("**星期 × 说法类别（每行按本类占：%）**")
    hwd = S["heat_wd"]
    fig = go.Figure(go.Heatmap(
        z=hwd["pct"], x=hwd["days"], y=hwd["labels"],
        text=[[f"{v}%" for v in row] for row in hwd["pct"]], texttemplate="%{text}",
        customdata=hwd["matrix"],
        textfont=dict(size=12, family=FONT, color=INK),
        colorscale=[[0, "#faf7f1"], [0.5, "#ead9c7"], [1, "#d7b79c"]],
        xgap=2, ygap=2,
        hovertemplate="%{y} · %{x}：%{customdata} 条，占本类 %{z}%<extra></extra>",
        colorbar=dict(title="占本类 %", thickness=10, len=0.75,
                      tickfont=dict(size=11))))
    base_layout(fig, height=300, top=26)
    fig.update_xaxes(title_text="星期")
    show_plot(fig)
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
    st.markdown(f"**这批采集是怎么来的：{len(PER_BATCH)} 轮**")
    bd = pd.DataFrame(PER_BATCH)
    if len(bd):
        bd = bd.rename(columns={"batch": "批次", "kw_n": "关键词", "n": "抓到",
                                "self": "自述", "self_pct": "自述率 %", "top_kw": "命中最多的词"})
        bd["命中最多的词"] = bd["命中最多的词"].map(lambda x: "、".join(x))
        st.dataframe(bd[["批次", "关键词", "抓到", "自述", "自述率 %", "命中最多的词"]],
                     width="stretch", hide_index=True,
                     height=min(35 * len(bd) + 38, 720))
    if PER_BATCH:
        _sp = [b["self_pct"] for b in PER_BATCH]
        st.caption(f"合计 {CRAWLED} 条，分 {len(PER_BATCH)} 轮，各轮自述率在 {min(_sp):.1f}% 到 {max(_sp):.1f}% 之间，"
                   f"高低主要和当轮关键词有关：用词偏抽象时容易撞上教辅和科普，换成带具体处境的说法"
                   f"（我妈打电话我不敢接、室友一句话我就想哭）会回升，但后面几轮也会再回落，不是一路走高。")
    else:
        st.caption(f"合计 {CRAWLED} 条。")

# ---------------------------------------------------------------- ④ 方法与数据
else:
    st.markdown("## 数据怎么来的，能说到哪一步")
    st.caption("这一页是给要看数字来源的人准备的。看板上的每个数都能从 data/posts.csv 一步步算回来。")

    st.markdown("**一 · 从抓取到入库**")
    screened = CS.get("自述", 0) + CS.get("待核", 0)
    stages = [
        ("抓到公开笔记", CRAWLED),
        ("筛掉营销/教辅/无关等", screened),
        ("去重、去短帖后入库", S["meta"]["n_in"]),
        ("剔除无关/文案后分析", N),
    ]
    fl, fr = st.columns([1.15, 1])
    with fl:
        fig = go.Figure(go.Funnel(
            y=[s[0] for s in stages], x=[s[1] for s in stages],
            textinfo="value+percent initial",
            textfont=dict(family=FONT, size=12.5, color=INK),
            marker=dict(color=["#efe5d5", "#e8d2bd", "#dfb79d", "#d79d80"]),
            connector=dict(line=dict(color="#d8cfbd", width=1)),
            hovertemplate="%{y}：%{x} 条<extra></extra>"))
        base_layout(fig, height=310, top=16, bottom=8)
        show_plot(fig)
    with fr:
        st.markdown(
            f"**抓**　{CRAWLED} 条　接管已登录的浏览器，按关键词搜，逐条点开读正文；"
            f"每条约 18 到 32 秒（后几轮放慢到 18 到 20 秒一条），不并发、不刷接口。")
        st.markdown(
            f"**筛**　{screened} 条　只留第一人称讲自己感受的（自述）和规则判不准的（待核）；"
            f"剔掉教辅真题、影视追剧、营销科普、育儿帖。")
        st.markdown(
            f"**清**　{S['meta']['n_in']} 条　去掉话题标签残留和不足 15 字的纯标签帖，"
            f"按笔记编号去重，再做脱敏，写成 posts.csv。")
        st.markdown(
            f"**定**　{N} 条　按标注手册判五类、严重度和危机信号；"
            f"判为引流、文案的 {S['meta'].get('excluded', 0)} 条剔除。"
            f"危机、求助与边界候选 {OVN} 条逐条人工复核，结论记在 label_overrides.csv，写回本表。")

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
        st.caption("问到哪一步“是”就停下来，不往下走。完整判据和边界案例在 code/标注手册.md。"
                   "五类按话语方式自行归纳，不是临床诊断；量表对照参考 PHQ-9（Kroenke et al., 2001）和 CES-D（Radloff, 1977）。")
    with right:
        st.markdown("**严重程度与危机信号**")
        st.markdown(
            "严重程度看功能受损，不看情绪词有多重：还上得了课是轻度；"
            "已经连续失眠、旷课、作业交不上是中度；出现“撑不下去”“没有意义”"
            "或写明两周以上没有好转是重度。这一列目前是规则初判，人工复核一致率见下面“标注准不准”。\n\n"
            "危机信号单独一项，只认四种：明确说到死或消失、交代后事、告别语、直接求助（帮我报警、陪我说说话、我该去哪看）。"
            "口语里的“撑不住了”“救救孩子”不算；命中规则的候选逐条人工复核，口语用法改回普通类。"
            "这一项只在群体层面计数，不展示原文，也不做个体预警。")

    st.divider()
    st.markdown("**二 · 标注准不准**")
    if EV:
        c1, c2, c3, c4 = st.columns(4)
        _cr = EV["crisis"]
        _cr_fp = max(int(round(_cr["tp"] / _cr["precision"])) - int(_cr["tp"]), 0) if _cr.get("precision") else 0
        with c1:
            kpi("人工逐条判了", f"{EV['n']} 条", "人先判一遍，再和规则的结果对")
        with c2:
            kpi("五类平均得分", f"{EV['macro_f1_5_kept']:.2f}", "每类满分 1，五类各占 1/5；越高越准")
        with c3:
            kpi("人和规则的吻合度", f"{EV['kappa_5_kept']:.2f}", "0＝和瞎猜差不多，1＝完全一致")
        with c4:
            kpi("危机：找到 / 判准", f"{_cr['recall']:.2f} / {_cr['precision']:.2f}", "找到＝该找的都抓到；判准＝报出的多少对")

        pc = pd.DataFrame([{"类别": l, "综合分": round(v["f1"], 2),
                            "判得准": round(v["precision"], 2),
                            "没漏掉": round(v["recall"], 2),
                            "人工判为该类": v["support"]}
                           for l, v in EV["per_class"].items()]).sort_values("综合分", ascending=False)
        st.dataframe(pc, hide_index=True, width="stretch")
        _pc = EV["per_class"]
        st.caption(
            f"做法：抽 {EV['n']} 条，人工逐条判一遍，再和规则的结果对。"
            f"其中 {EV['n_noise']} 条人工认为根本不该入库（引流、文案合集、亲子、教辅），"
            f"那是前面筛选没筛干净，所以五类的准确度只在人工认为该入库的 {EV['n_kept']} 条上算。"
            f"表里三个词：“判得准”是规则判成这一类的帖子里人同意占多少，"
            f"“没漏掉”是人判成这一类的帖子里规则找回来多少，"
            f"“综合分”把前两个合成一个 0 到 1 的分，满分 1。"
            f"直接说情绪 {_pc['直接说情绪']['f1']:.2f}（{_pc['直接说情绪']['support']} 条）、"
            f"“说身体”{_pc['说身体']['f1']:.2f}、“和别人比”{_pc['和别人比']['f1']:.2f}、"
            f"“自嘲和反讽”{_pc['自嘲和反讽']['f1']:.2f}、“求助或告别”{_pc['求助或告别']['f1']:.2f}；"
            f"小类只有 4 到 11 条，错一条就差很多；这组数是拿这 80 条的错例调过规则之后算的，属于样本内成绩，换一批新帖不一定还这么齐。"
            f"危机信号人工判出 {_cr['human']} 条，规则 {_cr['tp']} 条都抓到，"
            f"但多报了 {_cr_fp} 条，所以找到率 {_cr['recall']:.2f}、判准率 {_cr['precision']:.2f}。")

        sv = EV["severity"]
        st.markdown("**严重度复核（轻 / 中 / 重）**")
        s1, s2, s3, s4 = st.columns(4)
        with s1:
            kpi("人和规则完全同档", f"{sv['accuracy']:.1%}", "80 条里人和规则判成一档的")
        with s2:
            kpi("只差一档以内", f"{sv['adjacent']:.1%}", "几乎不会轻判成重、重判成轻")
        with s3:
            kpi("人工判重度", f"{sv['severe']['support']} 条", "80 条里人判的重度")
        with s4:
            kpi("规则只认出", f"{sv['severe']['tp']} 条", f"人判 {sv['severe']['support']} 条重度，规则只认出 {sv['severe']['tp']} 条")

        cm = sv["confusion"]
        cm_df = pd.DataFrame(cm, index=["人工·轻", "人工·中", "人工·重"],
                             columns=["规则·轻", "规则·中", "规则·重"])
        row_sums = [sum(r) or 1 for r in cm]
        cm_pct = [[round(v / s * 100, 1) for v in r] for r, s in zip(cm, row_sums)]
        cfl, cfr = st.columns([1.15, 1])
        with cfl:
            st.markdown("**人和规则对严重度的判断（行=人工，列=规则；共 "
                        f"{sv['n']} 条）**")
            fig = go.Figure(go.Heatmap(
                z=cm, x=list(cm_df.columns), y=list(cm_df.index),
                text=[[str(v) for v in r] for r in cm], texttemplate="%{text}",
                customdata=cm_pct,
                textfont=dict(size=15, family=FONT, color=INK),
                colorscale=[[0, "#fbf9f4"], [0.5, "#f0d6c6"], [1, "#e0aa8f"]],
                xgap=3, ygap=3,
                hovertemplate="人工 %{y} · 规则 %{x}：%{z} 条（占人工该级 %{customdata}%）<extra></extra>",
                colorbar=dict(title="条", thickness=10, len=0.8, tickfont=dict(size=11))))
            base_layout(fig, height=300, top=26)
            fig.update_xaxes(title_text="规则初判", side="bottom")
            fig.update_yaxes(title_text="人工复核", autorange="reversed")
            show_plot(fig)
            st.caption(f"每格是条数，从左上到右下是对上的。左下成片是规则判轻了："
                       f"人判中度的 {sv['human_dist'][1]} 条里，规则把 {cm[1][0]} 条判成轻度；"
                       f"人判重度 {sv['human_dist'][2]} 条，规则只认出 {cm[2][2]} 条。")
        with cfr:
            st.markdown(f"**危机信号：人和规则各报了多少（{EV['n_kept']} 条）**")
            hr_pos = int(_cr["human"])
            tpx = int(_cr["tp"])
            pred_pos = int(round(tpx / _cr["precision"])) if _cr.get("precision") else tpx
            fn = max(hr_pos - tpx, 0)
            fp = max(pred_pos - tpx, 0)
            tn = max(EV["n_kept"] - hr_pos - fp, 0)
            cz = [[tn, fp], [fn, tpx]]
            fig = go.Figure(go.Heatmap(
                z=cz, x=["规则·没有", "规则·有"], y=["人工·没有", "人工·有"],
                text=[[str(v) for v in r] for r in cz], texttemplate="%{text}",
                textfont=dict(size=15, family=FONT, color=INK),
                colorscale=[[0, "#fbf9f4"], [0.5, "#f0d6c6"], [1, "#e0aa8f"]],
                xgap=3, ygap=3,
                hovertemplate="人工 %{y} · 规则 %{x}：%{z} 条<extra></extra>",
                showscale=False))
            base_layout(fig, height=300, top=26)
            fig.update_xaxes(title_text="规则初判")
            fig.update_yaxes(title_text="人工复核", autorange="reversed")
            show_plot(fig)
            st.caption(f"由 eval.json 的危机指标还原："
                       f"人工判 {hr_pos} 条、规则命中 {tpx} 条、多报 {fp} 条、漏报 {fn} 条。")

        st.caption(
            f"严重度没有逐条人工标注，是规则按功能受损初判。核了 {sv['n']} 条：人和规则完全同一档 {sv['accuracy']:.1%}，"
            f"只差一档以内 {sv['adjacent']:.1%}；方向基本不反，但规则明显判轻——人判重度 {sv['severe']['support']} 条，"
            f"规则只认出 {sv['severe']['tp']} 条。所以页面上的“重度占比”只当量级参考，不代表真实比例；"
            f"五类之间的重度差异也主要来自判定定义（命中危机即记重度），不是独立证据。")
        st.caption("复算：python code/04_eval.py")

    st.divider()
    st.markdown("**三 · 偏在哪**")
    b1, b2, b3, b4 = st.columns(4)
    b1.markdown("**关键词决定看见什么**\n\n用第一人称的说法去搜，搜到的自然是愿意直接说出口的人。"
                "只发图不发字的那部分，进不来。")
    b2.markdown(f"**时点偏差**\n\n搜索默认按最新排序，抓的时候近几天的帖子占绝大多数，老帖很少。"
                f"{PKM}那个峰是集中采集造成的，不是当月情绪变多。")
    b3.markdown("**平台单一**\n\n只有小红书，用户偏年轻、偏城市、偏女性。")
    b4.markdown("**只采正文 · 没读评论区**\n\n"
                "只取了笔记正文，评论区、匿名树洞、表白墙都没抓——很多人只在评论或树洞里说难受，"
                "这部分样本里看不到。图片也不识别，只有图不配字的进不来；"
                "表里的 `has_image` 只是占位。")
    st.caption("结论只在“这样搜出来的内容里”成立，不外推到“大学生”这个总体。")

    st.divider()
    st.markdown("**四 · 脱敏与边界**")
    d1, d2 = st.columns(2)
    d1.markdown(
        "入库前做的：\n\n"
        "学校名 → 某财经院校、某高校；城市省份 → 某市、某省；\n\n"
        "@用户名 → @某人；手机号和微信号 → 已隐去；宿舍楼栋 → 某栋。")
    d2.markdown(
        "没做的：专业、年级、社团名保留，单独看不指向具体的人，"
        "但和专业加院校组合起来可能缩小范围，这一点写在报告局限里。\n\n"
        "只采公开可见的内容，不登录他人账号、不抓私信；"
        "危机内容只做群体计数，不展示原文，不做个人识别，也不推送任何干预。")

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
    with st.expander("答辩备查 · 高频追问与现成数字", expanded=False):
        st.markdown(
            f"**问：为什么是 {N} 条，不是抓到的 {CRAWLED} 条？**  \n"
            f"抓取 {CRAWLED} → 筛掉营销、教辅、无关和过短后 {screened} → "
            f"去重、去短帖后 {S['meta']['n_in']} → 判为无关/文案剔除 "
            f"{S['meta'].get('excluded', 0)} 条，余 {N} 条。\n\n"
            f"**问：{PKM}为什么最高？**  \n"
            f"采集集中在 {PER_BATCH[0]['batch'].split()[0]} 至 {CRAWL_END} 共 {len(PER_BATCH)} 轮，"
            f"搜索默认按最新排序；{PKM} {PEAK['total']} 条是采集造成的，曲线只看结构、不读高低。\n\n"
            f"**问：五类判得准吗？**  \n"
            f"人工逐条核了 {EV['n']} 条，剔除人工认为不该入库的 {EV['n_noise']} 条后，"
            f"五类平均得分 {EV['macro_f1_5_kept']:.2f}（满分 1）、人和规则的吻合度 {EV['kappa_5_kept']:.2f}"
            f"（0＝和瞎猜差不多，1＝完全一致）；小类样本只有几条，只当个大概参考。\n\n"
            f"**问：严重度可信吗？**  \n"
            f"人工复核 {EV['severity']['n']} 条，和规则完全同一档 {EV['severity']['accuracy']:.1%}、"
            f"只差一档以内 {EV['severity']['adjacent']:.1%}，规则明显判轻；“重度占比”只当量级参考，不是真实比例。\n\n"
            f"**问：危机信号有多少、怎么处理？**  \n"
            f"{k['crisis']} 条（{k['crisis_pct']}%），只做群体计数；原话池剔除危机条目，不展示原文、不做个人预警。\n\n"
            f"**问：为什么不直接用量表？**  \n"
            f"常规量表的核心情绪条目（情绪低落、兴趣减退）只对得上“直接说情绪”（本样本 "
            f"{k['scale_covered_pct']}%）；“说身体”和睡眠、食欲、疲劳等躯体条目部分重叠但不等同；"
            f"反讽、比较、求助或告别三类覆盖不到。参考 PHQ-9（Kroenke 等，2001）和 CES-D（Radloff，1977）；"
            f"五类是自行归纳，不是临床诊断。\n\n"
            f"**问：原话怎么选的？**  \n"
            f"从非危机池子里按固定随机种子抽 6 条，可切换“本类 / 全部非危机”；"
            f"卡片可展开全文，原文按字面转义显示。\n\n"
            f"**问：隐私做了什么？**  \n"
            f"校名→某高校、地名→某市、@→@某人、手机号和微信号→已隐去；公开表不含 tags 列，"
            f"编号用不可逆哈希。\n\n"
            f"**复算命令**  \n"
            f"`python code/02_analyze.py` → `python code/04_eval.py` → `python code/verify.py`")

st.divider()
st.caption(f"只采公开可见内容 · 入库即脱敏 · 危机信号只做群体计数 · 不做个体预警"
           f"　|　数据采集截至 {CRAWL_END}（{len(PER_BATCH)} 轮）"
           f" · 统计文件生成于 {GEN}" + (f" · 数据指纹 {FP}" if FP else ""))

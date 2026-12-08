# -*- coding: utf-8 -*-
"""用 120 条人工复核结果算标注质量，写到 data/eval.json。

输入  data/eval_120.csv   分层抽的 120 条，人工判定的主题／严重度／危机标记
      code/03_label.py    当前的规则，现算一遍，跟人工结果比
输出  data/eval.json      开题表 4-1 要的几个指标

口径说明：120 条里有 40 条人工判定"根本不该入库"（引流、文案合集、亲子、
教辅）。这 40 条是上游筛选的问题，不是五类判定的问题，所以五个类别的
F1 只在人工认为该入库的 80 条上算，另外单列一条"六类全样本"的数字备查。
"""
import csv
import importlib.util
import json
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
L5 = ["直接说情绪", "说身体", "自嘲和反讽", "和别人比", "求助或告别"]


def load_labeler():
    spec = importlib.util.spec_from_file_location("labeler", BASE / "code" / "03_label.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def prf(rows, label):
    tp = sum(1 for r in rows if r["h"] == label and r["p"] == label)
    fp = sum(1 for r in rows if r["h"] != label and r["p"] == label)
    fn = sum(1 for r in rows if r["h"] == label and r["p"] != label)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"support": tp + fn, "tp": tp, "precision": round(prec, 2),
            "recall": round(rec, 2), "f1": round(f1, 2)}


def macro(rows, labels):
    per = {l: prf(rows, l) for l in labels}
    return round(sum(v["f1"] for v in per.values()) / len(per), 3), per


def kappa(rows):
    n = len(rows)
    if not n:
        return 0.0
    po = sum(1 for r in rows if r["h"] == r["p"]) / n
    labs = {r["h"] for r in rows} | {r["p"] for r in rows}
    pe = sum((sum(1 for r in rows if r["h"] == l) / n) *
             (sum(1 for r in rows if r["p"] == l) / n) for l in labs)
    return round((po - pe) / (1 - pe), 3) if pe < 1 else 0.0


def main():
    lb = load_labeler()
    rows = []
    for r in csv.DictReader(open(DATA / "eval_120.csv", encoding="utf-8-sig")):
        p, ps, pc = lb.label_one(r["text"])
        rows.append({"h": r["human_label"], "p": p,
                     "hsev": int(r["human_sev"]), "psev": int(ps),
                     "hc": int(r["human_crisis"]), "pc": int(pc)})

    kept = [r for r in rows if r["h"] != "无关"]
    m5, per5 = macro(kept, L5)
    m6, _ = macro(rows, L5 + ["无关"])

    crisis_h = [r for r in kept if r["hc"] == 1]
    tp = sum(1 for r in crisis_h if r["pc"] == 1)
    fp = sum(1 for r in rows if r["pc"] == 1) - tp
    out = {
        "n": len(rows),
        "n_kept": len(kept),
        "n_noise": len(rows) - len(kept),
        "human_dist": dict(Counter(r["h"] for r in rows)),
        "macro_f1_6": m6,
        "macro_f1_5_kept": m5,
        "kappa_6": kappa(rows),
        "kappa_5_kept": kappa(kept),
        "per_class": per5,
        "crisis": {"human": len(crisis_h), "tp": tp,
                   "recall": round(tp / len(crisis_h), 2) if crisis_h else 0.0,
                   "precision": round(tp / (tp + fp), 2) if tp + fp else 0.0},
        "noise_caught": sum(1 for r in rows if r["h"] == "无关" and r["p"] == "无关"),
    }
    (DATA / "eval.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"120 条里人工认为该入库 {len(kept)} 条")
    print(f"五类宏平均 F1 {m5}，Cohen's Kappa {out['kappa_5_kept']}")
    print(f"六类全样本宏平均 F1 {m6}，Kappa {out['kappa_6']}")
    for l, v in per5.items():
        print(f"  {l:6} F1 {v['f1']:.2f}  n={v['support']}")
    print(f"危机：人工 {len(crisis_h)} 条，规则命中 {tp} 条，"
          f"召回 {out['crisis']['recall']}，精确 {out['crisis']['precision']}")
    print("已写入 data/eval.json")


if __name__ == "__main__":
    main()

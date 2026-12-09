#!/usr/bin/env python3
"""Regenerate docs/annotation_stats/<domain>.md from the current data (run after annotating)."""
import argparse
import csv
from collections import Counter

from domains import DOMAINS, ROOT, data_dir

csv.field_size_limit(10**9)


def split(v):
    return [t.strip() for t in (v or "").split(";") if t.strip()]


def table(f, title, header, counter, total, top=None):
    f.write(f"\n## {title}\n\n| {header} | 数量 | 占比 |\n|---|---|---|\n")
    for k, v in counter.most_common(top):
        f.write(f"| {k or '（空）'} | {v} | {v / total * 100:.1f}% |\n")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--domain", choices=list(DOMAINS), default="transcriptomics")
    args = p.parse_args(argv)
    d, src = DOMAINS[args.domain], data_dir(args.domain)

    with open(src / "articles.csv") as f:
        current = {r["pmid"] for r in csv.DictReader(f)}
    with open(src / "annotated_articles.csv") as f:
        # Count only what the website shows: annotated articles still returned by the PubMed query.
        rows = [r for r in csv.DictReader(f) if r["pmid"] in current and r["category"].strip()]
    n = len(rows)

    out = ROOT / "docs" / "annotation_stats" / f"{args.domain}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        f.write(f"# 标注统计 · {d['label']}\n\n总文献数: **{n}** 篇"
                f"（PubMed 检索结果 {len(current)} 篇）\n")
        table(f, "类别分布", "类别", Counter(r["category"] for r in rows), n)
        for x in d["extra_fields"]:
            if x["kind"] == "choice":
                table(f, f"{x['name']} 分布", x["name"], Counter(r.get(x["name"], "") for r in rows), n)
            else:
                table(f, f"{x['name']} 分布（多选）", x["name"],
                      Counter(t for r in rows for t in split(r.get(x["name"]))), n)
        table(f, "置信度分布", "置信度", Counter(r["confidence"] for r in rows), n)
        years = Counter(r["pub_year"] for r in rows)
        f.write("\n## 年份分布\n\n| 年份 | 数量 |\n|---|---|\n")
        for y in sorted(years, reverse=True):
            f.write(f"| {y} | {years[y]} |\n")
        f.write("\n以下多选标签的占比 = 含该标签的文献数 / 总数。\n")
        table(f, "分析标签 Top 20", "标签", Counter(t for r in rows for t in split(r["tags"])), n, 20)
        table(f, "技术平台 Top 20", "平台", Counter(t for r in rows for t in split(r["technology"])), n, 20)
        table(f, "生物学领域", "领域", Counter(r["biological_topic"] for r in rows), n)
        n_tags = [len(split(r["tags"])) for r in rows]
        f.write(f"\n## 其他\n\n- 每篇分析标签数: 均值 {sum(n_tags) / n:.2f}\n")
        for k, label in [("has_new_data", "有新数据"), ("has_code", "附代码")]:
            f.write(f"- {label}: {sum(r[k] == 'True' for r in rows)}/{n}\n")
    print(f"✅ {d['label']}: {n} articles → {out}")


if __name__ == "__main__":
    main()

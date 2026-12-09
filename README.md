# PubMed Spatial Tracker

空间组学（Spatial Omics）文献知识库：从 PubMed 抓取空间转录组、空间蛋白组、空间多组学及其他空间组学文献，用 LLM 打标签，在一个静态网站上分标签页浏览、筛选、搜索。

- **网站**：https://zf-li23.github.io/pubmed-spatial-tracker/
- **规模**：12,214 篇（2016 年至今，最近更新 2026-12-02），全部由 DeepSeek-v4-flash 标注

> 这个仓库原先是一门机器学习课程的大作业（多数据集 × 多算法的文献分类实验）。实验、报告、幻灯片都已从主分支移除，完整版本保存在 tag [`course-final`](../../tree/course-final) 中。

---

## 标签体系

每篇文献有 4 个维度的标注，定义在 [`scripts/domains.py`](scripts/domains.py)：

| 维度 | 数量 | 示例 |
|---|---|---|
| 类别（单选） | 6 | Research / Technology / Review / Protocol / Data Resource / Benchmark |
| 分析标签（多选） | 15 | Spatial Domain Identification、Cell-Cell Communication、Cell-Type Deconvolution … |
| 技术平台（多选） | 19 | Visium、MERFISH、Slide-seq、Stereo-seq、Xenium、CosMx … |
| 生物学领域（多选） | 17 | Cancer、Neuroscience、Developmental Biology、Immunology … |

另外还有置信度（high / medium / low），以及"是否有新数据 / 新代码"两个指示位。当前数据的分布统计见 [`docs/annotation_stats/transcriptomics.md`](docs/annotation_stats/transcriptomics.md)。

---

## 目录结构

```
data/transcriptomics/
├── articles.csv                    # PubMed 元数据（标题、摘要、MeSH、关键词、期刊、DOI…）
├── annotated_articles.csv          # LLM 标注结果（以 PMID 关联）
└── annotated_articles_report.json  # 最近一次标注的汇总
scripts/
├── pubmed_search.py                # 第 1 步：检索并抓取 PubMed 文献
├── batch_annotate.py               # 第 2 步：调用 DeepSeek API 标注
└── annotation_stats.py             # 第 3 步：重新生成 docs/annotation_stats/transcriptomics.md
frontend/                           # React + Vite 静态网站（详见 frontend/README.md）
docs/annotation_stats/transcriptomics.md            # 标注分布统计
.github/workflows/deploy.yml        # 推送到 main 后自动构建并部署到 GitHub Pages
```

---

## 更新知识库

```bash
pip install -r requirements.txt

# API key 放在仓库根目录的 .env（已 gitignore）：DEEPSEEK_API_KEY=sk-...
set -a && . ./.env && set +a
export NCBI_EMAIL=you@example.com        # 可选；NCBI 建议提供联系邮箱

# 1. 重新抓取 PubMed（按年份分段检索全部结果，覆盖 articles.csv；约 10 分钟）
python scripts/pubmed_search.py --incremental

# 2. 标注新文献（已标注的 PMID 自动跳过；失败的不写入，重跑即重试）
python scripts/batch_annotate.py --workers 16 --batch-size 50

# 3. 更新统计文档
python scripts/annotation_stats.py

# 4. 本地预览（可选）
cd frontend && npm install && python3 scripts/convert_csv.py && npm run dev

# 5. 提交并推送到 main，GitHub Actions 会自动重新生成 JSON 并部署网站
git add data docs && git commit -m "Update articles" && git push
```

- 标题、年份等书目信息以 `articles.csv` 为准（每次抓取都会刷新）；已不在检索结果中的文献（撤稿、重新索引）不会显示在网站上。
- 标注每篇约 3k tokens（v4-flash 先推理再输出）。余额不足时会报 `402 Payment Required`，充值后重跑第 2 步即可补齐。

**检索式**写在 `scripts/domains.py` 中（下面是 transcriptomics）：

```
("Spatial Transcriptomics"[MeSH Major Topic]
  OR "spatial transcriptom*"[Title/Abstract]
  OR "spatially resolved transcriptom*"[Title/Abstract])
AND hasabstract[text] AND english[Language]
```

脚本从 `START_YEAR = 2016` 到当前年份逐年检索（PubMed ESearch 单次最多返回 10,000 条，单年超过会报错提示拆分）。

**修改标签体系**：编辑 `scripts/domains.py` 里对应领域的 `tags` / `technologies`（prompt 由它自动生成）。改完之后旧标注不会自动更新；如果要全部重新标注，先删掉 `annotated_articles.csv` 再运行。

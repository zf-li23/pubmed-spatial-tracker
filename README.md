# PubMed Spatial Tracker

空间转录组学（Spatial Transcriptomics）文献知识库：从 PubMed 抓取文献，用 LLM 打标签，然后在一个静态网站上浏览、筛选、搜索。

- **网站**：https://zf-li23.github.io/pubmed-spatial-tracker/
- **规模**：9,148 篇（2016–2026），全部由 DeepSeek-v4-flash 标注

> 这个仓库原先是一门机器学习课程的大作业（多数据集 × 多算法的文献分类实验）。实验、报告、幻灯片都已从主分支移除，完整版本保存在 tag [`course-final`](../../tree/course-final) 中。

---

## 标签体系

每篇文献有 4 个维度的标注，定义在 [`scripts/batch_annotate.py`](scripts/batch_annotate.py) 开头：

| 维度 | 数量 | 示例 |
|---|---|---|
| 类别（单选） | 6 | Research / Technology / Review / Protocol / Data Resource / Benchmark |
| 分析标签（多选） | 15 | Spatial Domain Identification、Cell-Cell Communication、Cell-Type Deconvolution … |
| 技术平台（多选） | 19 | Visium、MERFISH、Slide-seq、Stereo-seq、Xenium、CosMx … |
| 生物学领域（多选） | 17 | Cancer、Neuroscience、Developmental Biology、Immunology … |

另外还有置信度（high / medium / low），以及"是否有新数据 / 新代码"两个指示位。当前数据的分布统计见 [`docs/annotation_stats.md`](docs/annotation_stats.md)。

---

## 目录结构

```
data/spatial_tracker/
├── articles.csv                    # PubMed 元数据（标题、摘要、MeSH、关键词、期刊、DOI…）
├── annotated_articles.csv          # LLM 标注结果（以 PMID 关联）
└── annotated_articles_report.json  # 最近一次标注的汇总
scripts/
├── pubmed_search.py                # 第 1 步：检索并抓取 PubMed 文献
└── batch_annotate.py               # 第 2 步：调用 DeepSeek API 标注
frontend/                           # React + Vite 静态网站（详见 frontend/README.md）
docs/annotation_stats.md            # 标注分布统计
.github/workflows/deploy.yml        # 推送到 main 后自动构建并部署到 GitHub Pages
```

---

## 更新知识库

```bash
pip install -r requirements.txt

# 1. 重新抓取 PubMed（会按检索式拉取全部结果，覆盖 articles.csv）
export NCBI_EMAIL=you@example.com        # NCBI E-utilities 要求提供联系邮箱
python scripts/pubmed_search.py --incremental

# 2. 标注新文献（已标注过的 PMID 会自动跳过，只标新增的）
export DEEPSEEK_API_KEY=sk-...
python scripts/batch_annotate.py

# 3. 本地预览（可选）
cd frontend && npm install && python3 scripts/convert_csv.py && npm run dev

# 4. 提交两个 CSV 并推送到 main，GitHub Actions 会自动重新生成 JSON 并部署网站
git add data/spatial_tracker && git commit -m "Update articles" && git push
```

**检索式**写在 `scripts/pubmed_search.py` 的 `QUERY` 中：

```
("Spatial Transcriptomics"[MeSH Major Topic]
  OR "spatial transcriptom*"[Title/Abstract]
  OR "spatially resolved transcriptom*"[Title/Abstract])
AND hasabstract[text] AND english[Language] AND 2016:2026[dp]
```

注意年份范围写死为 `2016:2026`，到 2027 年要改成新的上限才能抓到新文献。

**修改标签体系**：编辑 `batch_annotate.py` 里的 `CATEGORIES` / `TAGS_DATA_ANALYSIS` / `TECHNOLOGY_PLATFORMS` / `BIOLOGICAL_TOPICS` 和对应的 prompt。改完之后旧标注不会自动更新；如果要全部重新标注，先删掉 `annotated_articles.csv` 再运行。

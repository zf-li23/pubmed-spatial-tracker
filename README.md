# PubMed Spatial Tracker

空间组学（Spatial Omics）文献知识库：从 PubMed 抓取空间转录组、空间蛋白组、空间多组学及其他空间组学文献，用 LLM 打标签，在一个静态网站上分标签页浏览、筛选、搜索。

- **网站**：https://zf-li23.github.io/pubmed-spatial-tracker/ （标签页可直接链接，如 `#proteomics`）
- **最近更新**：2026-12-09，全部由 DeepSeek-v4-flash 标注

| 标签页 | `--domain` | 篇数 | 范围 |
|---|---|---:|---|
| Transcriptomics | `transcriptomics` | 12,214 | 空间转录组 |
| Proteomics | `proteomics` | 6,604 | 空间蛋白组：IMC / MIBI / CODEX / CyCIF 等多重成像、multiplex IF/IHC、蛋白/多肽质谱成像 |
| Multi-omics & Other | `multiomics` | 1,713 | 空间多组学，以及空间表观组、代谢组、脂质组、糖组 |

三个标签页按各自的检索式收录，互不排斥：一篇同时命中两个检索式的文献会在两页都出现，并按各页的标签体系分别标注。

> 这个仓库原先是一门机器学习课程的大作业（多数据集 × 多算法的文献分类实验）。实验、报告、幻灯片都已从主分支移除，完整版本保存在 tag [`course-final`](../../tree/course-final) 中。

---

## 标签体系

检索式和标签体系都定义在 [`scripts/domains.py`](scripts/domains.py)，prompt 由它自动生成。所有领域共享：

- **类别**（单选，6 个）：Research / Technology / Review / Protocol / Data Resource / Benchmark
- **生物学领域**（单选，17 个）：Cancer、Neuroscience、Developmental Biology、Immunology …
- **置信度**（high / medium / low），**是否有新数据 / 新代码**两个指示位

各领域自己的维度：

| 维度 | Transcriptomics | Proteomics | Multi-omics & Other |
|---|---|---|---|
| 分析标签（多选） | 15 个：Spatial Domain Identification、Cell-Type Deconvolution … | 14 个：Cell Segmentation、Cell Phenotyping、Spatial Neighborhood & Niche、Biomarker & Prognosis … | 13 个：Multi-Omics Integration、Cross-Modal Prediction、Metabolic Mapping … |
| 技术平台（多选） | 19 个：Visium、MERFISH、Xenium、CosMx … | 18 个：IMC、MIBI、CODEX、CyCIF、COMET、MALDI-MSI … | 18 个：Spatial CITE-seq、Spatial ATAC-RNA-seq、MALDI/DESI-MSI … |
| 相关性 `relevance` | — | core / applied / peripheral | core / applied / peripheral |
| 组学模态 `modalities` | — | — | Transcriptome、Proteome、Epigenome、Metabolome … |

**相关性**用于收窄宽口径的检索（multiplex IF/IHC、质谱成像会带进大量常规病理或非空间研究）：

- `core`：空间组学的技术、方法、数据资源或综述，或以空间多重测量为主要数据
- `applied`：在生物学或临床研究中把空间组学作为重要组成部分
- `peripheral`：只是边缘地用到该技术或没有空间分析。网站上默认隐藏，可在筛选栏打开

各领域的分布统计见 [`docs/annotation_stats/`](docs/annotation_stats/)。

---

## 目录结构

```
data/<domain>/                      # transcriptomics / proteomics / multiomics
├── articles.csv                    # PubMed 元数据（标题、摘要、MeSH、关键词、期刊、DOI…）
├── annotated_articles.csv          # LLM 标注结果（以 PMID 关联）
└── annotated_articles_report.json  # 最近一次标注的汇总
scripts/
├── domains.py                      # 各领域的检索式、标签体系、prompt
├── pubmed_search.py                # 第 1 步：检索并抓取 PubMed 文献
├── batch_annotate.py               # 第 2 步：调用 DeepSeek API 标注
└── annotation_stats.py             # 第 3 步：重新生成 docs/annotation_stats/<domain>.md
frontend/                           # React + Vite 静态网站（详见 frontend/README.md）
docs/annotation_stats/              # 各领域的标注分布统计
.github/workflows/deploy.yml        # 推送到 main 后自动构建并部署到 GitHub Pages
```

---

## 更新知识库

```bash
pip install -r requirements.txt

# API key 放在仓库根目录的 .env（已 gitignore）：DEEPSEEK_API_KEY=sk-...
set -a && . ./.env && set +a
export NCBI_EMAIL=you@example.com        # 可选；NCBI 建议提供联系邮箱

for d in transcriptomics proteomics multiomics; do
  # 1. 重新抓取 PubMed（按年份分段检索全部结果，覆盖 articles.csv）
  python scripts/pubmed_search.py --domain $d --incremental
  # 2. 标注新文献（已标注的 PMID 自动跳过；失败的不写入，重跑即重试）
  python scripts/batch_annotate.py --domain $d --workers 16 --batch-size 50
  # 3. 更新统计文档
  python scripts/annotation_stats.py --domain $d
done

# 4. 本地预览（可选）
cd frontend && npm install && python3 scripts/convert_csv.py && npm run dev

# 5. 提交并推送到 main，GitHub Actions 会自动重新生成 JSON 并部署网站
git add data docs && git commit -m "Update articles" && git push
```

- 可以只更新某一个领域，`--domain` 默认是 `transcriptomics`。
- 耗时参考：抓取 1 万篇约 10 分钟；标注开 16 个并发，每秒约 2 篇。每篇约 3k tokens，因为 v4-flash 先推理再输出。
- 余额不足时会报 `402 Payment Required`，充值后重跑第 2 步即可补齐。
- 标题、年份等书目信息以 `articles.csv` 为准，每次抓取都会刷新。已不在检索结果中的文献（撤稿、重新索引）不会显示在网站上。
- 检索按年份分段，从 2016 年到当前年份逐年进行，因为 PubMed ESearch 单次最多返回 10,000 条；单年超过上限时脚本会报错，提示需要再拆分。

**修改检索式或标签体系**：编辑 `scripts/domains.py` 里对应领域的 `query` / `tags` / `technologies`。旧的标注不会自动更新；如果要全部重新标注，先删掉该领域的 `annotated_articles.csv` 再运行。

**新增一个领域**：在 `DOMAINS` 里加一项，在 `frontend/src/domains.ts` 里写上标签页名称，再把它加进 `frontend/scripts/convert_csv.py` 的 `DOMAINS` 列表，然后跑一遍上面的流程。

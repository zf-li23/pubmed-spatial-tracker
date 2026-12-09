# PubMed Spatial Tracker — Frontend

全静态 React + Vite 前端，按标签页（Transcriptomics / Proteomics / Multi-omics & Other）浏览、筛选和搜索 LLM 标注的空间组学文献。

## 快速开始

```bash
cd frontend

# 1. 安装依赖（仅首次）
npm install

# 2. 转换 CSV 数据（仅首次，或数据更新后）
python3 scripts/convert_csv.py

# 3. 启动开发服务器
npm run dev
# → 浏览器打开 http://localhost:5173

# 4. 生产构建
npm run build
# → 静态文件输出到 dist/
```

## 功能

| 功能 | 说明 |
|---|---|
| **紧凑浏览表格** | 7 列：Title / Year / Category / Tags / Technology / Bio Topic / Indicators |
| **文章详情页** | 点击标题进入，展示 PMID/DOI/Journal + Abstract + MeSH Terms + Keywords + LLM 标注 |
| **全局搜索** | 按 PMID、Title、DOI 实时搜索 |
| **多维度筛选** | Year / Category / Tags / Technology / Biological Topic / Journal |
| **PubMed 跳转** | 详情页 PMID 链接 → `https://pubmed.ncbi.nlm.nih.gov/{pmid}/` |
| **DOI 跳转** | 详情页 DOI 链接 → `https://doi.org/{doi}` |
| **小徽章** | 📊 Data（有新数据）、💻 Code（有新方法/工具）、置信度标签 |
| **分页** | 50 条/页，支持快速翻页 |

## 数据流程

```
data/<domain>/annotated_articles.csv  ──┐  (LLM 标注：category/tags/technology/...)
                                        ├── scripts/convert_csv.py ──→ public/data/<domain>.json
data/<domain>/articles.csv           ──┘  (PubMed 元数据：title/abstract/mesh_terms/...)
                                                                  └─→ public/data/index.json（可用的标签页及篇数）
```

每个领域（`transcriptomics` / `proteomics` / `multiomics`）以 PMID 为键合并两个 CSV，生成一份 JSON；网站按标签页按需加载。还没有数据的领域会被跳过，只有一个领域时不显示标签栏。

## 技术栈

- React 18 + TypeScript
- Vite 6
- 纯 CSS（无 UI 框架依赖）

## 数据来源

`public/data/*.json` 由 `scripts/convert_csv.py` 生成（CI 中自动执行，不提交到仓库），书目字段（标题、年份等）以 `articles.csv` 为准，合并 LLM 标注信息。

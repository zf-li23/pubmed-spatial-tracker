import { Article, DomainInfo, FilterOptions, FilterState } from './types';
import { DOMAIN_META } from './domains';

/** 读取可用的标签页列表（public/data/index.json） */
export async function loadDomains(): Promise<DomainInfo[]> {
  const resp = await fetch('./data/index.json');
  if (!resp.ok) throw new Error(`Failed to load data index: ${resp.status}`);
  const index: { id: string; count: number }[] = await resp.json();
  return index.map(d => ({
    id: d.id,
    count: d.count,
    label: DOMAIN_META[d.id]?.label ?? d.id,
    subtitle: DOMAIN_META[d.id]?.subtitle ?? '',
  }));
}

/** 加载一个领域的文章（public/data/<domain>.json） */
export async function loadArticles(domain: string): Promise<Article[]> {
  const resp = await fetch(`./data/${domain}.json`);
  if (!resp.ok) throw new Error(`Failed to load ${domain}: ${resp.status}`);
  return resp.json();
}

/** 根据筛选条件过滤文章 */
export function filterArticles(articles: Article[], f: FilterState): Article[] {
  return articles.filter(a => {
    // 默认隐藏边缘相关的文献
    if (!f.showPeripheral && a.relevance === 'peripheral') return false;

    // 搜索框：匹配 pmid / title / doi（大小写不敏感）
    if (f.search) {
      const q = f.search.toLowerCase();
      const matchSearch =
        a.pmid.includes(q) ||
        a.title.toLowerCase().includes(q) ||
        a.doi.toLowerCase().includes(q);
      if (!matchSearch) return false;
    }

    if (f.years.size > 0 && !f.years.has(a.pub_year)) return false;
    if (f.categories.size > 0 && !f.categories.has(a.category)) return false;
    // 多选字段：任一命中即可
    if (f.tags.size > 0 && !a.tags.some(t => f.tags.has(t))) return false;
    if (f.technologies.size > 0 && !a.technology.some(t => f.technologies.has(t))) return false;
    if (f.modalities.size > 0 && !(a.modalities ?? []).some(t => f.modalities.has(t))) return false;
    if (f.biologicalTopics.size > 0 && !f.biologicalTopics.has(a.biological_topic)) return false;
    if (f.journals.size > 0 && !f.journals.has(a.journal)) return false;

    return true;
  });
}

const uniqSorted = (xs: string[]) => [...new Set(xs)].filter(Boolean).sort();

/** 从文章列表中提取所有可选值 */
export function extractFilterOptions(articles: Article[]): FilterOptions {
  return {
    years: [...new Set(articles.map(a => a.pub_year))].sort((a, b) => +b - +a),
    categories: uniqSorted(articles.map(a => a.category)),
    tags: uniqSorted(articles.flatMap(a => a.tags)),
    technologies: uniqSorted(articles.flatMap(a => a.technology)),
    modalities: uniqSorted(articles.flatMap(a => a.modalities ?? [])),
    biologicalTopics: uniqSorted(articles.map(a => a.biological_topic)),
    journals: uniqSorted(articles.map(a => a.journal)),
    hasRelevance: articles.some(a => a.relevance),
    peripheralCount: articles.filter(a => a.relevance === 'peripheral').length,
  };
}

export const EMPTY_OPTIONS: FilterOptions = extractFilterOptions([]);

/** 构建空筛选状态 */
export function emptyFilter(): FilterState {
  return {
    search: '',
    years: new Set(),
    categories: new Set(),
    tags: new Set(),
    technologies: new Set(),
    biologicalTopics: new Set(),
    journals: new Set(),
    modalities: new Set(),
    showPeripheral: false,
  };
}

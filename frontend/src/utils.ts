import { Article, ArticleDetails, FilterOptions, FilterState, SiteIndex } from './types';
import { DOMAIN_META } from './domains';

async function getJson<T>(url: string): Promise<T> {
  const resp = await fetch(url);
  if (!resp.ok) throw new Error(`Failed to load ${url}: ${resp.status}`);
  return resp.json();
}

/** 读取标签页列表和总览统计（public/data/index.json） */
export async function loadIndex(): Promise<SiteIndex> {
  const index = await getJson<SiteIndex>('./data/index.json');
  index.domains = index.domains.map(d => ({ ...d, ...DOMAIN_META[d.id] ?? { label: d.id, subtitle: '', description: '' } }));
  return index;
}

// 同一个文件只请求一次：预加载和真正打开标签页共用同一个 Promise
const listCache = new Map<string, Promise<Article[]>>();
const detailCache = new Map<string, Promise<Record<string, ArticleDetails>>>();

/** 加载一个领域的文章列表（public/data/<domain>.json） */
export function loadArticles(domain: string): Promise<Article[]> {
  if (!listCache.has(domain)) {
    const p = getJson<Article[]>(`./data/${domain}.json`);
    p.catch(() => listCache.delete(domain));  // 失败后允许重试
    listCache.set(domain, p);
  }
  return listCache.get(domain)!;
}

/** 后台依次预加载多个领域（不并发，避免和当前页面抢带宽） */
export async function prefetchArticles(domains: string[], onReady?: (domain: string) => void) {
  for (const d of domains) {
    try {
      await loadArticles(d);
      onReady?.(d);
    } catch { /* 打开该标签页时会再报错 */ }
  }
}

const N_SHARDS = 64;  // 与 scripts/convert_csv.py 保持一致

/** 加载一篇文章的摘要 / MeSH / 关键词（按 PMID 分片存放） */
export async function loadDetails(domain: string, pmid: string): Promise<ArticleDetails | null> {
  const key = `${domain}/${Number(pmid) % N_SHARDS}`;
  if (!detailCache.has(key)) {
    const p = getJson<Record<string, ArticleDetails>>(`./data/details/${key}.json`);
    p.catch(() => detailCache.delete(key));
    detailCache.set(key, p);
  }
  return (await detailCache.get(key)!)[pmid] ?? null;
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

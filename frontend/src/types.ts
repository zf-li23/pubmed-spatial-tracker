/** 列表视图中的一篇文章（摘要 / MeSH / 关键词在 ArticleDetails 中按需加载） */
export interface Article {
  pmid: string;
  title: string;
  doi: string;
  pub_year: string;
  journal: string;
  // LLM 标注字段
  category: string;
  tags: string[];
  technology: string[];
  biological_topic: string;
  has_new_data: boolean;
  has_code: boolean;
  confidence: 'high' | 'medium' | 'low';
  // Only in some domains (proteomics, multi-omics)
  relevance?: 'core' | 'applied' | 'peripheral' | '';
  modalities?: string[];
}

/** 打开详情页时才加载的字段 */
export interface ArticleDetails {
  abstract: string;
  mesh_terms: string[];
  keywords: string[];
}

/** 一个标签页（领域）：index.json 中的统计 + domains.ts 中的说明 */
export interface DomainInfo {
  id: string;
  label: string;
  subtitle: string;
  description: string;
  count: number;
  shown: number;
  peripheral: number;
  this_year: number;
  with_data: number;
  with_code: number;
  top_technologies: string[];
}

export interface SiteIndex {
  built: string;
  unique_total: number;
  domains: DomainInfo[];
}

/** 筛选状态 */
export interface FilterState {
  search: string;
  years: Set<string>;
  categories: Set<string>;
  tags: Set<string>;
  technologies: Set<string>;
  biologicalTopics: Set<string>;
  journals: Set<string>;
  modalities: Set<string>;
  /** 是否显示 relevance = peripheral 的文献（仅对有 relevance 字段的领域生效） */
  showPeripheral: boolean;
}

/** 筛选器可选值 */
export interface FilterOptions {
  years: string[];
  categories: string[];
  tags: string[];
  technologies: string[];
  biologicalTopics: string[];
  journals: string[];
  modalities: string[];
  /** 该领域是否有 relevance 字段 */
  hasRelevance: boolean;
  peripheralCount: number;
}

export const RELEVANCE_MAP: Record<string, { label: string; title: string }> = {
  core:       { label: 'Core',       title: 'Spatial-omics method, technology, resource, or main data' },
  applied:    { label: 'Applied',    title: 'Study using spatial profiling as a substantial part' },
  peripheral: { label: 'Peripheral', title: 'Technique used marginally or without spatial analysis' },
};

/** 置信度对应的颜色与标签 */
export const CONFIDENCE_MAP: Record<string, { label: string; color: string; bg: string }> = {
  high:   { label: 'High',   color: '#1a7a1a', bg: '#d4edda' },
  medium: { label: 'Medium', color: '#8b6d00', bg: '#fff3cd' },
  low:    { label: 'Low',    color: '#8b1a1a', bg: '#f8d7da' },
};

/** 分类对应的颜色 */
export const CATEGORY_COLORS: Record<string, string> = {
  Research:      '#2563eb',
  Technology:    '#7c3aed',
  Review:        '#059669',
  Protocol:      '#d97706',
  'Data Resource': '#dc2626',
  Benchmark:     '#0891b2',
};

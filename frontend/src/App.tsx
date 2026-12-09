import { useState, useEffect, useMemo, useCallback, useRef } from 'react';
import { Article, DomainInfo, FilterState } from './types';
import { loadDomains, loadArticles, filterArticles, extractFilterOptions, emptyFilter, EMPTY_OPTIONS } from './utils';
import SearchBar from './components/SearchBar';
import FilterPanel from './components/FilterPanel';
import DataTable from './components/DataTable';
import ArticleDetail from './components/ArticleDetail';

/** 当前标签页保存在 URL hash 里（#proteomics），便于分享和刷新后保持 */
const hashDomain = () => decodeURIComponent(window.location.hash.replace(/^#/, ''));

export default function App() {
  const [domains, setDomains] = useState<DomainInfo[]>([]);
  const [domain, setDomain] = useState<string>('');
  const [articles, setArticles] = useState<Article[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filters, setFilters] = useState<FilterState>(emptyFilter);
  const [page, setPage] = useState(1);
  const [selectedArticle, setSelectedArticle] = useState<Article | null>(null);
  const cache = useRef<Record<string, Article[]>>({});

  // 读取标签页列表
  useEffect(() => {
    loadDomains()
      .then(ds => {
        setDomains(ds);
        const h = hashDomain();
        setDomain(ds.some(d => d.id === h) ? h : ds[0].id);
      })
      .catch(err => { setError(err.message); setLoading(false); });
  }, []);

  // 浏览器前进/后退切换标签页
  useEffect(() => {
    const onHash = () => {
      const h = hashDomain();
      if (domains.some(d => d.id === h)) setDomain(h);
    };
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  }, [domains]);

  // 切换标签页：加载数据（已加载过的直接用缓存），重置筛选和详情
  useEffect(() => {
    if (!domain) return;
    if (hashDomain() !== domain) window.history.replaceState(null, '', `#${domain}`);
    setFilters(emptyFilter());
    setSelectedArticle(null);
    if (cache.current[domain]) {
      setArticles(cache.current[domain]);
      setLoading(false);
      return;
    }
    setLoading(true);
    let cancelled = false;
    loadArticles(domain)
      .then(data => {
        cache.current[domain] = data;
        if (!cancelled) { setArticles(data); setLoading(false); }
      })
      .catch(err => { if (!cancelled) { setError(err.message); setLoading(false); } });
    return () => { cancelled = true; };
  }, [domain]);

  const switchDomain = useCallback((id: string) => {
    window.history.pushState(null, '', `#${id}`);
    setDomain(id);
  }, []);

  const filterOptions = useMemo(
    () => (articles.length === 0 ? EMPTY_OPTIONS : extractFilterOptions(articles)),
    [articles],
  );

  const filtered = useMemo(() => filterArticles(articles, filters), [articles, filters]);

  useEffect(() => { setPage(1); }, [filters]);

  const handleToggle = useCallback((key: keyof FilterState, value: string) => {
    setFilters(prev => {
      const nextSet = new Set(prev[key] as Set<string>);
      if (nextSet.has(value)) nextSet.delete(value);
      else nextSet.add(value);
      return { ...prev, [key]: nextSet };
    });
  }, []);

  const handleSearch = useCallback((v: string) => {
    setFilters(prev => ({ ...prev, search: v }));
  }, []);

  const handleShowPeripheral = useCallback((v: boolean) => {
    setFilters(prev => ({ ...prev, showPeripheral: v }));
  }, []);

  const handleClearAll = useCallback(() => {
    setFilters(prev => ({ ...emptyFilter(), showPeripheral: prev.showPeripheral }));
  }, []);

  // 统计（随 peripheral 开关变化，与表格口径一致）
  const stats = useMemo(() => {
    const shown = filters.showPeripheral ? articles : articles.filter(a => a.relevance !== 'peripheral');
    return {
      total: shown.length,
      withData: shown.filter(a => a.has_new_data).length,
      withCode: shown.filter(a => a.has_code).length,
    };
  }, [articles, filters.showPeripheral]);

  const current = domains.find(d => d.id === domain);

  if (error) {
    return (
      <div className="app-error">
        <h2>Failed to load data</h2>
        <p>{error}</p>
        <p className="error-hint">Make sure you have run <code>python3 scripts/convert_csv.py</code> to generate <code>public/data/</code>.</p>
      </div>
    );
  }

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-left">
          <h1>PubMed Spatial Tracker</h1>
          <p className="header-subtitle">{current?.subtitle ?? 'LLM-annotated spatial omics literature'}</p>
        </div>
        {!loading && (
          <div className="header-stats">
            <div className="stat">
              <span className="stat-num">{stats.total.toLocaleString()}</span>
              <span className="stat-label">Articles</span>
            </div>
            <div className="stat">
              <span className="stat-num">{stats.withData.toLocaleString()}</span>
              <span className="stat-label">With Data</span>
            </div>
            <div className="stat">
              <span className="stat-num">{stats.withCode.toLocaleString()}</span>
              <span className="stat-label">With Code</span>
            </div>
          </div>
        )}
      </header>

      {domains.length > 1 && (
        <nav className="domain-tabs" role="tablist">
          {domains.map(d => (
            <button
              key={d.id}
              role="tab"
              aria-selected={d.id === domain}
              className={`domain-tab ${d.id === domain ? 'active' : ''}`}
              onClick={() => switchDomain(d.id)}
            >
              {d.label}
              <span className="domain-tab-count">{d.count.toLocaleString()}</span>
            </button>
          ))}
        </nav>
      )}

      {loading ? (
        <div className="app-loading">
          <div className="spinner" />
          <p>Loading {current ? `${current.count.toLocaleString()} ${current.label.toLowerCase()} ` : ''}articles…</p>
        </div>
      ) : selectedArticle ? (
        <div className="main-area">
          <main className="content">
            <ArticleDetail article={selectedArticle} onBack={() => setSelectedArticle(null)} />
          </main>
        </div>
      ) : (
        <>
          <div className="search-row">
            <SearchBar value={filters.search} onChange={handleSearch} />
            <span className="result-count">
              {filtered.length.toLocaleString()} results
              {filters.search && ` for "${filters.search}"`}
            </span>
          </div>

          <div className="main-area">
            <FilterPanel
              options={filterOptions}
              filters={filters}
              onToggle={handleToggle}
              onShowPeripheral={handleShowPeripheral}
              onClearAll={handleClearAll}
            />
            <main className="content">
              <DataTable
                articles={filtered}
                page={page}
                onPageChange={setPage}
                onArticleClick={setSelectedArticle}
              />
            </main>
          </div>
        </>
      )}

      <footer className="app-footer">
        <p>
          PubMed Spatial Tracker · LLM annotations by DeepSeek ·{' '}
          <a href="https://pubmed.ncbi.nlm.nih.gov/" target="_blank" rel="noopener noreferrer">PubMed</a>
        </p>
      </footer>
    </div>
  );
}

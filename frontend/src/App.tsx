import { useState, useEffect, useMemo, useCallback } from 'react';
import { Article, FilterState, SiteIndex } from './types';
import { loadIndex, loadArticles, prefetchArticles, filterArticles, extractFilterOptions, emptyFilter, EMPTY_OPTIONS } from './utils';
import { OVERVIEW } from './domains';
import Overview from './components/Overview';
import SearchBar from './components/SearchBar';
import FilterPanel from './components/FilterPanel';
import DataTable from './components/DataTable';
import ArticleDetail from './components/ArticleDetail';

/** 当前页面保存在 URL hash 里（#proteomics），没有 hash 时显示总览页 */
const hashPage = () => decodeURIComponent(window.location.hash.replace(/^#/, '')) || OVERVIEW;

export default function App() {
  const [index, setIndex] = useState<SiteIndex | null>(null);
  const [page, setPageId] = useState<string>(hashPage);
  const [ready, setReady] = useState<Set<string>>(new Set());
  const [articles, setArticles] = useState<Article[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [filters, setFilters] = useState<FilterState>(emptyFilter);
  const [pageNum, setPageNum] = useState(1);
  const [selectedArticle, setSelectedArticle] = useState<Article | null>(null);

  const domains = index?.domains ?? [];
  const isOverview = page === OVERVIEW || !domains.some(d => d.id === page);
  const domain = isOverview ? '' : page;
  const current = domains.find(d => d.id === domain);

  // 读取 index.json，然后在后台依次预加载各标签页（当前标签页优先）
  useEffect(() => {
    loadIndex()
      .then(idx => {
        setIndex(idx);
        const first = hashPage();
        const order = [...idx.domains.map(d => d.id)].sort((a, b) => (a === first ? -1 : b === first ? 1 : 0));
        prefetchArticles(order, id => setReady(r => new Set(r).add(id)));
      })
      .catch(err => setError(err.message));
  }, []);

  // 浏览器前进 / 后退
  useEffect(() => {
    const onHash = () => setPageId(hashPage());
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  }, []);

  // 打开一个标签页：用预加载的数据，重置筛选和详情
  useEffect(() => {
    setFilters(emptyFilter());
    setSelectedArticle(null);
    if (!domain) return;
    let cancelled = false;
    setLoading(true);
    loadArticles(domain)
      .then(data => { if (!cancelled) { setArticles(data); setLoading(false); } })
      .catch(err => { if (!cancelled) { setError(err.message); setLoading(false); } });
    return () => { cancelled = true; };
  }, [domain]);

  const navigate = useCallback((id: string) => {
    window.history.pushState(null, '', id === OVERVIEW ? window.location.pathname : `#${id}`);
    setPageId(id);
    window.scrollTo(0, 0);
  }, []);

  const filterOptions = useMemo(
    () => (articles.length === 0 ? EMPTY_OPTIONS : extractFilterOptions(articles)),
    [articles],
  );

  const filtered = useMemo(() => filterArticles(articles, filters), [articles, filters]);

  useEffect(() => { setPageNum(1); }, [filters]);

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
    if (isOverview || !current) {
      return index ? [
        { num: index.unique_total, label: 'Articles' },
        { num: index.domains.length, label: 'Modalities' },
      ] : [];
    }
    const shown = filters.showPeripheral ? articles : articles.filter(a => a.relevance !== 'peripheral');
    return [
      { num: shown.length, label: 'Articles' },
      { num: shown.filter(a => a.has_new_data).length, label: 'With Data' },
      { num: shown.filter(a => a.has_code).length, label: 'With Code' },
    ];
  }, [isOverview, current, index, articles, filters.showPeripheral]);

  if (error) {
    return (
      <div className="app-error">
        <h2>Failed to load data</h2>
        <p>{error}</p>
        <p className="error-hint">Make sure you have run <code>python3 scripts/convert_csv.py</code> to generate <code>public/data/</code>.</p>
      </div>
    );
  }

  const showSpinner = !index || (!isOverview && loading);

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-left">
          <h1>
            <a href={window.location.pathname} className="header-home" onClick={e => { e.preventDefault(); navigate(OVERVIEW); }}>
              PubMed Spatial Tracker
            </a>
          </h1>
          <p className="header-subtitle">{current?.subtitle ?? 'LLM-annotated spatial omics literature from PubMed'}</p>
        </div>
        {!showSpinner && (
          <div className="header-stats">
            {stats.map(s => (
              <div className="stat" key={s.label}>
                <span className="stat-num">{s.num.toLocaleString()}</span>
                <span className="stat-label">{s.label}</span>
              </div>
            ))}
          </div>
        )}
      </header>

      {index && (
        <nav className="domain-tabs" role="tablist">
          <button
            role="tab"
            aria-selected={isOverview}
            className={`domain-tab ${isOverview ? 'active' : ''}`}
            onClick={() => navigate(OVERVIEW)}
          >
            Overview
          </button>
          {domains.map(d => (
            <button
              key={d.id}
              role="tab"
              aria-selected={d.id === domain}
              className={`domain-tab ${d.id === domain ? 'active' : ''}`}
              onClick={() => navigate(d.id)}
            >
              {d.label}
              <span className="domain-tab-count">{d.count.toLocaleString()}</span>
            </button>
          ))}
        </nav>
      )}

      {showSpinner ? (
        <div className="app-loading">
          <div className="spinner" />
          <p>Loading {current ? `${current.count.toLocaleString()} ${current.label.toLowerCase()} articles` : ''}…</p>
        </div>
      ) : isOverview ? (
        <Overview index={index} ready={ready} onOpen={navigate} />
      ) : selectedArticle ? (
        <div className="main-area">
          <main className="content">
            <ArticleDetail article={selectedArticle} domain={domain} onBack={() => setSelectedArticle(null)} />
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
                page={pageNum}
                onPageChange={setPageNum}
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

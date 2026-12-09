import { SiteIndex } from '../types';

interface OverviewProps {
  index: SiteIndex;
  /** 已在后台加载完成的标签页 */
  ready: Set<string>;
  onOpen: (domain: string) => void;
}

const fmt = (n: number) => n.toLocaleString();

/** 首页：介绍各标签页并提供入口，同时给后台预加载留出时间 */
export default function Overview({ index, ready, onOpen }: OverviewProps) {
  const year = new Date().getFullYear();

  return (
    <div className="overview">
      <section className="overview-intro">
        <h2>Spatial omics literature, organised by modality</h2>
        <p>
          Every PubMed article matching a curated query is labelled by an LLM with its article type,
          analysis methods, profiling technologies and biological topic. Pick a modality to browse,
          filter and search.
        </p>
      </section>

      <div className="overview-cards">
        {index.domains.map(d => (
          <article key={d.id} className="overview-card">
            <header className="overview-card-head">
              <h3>{d.label}</h3>
              <span className="overview-count">{fmt(d.count)}</span>
            </header>
            <p className="overview-desc">{d.description}</p>

            <dl className="overview-facts">
              <div><dt>In {year}</dt><dd>{fmt(d.this_year)}</dd></div>
              <div><dt>With new data</dt><dd>{fmt(d.with_data)}</dd></div>
              <div><dt>With code</dt><dd>{fmt(d.with_code)}</dd></div>
            </dl>

            {d.peripheral > 0 && (
              <p className="overview-note">
                {fmt(d.shown)} shown by default; {fmt(d.peripheral)} peripheral articles hidden (can be shown with a filter).
              </p>
            )}

            {d.top_technologies.length > 0 && (
              <div className="overview-techs">
                {d.top_technologies.map(t => <span key={t} className="tech-chip">{t}</span>)}
              </div>
            )}

            <button className="overview-open" onClick={() => onOpen(d.id)} aria-label={`Browse ${d.label}`}>
              Browse →
              <span className={`overview-status ${ready.has(d.id) ? 'is-ready' : ''}`}>
                {ready.has(d.id) ? 'ready' : 'loading…'}
              </span>
            </button>
          </article>
        ))}
      </div>

      <p className="overview-footnote">
        {fmt(index.unique_total)} unique articles in total. Tabs use separate queries, so an article can
        appear in more than one tab, labelled with that tab's taxonomy. Data built {index.built}.
      </p>
    </div>
  );
}

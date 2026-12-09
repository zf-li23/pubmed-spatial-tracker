#!/usr/bin/env python3
"""
For each domain under data/, merge annotated_articles.csv + articles.csv (keyed by PMID) into
  - public/data/<domain>.json             list view: everything except abstract / MeSH / keywords
  - public/data/details/<domain>/<k>.json abstract / MeSH / keywords, sharded by PMID % N_SHARDS,
                                          fetched only when an article is opened
and write public/data/index.json (available domains + summary numbers for the overview page).

Usage:
    python3 scripts/convert_csv.py

Bibliographic fields (title, DOI, year, journal, abstract, MeSH, keywords) come from
articles.csv, which is refreshed on every fetch; LLM labels come from annotated_articles.csv.
Annotated articles no longer returned by the PubMed query are left out.
"""

import csv
import json
import os
import shutil
import sys
from collections import Counter
from datetime import date

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.dirname(SCRIPT_DIR)
DATA_ROOT = os.path.join(FRONTEND_DIR, '..', 'data')
OUT_DIR = os.path.join(FRONTEND_DIR, 'public', 'data')

# Tab order on the website; a domain without data yet is skipped.
DOMAINS = ['transcriptomics', 'proteomics', 'multiomics']
DETAIL_FIELDS = ['abstract', 'mesh_terms', 'keywords']
N_SHARDS = 64  # must match frontend/src/utils.ts

csv.field_size_limit(10**9)


def parse_bool(val: str) -> bool:
    return val.strip().lower() in ('true', '1', 'yes')


def split_semicolon(val: str) -> list[str]:
    return [t.strip() for t in (val or '').split(';') if t.strip()]


def convert(domain: str) -> dict | None:
    src = os.path.join(DATA_ROOT, domain)
    annotated_path = os.path.join(src, 'annotated_articles.csv')
    articles_path = os.path.join(src, 'articles.csv')
    if not (os.path.exists(annotated_path) and os.path.exists(articles_path)):
        print(f"⏭  {domain}: no data yet, skipped")
        return None

    meta: dict[str, dict] = {}
    with open(articles_path, encoding='utf-8') as f:
        for row in csv.DictReader(f):
            meta[row['pmid'].strip()] = row

    articles, missing = [], 0
    with open(annotated_path, encoding='utf-8') as f:
        for row in csv.DictReader(f):
            pid = row['pmid'].strip()
            m = meta.get(pid)
            if m is None:
                missing += 1
                continue
            if not row['category'].strip():
                continue  # failed annotation
            article = {
                'pmid': pid,
                'title': m.get('title', '').strip(),
                'doi': m.get('doi', '').strip(),
                'abstract': m.get('abstract', '').strip(),
                'pub_year': m.get('pub_year', '').strip(),
                'journal': m.get('journal', '').strip(),
                'mesh_terms': split_semicolon(m.get('mesh_terms', '')),
                'keywords': split_semicolon(m.get('keywords', '')),
                'category': row['category'].strip(),
                'tags': split_semicolon(row['tags']),
                'technology': split_semicolon(row['technology']),
                'biological_topic': row['biological_topic'].strip(),
                'has_new_data': parse_bool(row['has_new_data']),
                'has_code': parse_bool(row['has_code']),
                'confidence': row['confidence'].strip() or 'medium',
            }
            # Domain-specific fields (present only in some domains' CSVs)
            if 'relevance' in row:
                article['relevance'] = row['relevance'].strip()
            if 'modalities' in row:
                article['modalities'] = split_semicolon(row['modalities'])
            articles.append(article)

    # Newest first: by publication year, then by PMID (assigned in indexing order)
    articles.sort(key=lambda a: (a['pub_year'], int(a['pmid']) if a['pmid'].isdigit() else 0), reverse=True)

    shards: dict[int, dict] = {}
    for a in articles:
        shards.setdefault(int(a['pmid']) % N_SHARDS, {})[a['pmid']] = {k: a.pop(k) for k in DETAIL_FIELDS}
    detail_dir = os.path.join(OUT_DIR, 'details', domain)
    shutil.rmtree(detail_dir, ignore_errors=True)
    os.makedirs(detail_dir)
    for k, rows in shards.items():
        with open(os.path.join(detail_dir, f'{k}.json'), 'w', encoding='utf-8') as f:
            json.dump(rows, f, ensure_ascii=False, separators=(',', ':'))

    out_path = os.path.join(OUT_DIR, f'{domain}.json')
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(articles, f, ensure_ascii=False, separators=(',', ':'))
    size_mb = os.path.getsize(out_path) / (1024 * 1024)
    print(f"✅ {domain}: {len(articles)} articles → {out_path} ({size_mb:.1f} MB) + {len(shards)} detail shards")
    if missing:
        print(f"   skipped {missing} annotated articles no longer in articles.csv")

    shown = [a for a in articles if a.get('relevance') != 'peripheral']
    this_year = str(date.today().year)
    return {
        'id': domain,
        'count': len(articles),
        'shown': len(shown),
        'peripheral': len(articles) - len(shown),
        'this_year': sum(a['pub_year'] == this_year for a in articles),
        'with_data': sum(a['has_new_data'] for a in shown),
        'with_code': sum(a['has_code'] for a in shown),
        'top_technologies': [t for t, _ in Counter(t for a in shown for t in a['technology']
                                                   if not t.startswith('Other')).most_common(6)],
        'pmids': {a['pmid'] for a in articles},
    }


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    domains = [s for s in (convert(d) for d in DOMAINS) if s and s['count']]
    if not domains:
        print("ERROR: no domain data found under data/", file=sys.stderr)
        sys.exit(1)
    unique = set().union(*(d.pop('pmids') for d in domains))
    index = {'built': date.today().isoformat(), 'unique_total': len(unique), 'domains': domains}
    with open(os.path.join(OUT_DIR, 'index.json'), 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False)
    print(f"✅ index: {len(domains)} domains, {len(unique)} unique articles")
    stale = os.path.join(OUT_DIR, 'articles.json')  # pre-tabs output
    if os.path.exists(stale):
        os.remove(stale)


if __name__ == '__main__':
    main()

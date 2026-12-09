"""PubMed search & fetch for spatial transcriptomics literature.
- Prefer Biopython Entrez when available
- CLI args: --domain, --batch, --out, --incremental
- Per-batch incremental save and robust retries/timeouts
"""
import argparse
import os
import sys
import time
from pathlib import Path
from typing import List, Optional

try:
    from Bio import Entrez
    HAVE_ENTREZ = True
except Exception:
    HAVE_ENTREZ = False

import pandas as pd
from tqdm import tqdm

from domains import DOMAINS, data_dir

# Defaults
# NCBI asks for a contact email on E-utilities requests; set NCBI_EMAIL in your shell.
EMAIL = os.environ.get("NCBI_EMAIL", "")
OUT_PATH = "data/transcriptomics/articles.csv"
START_YEAR = 2016
END_YEAR = time.localtime().tm_year  # always include the current year
# ESearch returns at most 10,000 IDs per query, so search one publication year at a time.
ESEARCH_LIMIT = 9999


def search_all(query: str, search_fn, start: int = START_YEAR, end: int = END_YEAR) -> List[str]:
    seen, pmids = set(), []
    for year in range(start, end + 1):
        ids = search_fn(f'({query}) AND {year}[dp]', retmax=ESEARCH_LIMIT)
        if len(ids) >= ESEARCH_LIMIT:
            raise RuntimeError(f'{year}: {len(ids)} hits reaches the ESearch cap; split this year further')
        print(f'  {year}: {len(ids)}')
        for i in ids:
            if i not in seen:
                seen.add(i)
                pmids.append(i)
    return pmids


def search_pubmed_entrez(query: str, retmax: int = 20000) -> List[str]:
    Entrez.email = EMAIL
    handle = Entrez.esearch(db="pubmed", term=query, retmax=retmax)
    res = Entrez.read(handle)
    handle.close()
    return res.get("IdList", [])


def fetch_details_entrez(pmids, batch=200, save_every=2,
                         out=OUT_PATH, incremental=True):
    articles = []
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    total = len(pmids)
    for i in tqdm(range(0, total, batch), desc="Fetching", unit="batch"):
        batch_ids = pmids[i:i+batch]
        for attempt in range(3):
            try:
                handle = Entrez.efetch(db="pubmed", id=','.join(batch_ids), retmode="xml")
                batch_results = Entrez.read(handle)
                handle.close()
                # batch_results may contain PubmedArticle elements
                for rec in batch_results.get("PubmedArticle", []):
                    articles.append(_parse_entrez_record(rec))
                break
            except Exception:
                time.sleep(2)
        time.sleep(0.35)
        if incremental and (i // batch) % save_every == 0 and i > 0:
            _save_partial(articles, out)
    return articles


def _parse_entrez_record(record: dict) -> dict:
    # Similar parsing to script.py's parse_article
    medline = record.get("MedlineCitation", {})
    article = medline.get("Article", {})
    pmid = str(medline.get("PMID", ""))
    # DOI
    doi = ""
    for aid in record.get("PubmedData", {}).get("ArticleIdList", []):
        try:
            if getattr(aid, 'attributes', {}).get('IdType') == 'doi':
                doi = str(aid)
                break
        except Exception:
            continue
    title = article.get("ArticleTitle", "")
    journal = article.get("Journal", {}).get("Title", "")
    pub_year = ""
    pub_date = article.get("Journal", {}).get("JournalIssue", {}).get("PubDate", {})
    if isinstance(pub_date, dict):
        pub_year = pub_date.get("Year", "") or (pub_date.get("MedlineDate", "")[:4] if pub_date.get("MedlineDate") else "")
    abstract_texts = article.get("Abstract", {}).get("AbstractText", [])
    abstract = " ".join([str(t) for t in abstract_texts]) if abstract_texts else ""
    mesh_terms = []
    for mesh in medline.get("MeshHeadingList", []):
        desc = mesh.get("DescriptorName")
        if desc:
            mesh_terms.append(str(desc))
    mesh_str = "; ".join(mesh_terms)
    keywords = []
    kwlist = medline.get("KeywordList", [])
    if kwlist:
        for kw in kwlist[0]:
            keywords.append(str(kw))
    keywords_str = "; ".join(keywords)
    return {
        "pmid": pmid,
        "doi": doi,
        "title": title,
        "abstract": abstract,
        "pub_year": pub_year,
        "journal": journal,
        "mesh_terms": mesh_str,
        "keywords": keywords_str,
    }


def _save_partial(records: List[dict], out: str):
    if not records:
        return
    df = pd.DataFrame(records)
    # overwrite partial file to keep latest progress
    df.to_csv(out, index=False)


def search_pubmed_fallback(query: str, retmax: int = 20000) -> List[str]:
    # lightweight fallback using NCBI URL (no Entrez dependency)
    import urllib.request, urllib.parse, xml.etree.ElementTree as ET
    BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    params = {'db': 'pubmed', 'term': query, 'retmax': retmax, 'tool': 'pubmed_tracker'}
    if EMAIL:
        params['email'] = EMAIL
    url = f"{BASE}/esearch.fcgi?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=30) as r:
        txt = r.read().decode()
    root = ET.fromstring(txt)
    return [e.text for e in root.findall('.//Id') if e.text]


def fetch_details_fallback(pmids: List[str], batch: int = 100, save_every: int = 5, out: str = OUT_PATH, incremental: bool = True):
    import urllib.request, urllib.parse, xml.etree.ElementTree as ET
    BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    records = []
    total = len(pmids)
    for i in tqdm(range(0, total, batch), desc="Fetching", unit="batch"):
        batch_ids = pmids[i:i+batch]
        params = {'db': 'pubmed', 'id': ','.join(batch_ids), 'retmode': 'xml', 'tool': 'pubmed_tracker'}
        if EMAIL:
            params['email'] = EMAIL
        data = urllib.parse.urlencode(params).encode()
        xml = None
        for attempt in range(5):
            try:
                with urllib.request.urlopen(f"{BASE}/efetch.fcgi", data=data, timeout=120) as r:
                    xml = r.read().decode()
                break
            except Exception:
                time.sleep(2 * (attempt + 1))
        if xml is None:
            raise RuntimeError(f'efetch failed for batch starting at {i}')
        # parse xml
        root = ET.fromstring(xml)
        for art in root.findall('.//PubmedArticle'):
            med = art.find('MedlineCitation')
            if med is None:
                continue
            pmid = med.findtext('PMID', '')
            a = med.find('Article')
            if a is None:
                continue
            text = lambda el: ''.join(el.itertext()).strip() if el is not None else ''
            title = text(a.find('ArticleTitle'))
            abstract = ' '.join(text(p) for p in a.findall('.//AbstractText'))
            mesh = [h.findtext('DescriptorName', '') for h in med.findall('.//MeshHeading')]
            keywords = [text(k) for k in med.findall('.//KeywordList/Keyword')]
            journal = a.findtext('Journal/Title', '')
            doi = ''
            for aid in art.findall('PubmedData/ArticleIdList/ArticleId'):
                if aid.get('IdType') == 'doi':
                    doi = (aid.text or '').strip()
                    break
            pd_el = a.find('Journal/JournalIssue/PubDate')
            pub_year = ''
            if pd_el is not None:
                pub_year = (pd_el.findtext('Year') or pd_el.findtext('MedlineDate') or '')[:4]
            records.append({
                'pmid': pmid, 'doi': doi, 'title': title, 'abstract': abstract,
                'pub_year': pub_year, 'journal': journal,
                'mesh_terms': '; '.join(mesh), 'keywords': '; '.join(keywords),
            })
        time.sleep(0.35)
        if incremental and (i // batch) % save_every == 0 and i > 0:
            _save_partial(records, out)
    return records


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--domain', choices=list(DOMAINS), default='transcriptomics',
                   help='which tab / PubMed query to fetch (queries live in domains.py)')
    p.add_argument('--batch', type=int, default=100)
    p.add_argument('--out', type=str, default=None, help='default: data/<domain>/articles.csv')
    p.add_argument('--incremental', action='store_true')
    p.add_argument('--save-every', type=int, default=5, help='save partial file every N batches')
    args = p.parse_args(argv)
    args.out = args.out or str(data_dir(args.domain) / 'articles.csv')
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    query = DOMAINS[args.domain]['query']

    print('Searching PubMed...')
    if HAVE_ENTREZ:
        pmids = search_all(query, search_pubmed_entrez)
    else:
        pmids = search_all(query, search_pubmed_fallback)
    print(f'Found {len(pmids)} articles')
    if HAVE_ENTREZ:
        arts = fetch_details_entrez(pmids, batch=args.batch, save_every=args.save_every, out=args.out, incremental=args.incremental)
    else:
        arts = fetch_details_fallback(pmids, batch=args.batch, save_every=args.save_every, out=args.out, incremental=args.incremental)
    # final save
    if arts:
        _save_partial(arts, args.out)
        print(f'Saved {len(arts)} articles to {args.out}')
    else:
        print('No articles fetched.')


if __name__ == '__main__':
    main()

"""DeepSeek batch annotation. Taxonomy and prompts per domain live in domains.py."""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import requests
from tqdm import tqdm


from domains import DOMAINS, data_dir, required_fields, system_prompt, user_prompt_template


# ---------------------------------------------------------------------------
# API Client
# ---------------------------------------------------------------------------

def call_deepseek(
    title, abstract, mesh_terms, keywords,
    api_key,
    domain="transcriptomics",
    model="deepseek-v4-flash",
    base_url="https://api.deepseek.com",
    timeout=120,
    max_retries=5,
):
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    user_content = user_prompt_template(domain).format(
        title=title,
        abstract=abstract[:3000],
        mesh_terms=mesh_terms,
        keywords=keywords,
    )
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt(domain)},
            {"role": "user", "content": user_content},
        ],
        "temperature": 0.05,
        "max_tokens": 4096,  # v4-flash reasons first; reasoning tokens count toward this cap
        "response_format": {"type": "json_object"},
    }

    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.post(
                f"{base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=timeout,
            )
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]

            parsed = json.loads(content)
            for field in required_fields(domain):
                if field not in parsed:
                    raise ValueError(f"Missing field: {field}")
            for bf in ["has_new_data", "has_code", "is_preprint"]:
                if isinstance(parsed.get(bf), str):
                    parsed[bf] = parsed[bf].lower() in ("true", "yes", "y")
                parsed[bf] = bool(parsed.get(bf, False))

            return parsed

        except (requests.exceptions.RequestException, json.JSONDecodeError,
                ValueError, KeyError) as e:
            if attempt < max_retries:
                wait = 2 ** attempt
                print(f"  [Retry {attempt}/{max_retries}] {e} — waiting {wait}s",
                      flush=True)
                time.sleep(wait)
            else:
                print(f"  [FAILED] {e}", flush=True)
                return None

    return None


def _make_record(row, annot, extra_fields=()):
    rec = {
        "pmid": str(row.get("pmid", "")),
        "title": row.get("title", ""),
        "doi": row.get("doi", ""),
        "pub_year": row.get("pub_year", ""),
        "journal": row.get("journal", ""),
        "category": annot.get("category", ""),
        "tags": "; ".join(annot.get("tags", [])),
        "technology": "; ".join(annot.get("technology", [])),
        "biological_topic": annot.get("biological_topic") or "",
        "has_new_data": annot.get("has_new_data", False),
        "has_code": annot.get("has_code", False),
        "is_preprint": annot.get("is_preprint", False),
        "confidence": annot.get("confidence", ""),
    }
    for f in extra_fields:
        v = annot.get(f["name"])
        if f["kind"] == "list":
            rec[f["name"]] = "; ".join(v) if isinstance(v, list) else (v or "")
        else:
            rec[f["name"]] = v or ""
    return rec


def annotate_batch(
    articles,
    api_key,
    model="deepseek-v4-flash",
    base_url="https://api.deepseek.com",
    batch_size=10,
    sleep_per_article=0.2,
    out="data/transcriptomics/annotated_articles.csv",
    start_from=0,
    workers=8,
    domain="transcriptomics",
):
    """Annotate every article whose PMID is not yet in `out`, `workers` requests at a time.

    Failed calls are not written, so re-running the script retries them.
    Existing rows with an empty category (failures from older runs) are retried too.
    """
    Path(out).parent.mkdir(parents=True, exist_ok=True)

    results = []
    if os.path.isfile(out):
        try:
            existing = pd.read_csv(out, dtype=str, keep_default_na=False)
            results = [r for r in existing.to_dict("records") if r.get("category", "").strip()]
            dropped = len(existing) - len(results)
            print(f"   ↻ Found existing output: {len(results)} annotations loaded — will skip these PMIDs"
                  + (f" ({dropped} empty rows will be retried)" if dropped else ""))
        except (pd.errors.EmptyDataError, KeyError):
            print("   ⚠️  Could not read existing output — starting fresh")
    done = {str(r["pmid"]) for r in results}

    todo = [articles.iloc[i] for i in range(start_from, len(articles))
            if str(articles.iloc[i].get("pmid", "")) not in done]
    print(f"   {len(todo)} articles to annotate with {workers} workers")

    def work(row):
        annot = call_deepseek(
            title=str(row.get("title", "")),
            abstract=str(row.get("abstract", "")),
            mesh_terms=str(row.get("mesh_terms", "")),
            keywords=str(row.get("keywords", "")),
            api_key=api_key,
            domain=domain,
            model=model,
            base_url=base_url,
        )
        time.sleep(sleep_per_article)
        return row, annot

    failed = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(work, row) for row in todo]
        for n, fut in enumerate(tqdm(as_completed(futures), total=len(futures),
                                     desc="Annotating", unit="article"), 1):
            row, annot = fut.result()
            if annot:
                results.append(_make_record(row, annot, DOMAINS[domain]["extra_fields"]))
            else:
                failed += 1
            if n % batch_size == 0:
                pd.DataFrame(results).to_csv(out, index=False)

    if results:
        pd.DataFrame(results).to_csv(out, index=False)
        print(f"\n✅ Saved {len(results)} annotations to {out}")
    if failed:
        print(f"⚠️  {failed} articles failed and were not saved — re-run to retry them")

    return results


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--domain", choices=list(DOMAINS), default="transcriptomics",
                   help="Which tab / taxonomy to annotate (default: %(default)s)")
    p.add_argument("--input", default=None,
                   help="Input CSV (default: data/<domain>/articles.csv)")
    p.add_argument("--output", default=None,
                   help="Output CSV (default: data/<domain>/annotated_articles.csv)")
    p.add_argument("--model", default="deepseek-v4-flash",
                   help="DeepSeek model name (default: %(default)s)")
    p.add_argument("--base-url", default="https://api.deepseek.com",
                   help="API base URL (default: %(default)s)")
    p.add_argument("--batch-size", type=int, default=10,
                   help="How often to save incremental output (default: %(default)d)")
    p.add_argument("--sleep", type=float, default=0.2,
                   help="Seconds between API calls (default: %(default).1f)")
    p.add_argument("--workers", type=int, default=8,
                   help="Concurrent API requests (default: %(default)d)")
    p.add_argument("--max-articles", type=int, default=None,
                   help="Limit number of articles to annotate (for testing)")
    p.add_argument("--start-from", type=int, default=0,
                   help="Resume from this row index (default: 0)")
    p.add_argument("--api-key", default=None,
                   help="DeepSeek API key. If not set, reads DEEPSEEK_API_KEY env var.")
    args = p.parse_args(argv)
    args.input = args.input or str(data_dir(args.domain) / "articles.csv")
    args.output = args.output or str(data_dir(args.domain) / "annotated_articles.csv")

    api_key = args.api_key or os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        print("❌ API key required. Set --api-key or DEEPSEEK_API_KEY environment variable.")
        sys.exit(1)

    print("📖 Reading articles...")
    df = pd.read_csv(args.input, dtype=str, keep_default_na=False)
    print(f"   Loaded {len(df)} articles from {args.input}")

    if args.max_articles:
        df = df.iloc[:args.max_articles]
        print(f"   Annotating first {len(df)} articles (--max-articles)")

    print(f"🤖 Annotating [{args.domain}] with {args.model} via {args.base_url}")
    print(f"   Batch size (save interval): {args.batch_size}")
    print(f"   Sleep between calls: {args.sleep}s")
    if args.start_from > 0:
        print(f"   Resuming from row {args.start_from}")
    elif os.path.isfile(args.output):
        print(f"   ⏩ Auto-resume enabled — will skip already-annotated PMIDs")

    results = annotate_batch(
        articles=df,
        api_key=api_key,
        model=args.model,
        base_url=args.base_url,
        batch_size=args.batch_size,
        sleep_per_article=args.sleep,
        out=args.output,
        start_from=args.start_from,
        workers=args.workers,
        domain=args.domain,
    )

    if results:
        rdf = pd.DataFrame(results)
        print("\n📊 Annotation Summary:")
        print(f"   Total annotated: {len(rdf)}")
        cat_counts = rdf["category"].value_counts()
        for cat, cnt in cat_counts.items():
            print(f"   → {cat}: {cnt} ({100*cnt/len(rdf):.1f}%)")

        common_tags = []
        all_tags = []
        for tags_str in rdf["tags"].dropna():
            all_tags.extend([t.strip() for t in tags_str.split(";") if t.strip()])
        if all_tags:
            from collections import Counter
            common_tags = Counter(all_tags).most_common(10)
            print(f"\n   Top-10 data analysis tags:")
            for tag, cnt in common_tags:
                print(f"   → {tag}: {cnt}")

        report_path = args.output.replace(".csv", "_report.json")
        with open(report_path, "w") as f:
            json.dump({
                "total": len(rdf),
                "category_distribution": cat_counts.to_dict(),
                "top_tags": dict(common_tags),
            }, f, indent=2)
        print(f"\n📄 Report saved to {report_path}")


if __name__ == "__main__":
    main()

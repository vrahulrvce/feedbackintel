"""
Load real Play Store app reviews into FeedbackIntel.
Source: sealuzh/app_reviews (288k reviews, Parquet, no auth needed).

Usage:
    python amazon_loader.py                          # default: top 4 apps, 200 reviews each
    python amazon_loader.py --limit 500              # 500 reviews per app
    python amazon_loader.py --apps telegram firefox  # specific apps (use short names below)
    python amazon_loader.py --list-apps              # show all available app short names

Install:
    pip install huggingface_hub pandas pyarrow httpx
"""
import argparse
import asyncio
import os
from datetime import datetime

import httpx

API_URL = "http://localhost:8000"
BATCH_SIZE = 50
DATASET_FILE = "data/train-00000-of-00001.parquet"
DATASET_REPO = "sealuzh/app_reviews"

CACHE_DIR = os.path.join(os.path.dirname(__file__), ".hf_cache")

# Short name -> package name mapping
APP_MAP: dict[str, str] = {
    "telegram":          "org.telegram.messenger",
    "wikipedia":         "org.wikipedia",
    "wordpress":         "org.wordpress.android",
    "tor":               "org.torproject.android",
    "open_camera":       "net.sourceforge.opencamera",
    "authenticator":     "com.google.android.apps.authenticator2",
    "ppsspp":            "org.ppsspp.ppsspp",
    "frostwire":         "com.frostwire.android",
    "talkback":          "com.google.android.marvin.talkback",
    "play_services":     "com.google.android.gms",
}

DEFAULT_APPS = ["telegram", "wikipedia", "wordpress"]


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--apps", nargs="+", default=DEFAULT_APPS,
                   help=f"App short names to load (default: {DEFAULT_APPS})")
    p.add_argument("--limit", type=int, default=200,
                   help="Max reviews per app (default: 200)")
    p.add_argument("--min-chars", type=int, default=50,
                   help="Skip reviews shorter than this (default: 50)")
    p.add_argument("--api-url", default=API_URL)
    p.add_argument("--list-apps", action="store_true",
                   help="Print available app short names and exit")
    return p.parse_args()


def get_parquet() -> str:
    os.makedirs(CACHE_DIR, exist_ok=True)
    local = os.path.join(CACHE_DIR, "app_reviews.parquet")
    if os.path.exists(local):
        size_mb = os.path.getsize(local) / 1_000_000
        print(f"[cache] {local} ({size_mb:.1f} MB)")
        return local
    try:
        from huggingface_hub import hf_hub_download
    except ImportError:
        raise SystemExit("Run: pip install huggingface_hub pandas pyarrow")
    print(f"[download] {DATASET_REPO}/{DATASET_FILE} (~14 MB, cached after first run)...")
    path = hf_hub_download(
        repo_id=DATASET_REPO,
        filename=DATASET_FILE,
        repo_type="dataset",
        local_dir=CACHE_DIR,
    )
    # hf_hub_download may save in a nested dir; locate it
    if not os.path.exists(local):
        import shutil
        shutil.copy(path, local)
    print(f"[download] saved")
    return local


def parse_date(s: str) -> str | None:
    if not s:
        return None
    for fmt in ("%B %d %Y", "%b %d %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s.strip(), fmt).strftime("%Y-%m-%dT%H:%M:%S")
        except ValueError:
            continue
    return None


def extract_reviews(parquet_path: str, apps: list[str], limit: int, min_chars: int) -> list[dict]:
    try:
        import pandas as pd
    except ImportError:
        raise SystemExit("Run: pip install pandas pyarrow")

    df = pd.read_parquet(parquet_path)
    rows = []
    for short_name in apps:
        pkg = APP_MAP[short_name]
        subset = df[df["package_name"] == pkg].head(limit * 10)  # scan 10x to account for short reviews
        items = []
        for _, row in subset.iterrows():
            content = str(row["review"] or "").strip()
            if len(content) < min_chars:
                continue
            star = row.get("star")
            try:
                rating = int(float(star)) if star is not None else None
            except (ValueError, TypeError):
                rating = None
            items.append({
                "content": content,
                "rating": rating,
                "source": "play_store",
                "category": short_name,
                "source_date": parse_date(str(row.get("date") or "")),
                "author": None,
            })
            if len(items) >= limit:
                break

        ratings = [r["rating"] for r in items if r["rating"]]
        avg = round(sum(ratings) / len(ratings), 1) if ratings else "n/a"
        print(f"[extract] {len(items):4d} reviews  avg {avg}*  app={short_name} ({pkg})")
        rows.extend(items)
    return rows


async def push_to_api(rows: list[dict], api_url: str) -> int:
    total = 0
    async with httpx.AsyncClient(base_url=api_url, timeout=30.0) as client:
        for i in range(0, len(rows), BATCH_SIZE):
            batch = rows[i : i + BATCH_SIZE]
            resp = await client.post("/feedback/bulk", json={"items": batch})
            resp.raise_for_status()
            total += resp.json()["ingested"]
            pct = round((i + len(batch)) / len(rows) * 100)
            print(f"[push] {total}/{len(rows)} stored ({pct}%)", end="\r")
    print(f"\n[push] done")
    return total


async def run_pipeline(api_url: str) -> int:
    print("[embed] embedding into FAISS via nomic-embed-text...")
    print("        ~1-2s per item on CPU — 800 reviews takes ~15-20 min")
    async with httpx.AsyncClient(base_url=api_url, timeout=1800.0) as client:
        resp = await client.post("/feedback/pipeline/run")
        resp.raise_for_status()
        result = resp.json()
    print(f"[embed] processed={result['processed']}  total_indexed={result['total_indexed']}")
    return result["total_indexed"]


async def main():
    args = parse_args()

    if args.list_apps:
        print("Available app short names:")
        for name, pkg in APP_MAP.items():
            print(f"  {name:<20} {pkg}")
        return

    invalid = [a for a in args.apps if a not in APP_MAP]
    if invalid:
        raise SystemExit(
            f"Unknown app names: {invalid}\n"
            "Run with --list-apps to see options, or add entries to APP_MAP in the script."
        )

    async with httpx.AsyncClient(base_url=args.api_url, timeout=5.0) as client:
        try:
            r = await client.get("/health")
            r.raise_for_status()
            indexed = r.json().get("feedback_indexed", 0)
            print(f"[health] API live — {indexed} items currently in FAISS")
        except Exception as e:
            raise SystemExit(f"API not reachable at {args.api_url}: {e}")

    parquet = get_parquet()

    print(f"\n[extract] loading reviews for: {args.apps}")
    rows = extract_reviews(parquet, args.apps, args.limit, args.min_chars)
    if not rows:
        raise SystemExit("No reviews extracted. Try --min-chars 0 or --list-apps.")

    print(f"\n[summary] {len(rows)} reviews across {len(args.apps)} apps")

    await push_to_api(rows, args.api_url)
    total = await run_pipeline(args.api_url)

    print(f"\nDone. {total} items indexed. Example queries:")
    for app in args.apps:
        print(f'  "what do users complain about in {app}?"')
    print('  "which app has the worst onboarding experience?"')
    print('  "what features do users across all apps request most?"')


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python3
"""
fetch_ia.py
Fetch items from an Internet Archive collection (metadata only).
"""
import os, time, json, requests
from config import COLLECTION, MAX_ITEMS, SLEEP_BETWEEN_REQUESTS

OUTDIR = "data/ia"
os.makedirs(OUTDIR, exist_ok=True)

def ia_search_collection(collection, rows=50, page=1):
    q = f'collection:{collection}'
    params = {
        "q": q,
        "fl[]": ["identifier", "title", "creator", "year", "mediatype", "downloads", "license", "rights"],
        "rows": rows,
        "page": page,
        "output": "json"
    }
    r = requests.get("https://archive.org/advancedsearch.php", params=params, timeout=30)
    r.raise_for_status()
    return r.json()

def fetch_all(collection, limit=MAX_ITEMS):
    items = []
    rows = 50
    page = 1
    while len(items) < limit:
        res = ia_search_collection(collection, rows=rows, page=page)
        docs = res.get("response", {}).get("docs", [])
        if not docs:
            break
        items.extend(docs)
        if len(docs) < rows:
            break
        page += 1
        time.sleep(SLEEP_BETWEEN_REQUESTS)
    return items[:limit]

def main():
    print("Fetching IA items for collection:", COLLECTION)
    items = fetch_all(COLLECTION)
    outf = os.path.join(OUTDIR, f"{COLLECTION}.json")
    with open(outf, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    print("Saved", len(items), "items to", outf)

if __name__ == "__main__":
    main()

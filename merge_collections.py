#!/usr/bin/env python3
"""
merge_collections.py
Merge all collection outputs into a single index.
"""
import json
import os
from pathlib import Path
import argparse

collections = [
    "video-home-system",
    "vhsvault",
    "old.movies.greek.subs",
    "CopsVHSTapes",
    "vhstvshows",
    "television",
    "SciFi_Horror",
    "Comedy_Films",
    "feature_films_unsorted"
]

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Merge collection outputs with optional experimental suffix.")
    parser.add_argument("--experimental", action="store_true", help="Use experimental files.")
    args = parser.parse_args()
    
    suffix = "_experimental" if args.experimental else ""
    
    all_items = []
    for coll in collections:
        f = f"data/ia_files/accepted_with_files_{coll}.json"
        if os.path.exists(f):
            try:
                items = json.load(open(f, "r", encoding="utf-8"))
                print(f"{coll}: {len(items)} items")
                all_items.extend(items)
            except:
                print(f"{coll}: error loading")
    
    print(f"\nTotal: {len(all_items)} items")
    
    # Deduplicate by ia_identifier
    seen = set()
    unique = []
    for item in all_items:
        ident = item.get("ia_identifier")
        if ident not in seen:
            seen.add(ident)
            unique.append(item)
    
    print(f"After dedup: {len(unique)} unique items")
    
    # Save merged
    out_file = f"data/ia_files/accepted_with_files{suffix}.json"
    with open(out_file, "w") as f:
        json.dump(unique, f, ensure_ascii=False, indent=2)
    
    print(f"Saved to {out_file}")

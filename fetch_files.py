#!/usr/bin/env python3
"""
fetch_files.py
Given accepted IA identifiers (from matcher output), fetch metadata/file list for streaming URLs.
"""
import os, json, requests, time
IN_FILE = "matched_items.json"
OUT_DIR = "data/ia_files"
os.makedirs(OUT_DIR, exist_ok=True)
SLEEP=0.3

def fetch_metadata(identifier):
    url = f"https://archive.org/metadata/{identifier}"
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    return r.json()

def pick_best_file(files):
    vids = []
    for f in files:
        fmt = (f.get("format") or "").lower()
        name = (f.get("name") or "").lower()
        size = 0
        if f.get("size") and str(f.get("size")).isdigit():
            size = int(f.get("size"))
        good = False
        if any(x in fmt for x in ("h.264","mpeg4","mp4","webm","ogg","matroska","mkv","ogv")):
            good = True
        if name.endswith(".mp4") or name.endswith(".webm") or name.endswith(".ogg") or name.endswith(".mkv") or name.endswith(".ogv"):
            good = True
        if good:
            vids.append((size, f))
    if not vids:
        return None
    vids_sorted = sorted(vids, key=lambda x: x[0], reverse=True)
    return vids_sorted[0][1]

def main():
    if not os.path.exists(IN_FILE):
        print("Run matcher.py first to produce", IN_FILE); return
    items = json.load(open(IN_FILE, "r", encoding="utf-8"))
    results = []
    for it in items:
        ident = it.get("ia_identifier")
        print("Fetching metadata for", ident)
        try:
            md = fetch_metadata(ident)
            files = md.get("files", []) or []
            best = pick_best_file(files)
            stream_url = None
            if best and best.get("name"):
                stream_url = f"https://archive.org/stream/{ident}/{best.get('name')}"
            license_field = md.get("license") or md.get("rights") or it.get("ia_license") or ""
            image_field = md.get("image") or md.get("thumb") or md.get("cover") or ""
            # fallback to generic IA item image service if no explicit image field
            cover_url = image_field or f"https://archive.org/services/img/{ident}"
            it_out = dict(it)
            it_out["files"] = files
            it_out["best_file"] = best
            it_out["stream_url"] = stream_url
            it_out["license"] = license_field
            it_out["cover_url"] = cover_url
            results.append(it_out)
        except Exception as e:
            print("  error:", e)
        time.sleep(SLEEP)
    outf = os.path.join(OUT_DIR, "accepted_with_files.json")
    with open(outf, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print("Saved files metadata to", outf)

if __name__ == "__main__":
    main()

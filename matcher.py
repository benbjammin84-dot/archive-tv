#!/usr/bin/env python3
"""
matcher.py
Load IA items, Wikidata results, IMDb DB and fuzzy-match to produce filtered matches.
Now collects license info from IA items and writes minimal record used by the static frontend.
"""
import os, json, sqlite3, re, argparse
from rapidfuzz import fuzz
from config import FUZZY_THRESHOLD, IMDB_VOTE_COUNT_MIN, IMDB_VOTE_AVG_MIN, OUTPUT_CSV, OUTPUT_JSON, SLEEP_BETWEEN_REQUESTS, COLLECTION
import csv, time

IA_FILE = f"data/ia/{COLLECTION}.json"
WIKIDATA_FILE = "data/wikidata_movies.json"
IMDB_DB = "data/imdb.db"

ALLOW_LICENSE_PATTERNS = [
    re.compile(r"(?i)\b(public domain|cc0|creative commons|cc[- ]?by|cc[- ]?by[- ]?sa|cc[- ]?by[- ]?nc|cc[- ]?by[- ]?nd|cc[- ]?by[- ]?nc[- ]?sa|cc[- ]?by[- ]?nc[- ]?nd)\b"),
    re.compile(r"(?i)\b(public-domain)\b")
]
DISALLOW_PATTERNS = [
    re.compile(r"(?i)\b(all rights reserved|all-rights-reserved)\b")
]

# Skip items with these keywords in title
SKIP_KEYWORDS = [
    r'\bcommerc',  # commercial(s)
    r'\bnews',      # news
    r'\blogo(s)?',  # logo(s)
    r'\bclosing to',  # closing to
    r'\bopening to',  # opening to
    r'\bnewscast',  # newscast
]
SKIP_PATTERNS = [re.compile(pattern, re.IGNORECASE) for pattern in SKIP_KEYWORDS]

def should_skip(title):
    """Check if title contains skip keywords."""
    if not title:
        return False
    for pattern in SKIP_PATTERNS:
        if pattern.search(title):
            return True
    return False

def load_json(f):
    if not os.path.exists(f):
        return []
    return json.load(open(f, "r", encoding="utf-8"))

def normalize(t):
    if not t:
        return ""
    # Strip common VHS prefixes
    t = re.sub(r'^\[Vintage VHS\]\s*', '', t, flags=re.IGNORECASE)
    t = re.sub(r'^\[.*?\]\s*', '', t)  # strip any [prefix]
    return "".join(c.lower() if c.isalnum() or c.isspace() else " " for c in t).strip()

def license_allowed(lic_string, experimental=False):
    if not lic_string or lic_string.strip() == "":
        return True  # assume OK if no license info
    s = lic_string.strip()
    for p in DISALLOW_PATTERNS:
        if p.search(s):
            return False
    for p in ALLOW_LICENSE_PATTERNS:
        if p.search(s):
            return True
    return experimental  # if experimental, allow unknown; else reject

def find_best_imdb_match(title, year, conn):
    cur = conn.cursor()
    if year:
        q = "SELECT tconst, primaryTitle, originalTitle, startYear, genres FROM basics WHERE startYear IS NOT NULL AND ABS(startYear - ?) <= 1 LIMIT 500"
        cur.execute(q, (year,))
    else:
        # No year, search all movies
        q = "SELECT tconst, primaryTitle, originalTitle, startYear, genres FROM basics WHERE titleType = 'movie' LIMIT 1000"
        cur.execute(q)
    candidates = cur.fetchall()
    best = None
    best_score = 0
    for tconst, ptitle, otitle, syear, genres in candidates:
        s = max(fuzz.token_set_ratio(title, ptitle), fuzz.partial_ratio(title, ptitle), fuzz.token_set_ratio(title, otitle or ""))
        if s > best_score:
            best_score = s
            best = (tconst, ptitle, otitle, syear, genres, s)
    if best and best_score >= FUZZY_THRESHOLD:
        tconst = best[0]
        cur.execute("SELECT averageRating, numVotes FROM ratings WHERE tconst = ?", (tconst,))
        r = cur.fetchone()
        return {"tconst": tconst, "title": best[1], "year": best[3], "genres": best[4], "score": best[5],
                "rating": r[0] if r else None, "votes": r[1] if r else None}
    return None

def main(experimental=False):
    ia = load_json(IA_FILE)
    wd = load_json(WIKIDATA_FILE)
    wd_by_title = {normalize(x.get("title","")): x for x in wd}
    conn = sqlite3.connect(IMDB_DB)

    matches = []
    for i, item in enumerate(ia, 1):
        title = item.get("title") or item.get("identifier")
        year_val = item.get("year")
        if isinstance(year_val, int):
            year = year_val
        else:
            year = int(year_val) if isinstance(year_val, str) and year_val.isdigit() else None
        ia_license = item.get("license") or item.get("rights") or ""
        
        # Skip items with skip keywords
        if should_skip(title):
            print(f"[{i}/{len(ia)}] {title} ({year}) -> SKIPPED (restricted content)")
            continue
        
        print(f"[{i}/{len(ia)}] {title} ({year}) license={ia_license}")
        ntitle = normalize(title)
        wd_match = wd_by_title.get(ntitle)
        imdb_match = None
        if wd_match and wd_match.get("imdb_id"):
            tconst = wd_match["imdb_id"]
            cur = conn.cursor()
            cur.execute("SELECT averageRating, numVotes FROM ratings WHERE tconst = ?", (tconst,))
            r = cur.fetchone()
            if r:
                imdb_match = {"tconst": tconst, "rating": r[0], "votes": r[1], "score": 100}
        if not imdb_match:
            imdb_match = find_best_imdb_match(title, year or 0, conn)
        accepted = False
        if imdb_match:
            rating = imdb_match.get("rating") or 0
            votes = imdb_match.get("votes") or 0
            score = imdb_match.get("score") or 0
            license_ok = license_allowed(ia_license, experimental)
            if license_ok and ((votes >= IMDB_VOTE_COUNT_MIN and rating >= IMDB_VOTE_AVG_MIN) or score >= FUZZY_THRESHOLD):
                accepted = True
        if i < 5:  # debug first 5
            print(f"  DEBUG: title='{title}', ntitle='{ntitle}', imdb_match={imdb_match is not None}, score={imdb_match.get('score') if imdb_match else 0}, rating={imdb_match.get('rating') if imdb_match else 0}, votes={imdb_match.get('votes') if imdb_match else 0}, license_ok={license_allowed(ia_license, experimental)}, accepted={accepted}")
        if accepted:
            matches.append({
                "ia_identifier": item.get("identifier"),
                "ia_title": title,
                "ia_year": item.get("year"),
                "ia_downloads": item.get("downloads"),
                "ia_license": ia_license,
                "imdb_tconst": imdb_match.get("tconst"),
                "imdb_title": imdb_match.get("title"),
                "imdb_year": imdb_match.get("year"),
                "imdb_genres": imdb_match.get("genres"),
                "imdb_rating": imdb_match.get("rating"),
                "imdb_votes": imdb_match.get("votes"),
                "fuzzy_score": imdb_match.get("score")
            })
            print("  -> accepted")
        else:
            print("  -> rejected")
        time.sleep(SLEEP_BETWEEN_REQUESTS)

    keys = ["ia_identifier","ia_title","ia_year","ia_downloads","ia_license","imdb_tconst","imdb_title","imdb_year","imdb_genres","imdb_rating","imdb_votes","fuzzy_score"]
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        for m in matches:
            writer.writerow(m)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(matches, f, ensure_ascii=False, indent=2)
    print("Wrote", len(matches), "matches.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Match IA items to IMDb with optional experimental license mode.")
    parser.add_argument("--experimental", action="store_true", help="Allow items with unknown licenses.")
    args = parser.parse_args()
    main(experimental=args.experimental)

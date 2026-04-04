#!/usr/bin/env python3
"""
load_imdb.py
Load IMDb title.basics.tsv.gz and title.ratings.tsv.gz into a local SQLite DB for joins.
Expect files in data/imdb/
"""
import os, gzip, sqlite3, csv
IMDB_DIR = "data/imdb"
DB = "data/imdb.db"
os.makedirs(IMDB_DIR, exist_ok=True)

def load_basics():
    basics_f = os.path.join(IMDB_DIR, "title.basics.tsv.gz")
    if not os.path.exists(basics_f):
        print("Missing", basics_f, "— download from https://datasets.imdbws.com/")
        return
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS basics")
    cur.execute("""CREATE TABLE basics (tconst TEXT PRIMARY KEY, titleType TEXT, primaryTitle TEXT, originalTitle TEXT,
                   isAdult INTEGER, startYear INTEGER, endYear INTEGER, runtimeMinutes INTEGER, genres TEXT)""")
    with gzip.open(basics_f, "rt", encoding="utf-8", errors="replace") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        rows = []
        for r in reader:
            if r.get("titleType") != "movie":
                continue
            rows.append((r["tconst"], r["titleType"], r["primaryTitle"], r["originalTitle"],
                         1 if r["isAdult"]=="1" else 0,
                         int(r["startYear"]) if r["startYear"].isdigit() else None,
                         int(r["endYear"]) if r["endYear"].isdigit() else None,
                         int(r["runtimeMinutes"]) if r["runtimeMinutes"].isdigit() else None,
                         r["genres"]))
            if len(rows) >= 1000:
                cur.executemany("INSERT INTO basics VALUES (?,?,?,?,?,?,?,?,?)", rows)
                rows = []
        if rows:
            cur.executemany("INSERT INTO basics VALUES (?,?,?,?,?,?,?,?,?)", rows)
    conn.commit()
    conn.close()
    print("Loaded basics into", DB)

def load_ratings():
    ratings_f = os.path.join(IMDB_DIR, "title.ratings.tsv.gz")
    if not os.path.exists(ratings_f):
        print("Missing", ratings_f, "— download from https://datasets.imdbws.com/")
        return
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS ratings")
    cur.execute("CREATE TABLE ratings (tconst TEXT PRIMARY KEY, averageRating REAL, numVotes INTEGER)")
    with gzip.open(ratings_f, "rt", encoding="utf-8", errors="replace") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        rows = []
        for r in reader:
            rows.append((r["tconst"], float(r["averageRating"]) if r["averageRating"]!="\\N" else None,
                         int(r["numVotes"]) if r["numVotes"]!="\\N" else None))
            if len(rows) >= 1000:
                cur.executemany("INSERT INTO ratings VALUES (?,?,?)", rows)
                rows = []
        if rows:
            cur.executemany("INSERT INTO ratings VALUES (?,?,?)", rows)
    conn.commit()
    conn.close()
    print("Loaded ratings into", DB)

if __name__ == "__main__":
    load_basics()
    load_ratings()

#!/usr/bin/env python3
"""
wikidata_query.py
Run a SPARQL query (configurable) and cache results in wd_cache/.
"""
import os, time, json, hashlib, requests
from pathlib import Path
USER_AGENT = "ia-mvp-filter/1.0 python-requests"
CACHE_DIR = "wd_cache"
os.makedirs(CACHE_DIR, exist_ok=True)

SPARQL = """
SELECT ?film ?filmLabel ?year (GROUP_CONCAT(DISTINCT ?directorLabel;separator="|") AS ?directors)
       (GROUP_CONCAT(DISTINCT ?castLabel;separator="|") AS ?cast)
       ?runtimeMinutes ?imdb
WHERE {
  ?film wdt:P31 wd:Q11424.
  OPTIONAL { ?film wdt:P577 ?date. BIND(YEAR(?date) AS ?year) }
  OPTIONAL { ?film wdt:P57 ?director. ?director rdfs:label ?directorLabel. FILTER(LANG(?directorLabel)="en") }
  OPTIONAL {
    ?film p:P161 ?castStmt.
    ?castStmt ps:P161 ?cast.
    ?cast rdfs:label ?castLabel. FILTER(LANG(?castLabel)="en")
  }
  OPTIONAL { ?film wdt:P2047 ?runtimeMinutes. }
  OPTIONAL { ?film wdt:P345 ?imdb. }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}
GROUP BY ?film ?filmLabel ?year ?runtimeMinutes ?imdb
ORDER BY DESC(?year)
LIMIT 500
"""

WIKIDATA_SPARQL_URL = "https://query.wikidata.org/sparql"

def cache_get(key):
    filename = os.path.join(CACHE_DIR, hashlib.sha256(key.encode()).hexdigest() + ".json")
    if os.path.exists(filename):
        return json.load(open(filename, "r", encoding="utf-8"))
    return None

def cache_set(key, data):
    filename = os.path.join(CACHE_DIR, hashlib.sha256(key.encode()).hexdigest() + ".json")
    json.dump(data, open(filename, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def run_sparql(query):
    cached = cache_get(query)
    if cached:
        print("Using cached Wikidata results")
        return cached
    headers = {"User-Agent": USER_AGENT, "Accept": "application/sparql-results+json"}
    params = {"query": query}
    r = requests.get(WIKIDATA_SPARQL_URL, params=params, headers=headers, timeout=60)
    r.raise_for_status()
    data = r.json()
    cache_set(query, data)
    time.sleep(1.0)
    return data

def parse_results(sparql_json):
    results = []
    bindings = sparql_json.get("results", {}).get("bindings", [])
    for b in bindings:
        def g(k): return b[k]["value"] if k in b else ""
        film_uri = g("film")
        film_id = film_uri.rsplit("/", 1)[-1] if film_uri else ""
        title = g("filmLabel")
        year = g("year")
        directors = g("directors").split("|") if g("directors") else []
        cast = g("cast").split("|") if g("cast") else []
        cast = cast[:5]
        runtime = g("runtimeMinutes")
        imdb = g("imdb")
        results.append({
            "wikidata_id": film_id,
            "title": title,
            "year": year,
            "directors": directors,
            "cast": cast,
            "runtime_minutes": runtime,
            "imdb_id": imdb
        })
    return results

def main():
    print("Running Wikidata SPARQL...")
    data = run_sparql(SPARQL)
    results = parse_results(data)
    outf = "data/wikidata_movies.json"
    os.makedirs("data", exist_ok=True)
    with open(outf, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print("Saved", len(results), "Wikidata items to", outf)

if __name__ == "__main__":
    main()

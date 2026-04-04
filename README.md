# IA VOD Browser

> **Status: Alpha / Work-in-Progress** — A proof-of-concept static VOD browser for Internet Archive movies matched against IMDb ratings.

Curates Internet Archive movies by fuzzy-matching titles to IMDb, filtering by rating/votes, and organizing by license status. Only verified public domain and Creative Commons licensed content in default mode; experimental mode includes unknown licenses.

The result: a shareable, static HTML+JSON frontend that works offline and requires zero infrastructure.

## Features

- **Curated content** – Only movies with IMDb ratings (configurable thresholds)
- **Offline-first** – Static HTML + JSON, works without a server
- **Shareable** – Everything in one folder; copy to USB, email, or GitHub Pages
- **Dual modes** – Strict (verified CC/PD licenses only) or Experimental (unknown licenses)
- **Fast filtering** – Genre, search, sort all happen client-side
- **Video player** – HTML5 native player with fallback to Archive.org embed
- **License transparency** – Shows source and license info for every item

## Current Limitations

- **Small catalog** – Strict license filtering means ~300-400 movies (fewer than Plex, more than hand-curated lists)
- **IA metadata quality** – Some titles/years mismatched; fuzzy matching handles most cases
- **No recommendations** – Genre filters are basic; no ML-based suggestions
- **Experimental mode risk** – Unknown license content may have copyright issues; user beware

## Setup

```bash
cd ~/apps/vscode/ia-mvp-filter
./setup.sh
source .venv/bin/activate
```

## Data Pipeline (if you have IMDb .gz files)

```bash
python fetch_ia.py
python load_imdb.py
python wikidata_query.py
python matcher.py
python fetch_files.py
python merge_collections.py
```

Or with experimental mode (includes unknown licenses):

```bash
python run_multiple.py --experimental
python merge_collections.py --experimental
```

## Quick Test

The repo includes `data/ia_files/accepted_with_files.json` with pre-built catalog.

```bash
python -m http.server 8000
```

Open: http://localhost:8000/frontend.html

**Controls:**
- Search by title
- Filter by genre (All, Comedy, Horror/Sci-Fi, Drama)
- Sort by IMDb rating or IA downloads
- Toggle "Experimental Mode" for unknown licenses
- Click "Play" to start video

## Deploy to GitHub Pages

```bash
git add .
git commit -m 'Initial alpha release'
git remote add origin https://github.com/YOUR_USERNAME/ia-mvp-filter.git
git push -u origin main
```

In GitHub repo settings → Pages: enable from `main` branch `/ (root)`.

Then access at: `https://YOUR_USERNAME.github.io/ia-mvp-filter/frontend.html`

## Future Ideas

- **Better content discovery** – Recommend similar movies, trending IA items
- **Metadata enrichment** – Pull synopses, cast, runtime from IMDb/OMDb APIs
- **Smarter license logic** – Whitelist specific IA rights fields, explore mid-tier licenses (CC-BY-SA, CC-BY-NC)
- **User contributions** – Let users seed their own IA collections
- **Performance** – Infinite scroll works but could paginate differently
- **Localization** – Multi-language support for titles

## Project Structure

```
ia-mvp-filter/
├── frontend.html              # Static VOD browser UI
├── fetch_ia.py               # Fetch metadata from IA collections
├── load_imdb.py              # Import IMDb TSV to SQLite
├── matcher.py                # Fuzzy-match IA to IMDb, filter by license
├── fetch_files.py            # Get video file URLs & pick best format
├── run_multiple.py           # Run pipeline for multiple collections
├── merge_collections.py      # Combine & deduplicate results
├── config.py                 # Settings (thresholds, collections)
├── data/
│   ├── ia/                   # IA collection metadata (JSON)
│   ├── ia_files/             # Final matched + video data (JSON)
│   └── imdb.db               # IMDb database (SQLite)
└── README.md (this file)
```

## Configuration

Edit `config.py` to change:

```python
FUZZY_THRESHOLD = 75            # Min fuzzy match score (0-100)
IMDB_VOTE_COUNT_MIN = 50        # Min IMDb votes
IMDB_VOTE_AVG_MIN = 2.0         # Min average rating
COLLECTION = "video-home-system" # IA collection to fetch
```

## Notes

- License filtering is conservative: only recognizes `public domain`, `CC*` licenses
- Unknown licenses in experimental mode are flagged with a disclaimer
- Matching uses RapidFuzz token_set + partial_ratio strategies
- Video files chosen by download count (popular = likely best quality)
- If pipeline yields zero matches, you can use this sample JSON for UI testing.

# Configurable settings
COLLECTION = "vhsvault"   # curated VHS movies collection
MAX_ITEMS = 200                    # max IA items to fetch per run
OUTPUT_CSV = "matched_items.csv"
OUTPUT_JSON = "matched_items.json"
SLEEP_BETWEEN_REQUESTS = 0.3       # politeness
FUZZY_THRESHOLD = 50               # lowered for looser matches
IMDB_VOTE_COUNT_MIN = 50
IMDB_VOTE_AVG_MIN = 2.0

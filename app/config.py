from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "english_learning.db"
WORDS_JSON_PATH = BASE_DIR / "data" / "words.json"
STATIC_DIR = BASE_DIR / "static"

CAPACITY = 50
MIN_NEW_WORDS = 3
MAX_NEW_WORDS = 30
SESSION_MAX_CARDS = 100

MINIMUM_EF = 1.3
DEFAULT_EF = 2.5
LEARNED_THRESHOLD_DAYS = 21

SM2_QUALITY_MAP = {1: 0, 2: 2, 3: 4, 4: 5}

LEVEL_ORDER = ["CET4", "CET6", "POSTGRAD"]

DATE_FORMAT = "%Y-%m-%d"

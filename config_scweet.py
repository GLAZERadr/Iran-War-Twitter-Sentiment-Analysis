"""
Configuration for Iran War Sentiment Analysis Scraper using Scweet
"""

# ============================================================================
# AUTHENTICATION
# ============================================================================
# Get your auth_token from browser:
# 1. Login to x.com
# 2. Open DevTools (F12)
# 3. Go to Application tab (Chrome) or Storage tab (Firefox)
# 4. Cookies → https://x.com → copy 'auth_token' value
# ============================================================================

AUTH_TOKEN = "e06a68903db117e9be833ee6ee97e7000d49b8b5"  # WAJIB DIISI! Paste your auth_token here

# Optional: proxy (format: "http://user:pass@host:port")
PROXY = None  # Set to your proxy string if needed

# ============================================================================
# KEYWORDS - Iran War Sentiment Analysis
# ============================================================================
# PENTING: Gunakan lang:in untuk filter bahasa Indonesia (bukan lang:id!)
# Twitter menggunakan kode 'in' untuk bahasa Indonesia
# ============================================================================

KEYWORDS = [
    # === Core Conflict (Iran War) ===
    # "iran perang lang:in",
    # "konflik iran terbaru lang:in",
    # "iran diserang lang:in",
    # "serangan ke iran lang:in",
    # "iran balas serangan lang:in",

    # # === Iran vs Israel ===
    # "iran vs israel lang:in",
    # "serangan iran ke israel lang:in",
    # "serangan israel ke iran lang:in",
    # "perang israel iran terbaru lang:in",
    # "eskalasi iran israel lang:in",

    # # === Middle East Geopolitics ===
    # "konflik timur tengah terbaru lang:in",
    # "situasi timur tengah lang:in",
    # "krisis timur tengah lang:in",
    # "perang di timur tengah lang:in",

    # # === Global War Narrative ===
    # "perang dunia 3 lang:in",
    # "ww3 lang:in",
    # "potensi perang dunia lang:in",
    # "ancaman perang global lang:in",

    # # === Economic Impact ===
    # "harga minyak naik iran lang:in",
    # "minyak dunia naik lang:in",
    # "dampak perang iran ke ekonomi lang:in",
    # "inflasi akibat perang lang:in",
    # "krisis energi lang:in",

    # # === Strategic Locations ===
    # "selat hormuz ditutup lang:in",
    # "blokade selat hormuz lang:in",
    # "jalur minyak terganggu lang:in",

    # # === US & Allies Involvement ===
    # "amerika vs iran lang:in",
    # "militer amerika iran lang:in",
    # "nato iran lang:in",
    # "intervensi amerika lang:in",

    # # === Proxy Groups ===
    # "houthi menyerang lang:in",
    # "serangan houthi lang:in",
    # "hezbollah israel lang:in",
    # "milisi iran lang:in",
    # "proxy iran lang:in",

    # # === Military & Defense ===
    # "drone iran lang:in",
    # "rudal iran lang:in",
    # "serangan rudal lang:in",
    # "pertahanan udara israel lang:in",
    "iron dome lang:in",

    # # === Nuclear Issue ===
    # "nuklir iran lang:in",
    # "program nuklir iran lang:in",
    # "senjata nuklir iran lang:in",
    # "iran uranium lang:in",

    # # === Sanctions & Politics ===
    # "sanksi iran terbaru lang:in",
    # "ekonomi iran lang:in",
    # "politik iran lang:in",
    # "demonstrasi iran lang:in",

    # # === Casualties & Human Impact ===
    # "korban perang iran lang:in",
    # "warga sipil iran lang:in",
    # "pengungsi timur tengah lang:in",
    # "krisis kemanusiaan iran lang:in",

    # # === Sentiment / Opinion Hooks ===
    # "menurut kalian iran lang:in",
    # "opini perang iran lang:in",
    # "dukungan ke iran lang:in",
    # "dukungan ke israel lang:in",
    # "netral iran israel lang:in",

    # # === Misinformation / Viral Hooks ===
    # "breaking iran lang:in",
    # "iran trending lang:in",
    # "video serangan iran lang:in",
    # "fakta perang iran lang:in",
    # "hoax iran lang:in",
]

# ============================================================================
# SCRAPING LIMITS
# ============================================================================

# Total target tweets to collect
TARGET = 20000

# Tweets to collect per keyword per run
# OPTIMIZED FOR 6-HOUR COMPLETION (2 runs)
# 21 keywords × 500 tweets = 10,500 per run × 2 runs = 21,000 total
LIMIT_PER_KEYWORD = 1500  # Increased untuk faster collection

# Random delay between keywords (in seconds)
# Format: (min, max) - akan dipilih random antara min dan max
# Seimbang profile: moderate speed, acceptable risk
DELAY_BETWEEN_KEYWORDS = (15, 25)  # Faster than default, still safe

# ============================================================================
# LANGUAGE FILTERING (LEBIH SMART & TOLERAN)
# ============================================================================

# Minimum tweet length untuk dianggap valid (setelah cleaning)
MIN_TWEET_LENGTH = 10  # Lower untuk capture more tweets

# Bahasa yang diperbolehkan (langdetect code)
ALLOWED_LANGUAGES = ['id']  # 'id' untuk langdetect (berbeda dari Twitter's 'in')

# Jika langdetect gagal, check apakah ada Indonesian keywords
# (sebagai fallback validation)
ENABLE_KEYWORD_FALLBACK = True

# Indonesian keywords untuk fallback detection
INDONESIAN_KEYWORDS = [
    'yang', 'dan', 'di', 'ke', 'dari', 'untuk', 'pada', 'dengan', 'adalah',
    'ini', 'itu', 'akan', 'telah', 'sudah', 'tidak', 'atau', 'juga', 'bisa',
    'iran', 'israel', 'perang', 'konflik', 'serangan', 'timur tengah'
]

# ============================================================================
# OUTPUT
# ============================================================================

# Directory untuk menyimpan data
DATA_DIR = "data_scweet"

# Output file names
OUTPUT_CSV = f"{DATA_DIR}/iran_war_tweets_indo.csv"
OUTPUT_JSON = f"{DATA_DIR}/iran_war_tweets_indo.json"

# File untuk tracking tweet IDs yang sudah di-scrape (deduplication)
SEEN_IDS_FILE = f"{DATA_DIR}/seen_tweet_ids.txt"

# Database untuk state management (auto-created by Scweet)
SCWEET_DB = "scweet_state.db"

# ============================================================================
# DATE RANGE (Optional)
# ============================================================================

# Jika ingin scrape dari tanggal tertentu, uncomment dan set:
# SINCE = "2026-01-01"  # Format: YYYY-MM-DD
# UNTIL = "2026-05-01"  # Format: YYYY-MM-DD

SINCE = None  # None = no date limit
UNTIL = None  # None = no date limit

# ============================================================================
# ADVANCED OPTIONS
# ============================================================================

# Enable self-healing untuk auto-refresh query IDs jika Twitter ubah backend
MANIFEST_SCRAPE_ON_INIT = True

# Resume dari titik terakhir jika scraping terputus
RESUME = True

# Save format: "csv", "json", atau "both"
SAVE_FORMAT = "both"

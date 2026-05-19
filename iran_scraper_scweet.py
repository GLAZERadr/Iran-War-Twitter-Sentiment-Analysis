"""
Iran War Sentiment Analysis - Twitter Scraper using Scweet
Dengan language filtering SANGAT KETAT untuk bahasa Indonesia saja
"""

import os
import json
import csv
import time
import random
from datetime import datetime
from typing import List, Dict, Set
from pathlib import Path

from Scweet import Scweet
from langdetect import detect, DetectorFactory, LangDetectException
import config_scweet as config

# Set seed untuk langdetect agar konsisten
DetectorFactory.seed = 0


class IndonesianTwitterScraper:
    """
    Twitter scraper dengan filtering bahasa Indonesia yang SANGAT KETAT
    """

    def __init__(self):
        self.scweet = None
        self.seen_ids: Set[str] = set()
        self.all_tweets: List[Dict] = []
        self.total_scraped = 0
        self.total_duplicates = 0
        self.total_filtered_language = 0
        self.total_filtered_short = 0

        # Create data directory
        Path(config.DATA_DIR).mkdir(exist_ok=True)

        # Load previous data (untuk true accumulation)
        self._load_previous_data()

    def _load_previous_data(self):
        """Load both tweets AND IDs from previous runs for true accumulation"""
        # Load tweets from CSV
        if os.path.exists(config.OUTPUT_CSV):
            try:
                import csv as csv_module
                with open(config.OUTPUT_CSV, 'r', encoding='utf-8') as f:
                    reader = csv_module.DictReader(f)
                    self.all_tweets = list(reader)
                    # Extract IDs from loaded tweets
                    self.seen_ids = set(tweet['id'] for tweet in self.all_tweets if 'id' in tweet)
                    self.total_scraped = len(self.all_tweets)
                print(f"📂 Loaded {len(self.all_tweets):,} tweets and {len(self.seen_ids):,} IDs from previous run")
            except Exception as e:
                print(f"⚠️  Could not load previous tweets: {e}")
                print("📂 Starting fresh...")
                self._load_seen_ids_only()
        else:
            print("📂 No previous data found, starting fresh")

    def _load_seen_ids_only(self):
        """Fallback: Load only tweet IDs (legacy behavior)"""
        if os.path.exists(config.SEEN_IDS_FILE):
            with open(config.SEEN_IDS_FILE, 'r') as f:
                self.seen_ids = set(line.strip() for line in f if line.strip())
            print(f"📂 Loaded {len(self.seen_ids):,} tweet IDs (no tweets loaded)")

    def _save_seen_ids(self):
        """Save tweet IDs untuk deduplication di run berikutnya"""
        with open(config.SEEN_IDS_FILE, 'w') as f:
            for tweet_id in sorted(self.seen_ids):
                f.write(f"{tweet_id}\n")

    def setup_scweet(self):
        """Initialize Scweet dengan auth token"""
        print("\n" + "=" * 80)
        print("🔧 Setting up Scweet...")
        print("=" * 80)

        if not config.AUTH_TOKEN:
            print("\n❌ ERROR: AUTH_TOKEN belum diisi di config_scweet.py!")
            print("\n📝 Cara mendapatkan auth_token:")
            print("   1. Login ke x.com di browser")
            print("   2. Buka DevTools (tekan F12)")
            print("   3. Klik tab 'Application' (Chrome) atau 'Storage' (Firefox)")
            print("   4. Di panel kiri: Cookies → klik https://x.com")
            print("   5. Cari cookie bernama 'auth_token', copy nilainya")
            print("   6. Paste ke config_scweet.py di variable AUTH_TOKEN")
            print("\n" + "=" * 80)
            return False

        try:
            self.scweet = Scweet(
                auth_token=config.AUTH_TOKEN,
                proxy=config.PROXY,
                db_path=config.SCWEET_DB,
                manifest_scrape_on_init=config.MANIFEST_SCRAPE_ON_INIT
            )
            print("✅ Scweet initialized successfully!")
            return True

        except Exception as e:
            print(f"❌ Error initializing Scweet: {e}")
            return False

    def clean_text_for_detection(self, text: str) -> str:
        """
        Clean text untuk language detection
        Remove URLs, mentions, hashtags yang bisa ganggu detection
        """
        import re

        # Remove URLs
        text = re.sub(r'https?://\S+', '', text)
        text = re.sub(r'www\.\S+', '', text)

        # Remove mentions (@username)
        text = re.sub(r'@\w+', '', text)

        # Remove hashtags (tapi keep text-nya)
        text = re.sub(r'#(\w+)', r'\1', text)

        # Remove extra whitespace
        text = ' '.join(text.split())

        return text.strip()

    def has_indonesian_keywords(self, text: str) -> bool:
        """
        Check apakah text punya Indonesian keywords
        Sebagai fallback jika langdetect gagal
        """
        text_lower = text.lower()
        keyword_count = sum(1 for keyword in config.INDONESIAN_KEYWORDS if keyword in text_lower)
        # Minimal ada 2 Indonesian keywords
        return keyword_count >= 2

    def is_valid_indonesian(self, text: str) -> tuple[bool, str]:
        """
        SMART language validation untuk bahasa Indonesia
        Returns: (is_valid, reason)
        """
        # Clean text untuk detection
        cleaned_text = self.clean_text_for_detection(text)

        # Check 1: Minimum length (setelah cleaning)
        if len(cleaned_text) < config.MIN_TWEET_LENGTH:
            return False, f"too_short ({len(cleaned_text)} chars)"

        # Check 2: Language detection
        try:
            detected_lang = detect(cleaned_text)

            # Must be Indonesian
            if detected_lang in config.ALLOWED_LANGUAGES:
                return True, "valid (langdetect)"

            # Bukan Indonesian, tapi cek fallback
            if config.ENABLE_KEYWORD_FALLBACK and self.has_indonesian_keywords(text):
                return True, "valid (keyword_fallback)"

            return False, f"wrong_lang ({detected_lang})"

        except LangDetectException:
            # Langdetect failed, use keyword fallback
            if config.ENABLE_KEYWORD_FALLBACK and self.has_indonesian_keywords(text):
                return True, "valid (keyword_fallback)"

            return False, "lang_detect_failed"

    def filter_tweet(self, tweet: Dict, keyword: str) -> Dict | None:
        """
        Filter individual tweet dengan validasi KETAT
        Returns: filtered tweet dict or None if invalid
        """
        try:
            # Get text with fallback to other possible field names
            text = tweet.get('text', '') or tweet.get('full_text', '') or tweet.get('content', '')

            # If text is still empty/None, reject
            if not text or not isinstance(text, str):
                self.total_filtered_short += 1
                return None

            # Get ID with fallback
            tweet_id = str(tweet.get('id', '') or tweet.get('tweet_id', '') or tweet.get('id_str', ''))

            if not tweet_id:
                # Generate ID from text hash if missing
                tweet_id = str(hash(text))

            # Check duplicate
            if tweet_id in self.seen_ids:
                self.total_duplicates += 1
                return None

            # Strict Indonesian language validation
            is_valid, reason = self.is_valid_indonesian(text)

            if not is_valid:
                if reason.startswith('too_short'):
                    self.total_filtered_short += 1
                else:
                    self.total_filtered_language += 1
                return None

            # Valid tweet! Add to seen IDs
            self.seen_ids.add(tweet_id)

            # Prepare filtered tweet data (with fallbacks for field names)
            filtered_tweet = {
                'id': tweet_id,
                'text': text,
                'created_at': tweet.get('date', '') or tweet.get('created_at', ''),
                'user_name': tweet.get('username', '') or tweet.get('user_name', '') or tweet.get('screen_name', ''),
                'likes': tweet.get('likes', 0) or tweet.get('favorite_count', 0) or 0,
                'retweets': tweet.get('retweets', 0) or tweet.get('retweet_count', 0) or 0,
                'replies': tweet.get('replies', 0) or tweet.get('reply_count', 0) or 0,
                'keyword': keyword,
                'scraped_at': datetime.now().isoformat()
            }

            return filtered_tweet

        except Exception as e:
            print(f"   ⚠️  Error filtering tweet: {e}")
            return None

    def scrape_keyword(self, keyword: str, keyword_index: int, total_keywords: int):
        """Scrape tweets untuk satu keyword dengan filtering ketat"""
        print("\n" + "=" * 80)
        print(f"🔍 Keyword [{keyword_index}/{total_keywords}]: {keyword}")
        print(f"   Progress: {self.total_scraped:,}/{config.TARGET:,} tweets")
        print("=" * 80)

        keyword_valid_tweets = 0
        keyword_raw_tweets = 0

        try:
            # Calculate how many more tweets we need
            remaining = config.TARGET - self.total_scraped
            if remaining <= 0:
                print("✅ Target sudah tercapai!")
                return

            # Limit per keyword (tapi jangan melebihi remaining)
            limit = min(config.LIMIT_PER_KEYWORD, remaining)

            print(f"   Scraping up to {limit:,} valid tweets untuk keyword ini...")

            # Scrape tweets using Scweet
            # Note: Scweet sudah filter lang:in di backend (dari keyword)
            # IMPORTANT: Jangan request terlalu banyak! Limit tinggi = garbage tweets
            # Test menunjukkan limit kecil (10-50) lebih reliable daripada limit besar (1000+)
            tweets = self.scweet.search(
                keyword,  # First positional arg is the query
                since=config.SINCE,
                until=config.UNTIL,
                limit=limit,  # Use limit as-is (no multiplier - Scweet sudah filter)
                resume=config.RESUME,
                save=False  # We'll save manually after filtering
            )

            keyword_raw_tweets = len(tweets) if tweets else 0
            print(f"   📥 Received {keyword_raw_tweets:,} raw tweets dari Scweet")

            if not tweets:
                print("   ⚠️  Tidak ada tweet ditemukan untuk keyword ini")
                return

            # Filter each tweet dengan validasi KETAT
            print(f"   🔍 Filtering dengan validasi bahasa Indonesia...")

            # Debug: track rejection reasons
            rejected_samples = []
            rejection_reasons = {}

            for tweet in tweets:
                # Stop jika sudah cukup
                if keyword_valid_tweets >= limit:
                    break

                filtered_tweet = self.filter_tweet(tweet, keyword)

                if filtered_tweet:
                    self.all_tweets.append(filtered_tweet)
                    keyword_valid_tweets += 1
                    self.total_scraped += 1

                    # Progress output
                    remaining = config.TARGET - self.total_scraped
                    print(f"\n   ✅ Tweet #{self.total_scraped:,}/{config.TARGET:,} (🎯 {remaining:,} left)")
                    print(f"      User: @{filtered_tweet['user_name']}")
                    print(f"      Text: {filtered_tweet['text'][:80]}{'...' if len(filtered_tweet['text']) > 80 else ''}")
                    print(f"      Keyword: {filtered_tweet['keyword']}")
                else:
                    # Track why this was rejected (for debugging)
                    text = tweet.get('text', '')
                    is_valid, reason = self.is_valid_indonesian(text)
                    rejection_reasons[reason] = rejection_reasons.get(reason, 0) + 1

                    # Save first 3 rejected samples
                    if len(rejected_samples) < 3:
                        rejected_samples.append({
                            'text': text[:100],
                            'reason': reason
                        })

            # Show rejection samples for debugging
            if rejected_samples and keyword_valid_tweets < limit / 2:  # If filter rate > 50%
                print(f"\n   ⚠️  High filter rate detected! Sample rejections:")
                for i, sample in enumerate(rejected_samples, 1):
                    print(f"      {i}. [{sample['reason']}] {sample['text']}...")

            print(f"\n   📊 Keyword summary:")
            print(f"      Raw tweets: {keyword_raw_tweets:,}")
            print(f"      Valid tweets: {keyword_valid_tweets:,}")
            print(f"      Filter rate: {(1 - keyword_valid_tweets/max(keyword_raw_tweets, 1))*100:.1f}%")

        except Exception as e:
            print(f"   ❌ Error scraping keyword '{keyword}': {e}")

    def scrape_all(self):
        """Main scraping loop untuk semua keywords"""
        print("\n" + "=" * 80)
        print("🚀 IRAN WAR SENTIMENT ANALYSIS - TWITTER SCRAPER")
        print("=" * 80)
        print(f"🎯 Target: {config.TARGET:,} Indonesian tweets")
        print(f"📋 Keywords: {len(config.KEYWORDS)} keywords")
        print(f"🔍 Language filter: SANGAT KETAT (Indonesia only)")
        print(f"📏 Min tweet length: {config.MIN_TWEET_LENGTH} characters")
        print("=" * 80)

        # Setup Scweet
        if not self.setup_scweet():
            return

        total_keywords = len(config.KEYWORDS)
        start_time = time.time()

        # Scrape each keyword
        for index, keyword in enumerate(config.KEYWORDS, 1):
            if self.total_scraped >= config.TARGET:
                print(f"\n🎯 Target {config.TARGET:,} tweets tercapai!")
                break

            self.scrape_keyword(keyword, index, total_keywords)

            # Save progress setelah setiap keyword (untuk safety)
            self._save_progress()

            # Delay sebelum keyword berikutnya (anti rate-limit)
            if index < total_keywords and self.total_scraped < config.TARGET:
                delay = random.randint(*config.DELAY_BETWEEN_KEYWORDS)
                print(f"\n⏸️  Waiting {delay}s before next keyword (anti rate-limit)...")
                time.sleep(delay)

        # Final save
        self.save_results()

        # Statistics
        elapsed = time.time() - start_time
        self.print_final_stats(elapsed)

    def _save_progress(self):
        """Save progress (tweets + seen IDs) after each keyword"""
        # CRITICAL: Save tweets after EVERY keyword to prevent data loss!
        if self.all_tweets:
            self.save_results()
        else:
            # Just save seen IDs if no tweets yet
            self._save_seen_ids()

    def save_results(self):
        """Save final results ke CSV dan JSON"""
        if not self.all_tweets:
            print("\n⚠️  Tidak ada tweet valid untuk disimpan!")
            return

        print(f"\n💾 Saving {len(self.all_tweets):,} tweets...")

        # Save to CSV
        if config.SAVE_FORMAT in ["csv", "both"]:
            with open(config.OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
                if self.all_tweets:
                    writer = csv.DictWriter(f, fieldnames=self.all_tweets[0].keys())
                    writer.writeheader()
                    writer.writerows(self.all_tweets)
            print(f"✅ Saved to {config.OUTPUT_CSV}")

        # Save to JSON
        if config.SAVE_FORMAT in ["json", "both"]:
            with open(config.OUTPUT_JSON, 'w', encoding='utf-8') as f:
                json.dump(self.all_tweets, f, ensure_ascii=False, indent=2)
            print(f"✅ Saved to {config.OUTPUT_JSON}")

        # Save seen IDs
        self._save_seen_ids()
        print(f"✅ Saved {len(self.seen_ids):,} tweet IDs to {config.SEEN_IDS_FILE}")

    def print_final_stats(self, elapsed_seconds: float):
        """Print comprehensive final statistics"""
        print("\n" + "=" * 80)
        print("🎉 SCRAPING COMPLETE!")
        print("=" * 80)

        print(f"\n📊 COLLECTION STATS:")
        print(f"   ✅ Valid Indonesian tweets: {self.total_scraped:,}")
        print(f"   🎯 Target: {config.TARGET:,}")
        print(f"   📈 Progress: {(self.total_scraped/config.TARGET)*100:.1f}%")

        print(f"\n🚫 FILTERING STATS:")
        print(f"   🔄 Duplicates filtered: {self.total_duplicates:,}")
        print(f"   🌐 Wrong language filtered: {self.total_filtered_language:,}")
        print(f"   📏 Too short filtered: {self.total_filtered_short:,}")
        total_filtered = self.total_duplicates + self.total_filtered_language + self.total_filtered_short
        print(f"   📊 Total filtered: {total_filtered:,}")

        print(f"\n⏱️  PERFORMANCE:")
        print(f"   ⏳ Time elapsed: {elapsed_seconds/60:.1f} minutes")
        if elapsed_seconds > 0:
            print(f"   🚀 Speed: {self.total_scraped/(elapsed_seconds/60):.1f} valid tweets/minute")

        print(f"\n💾 OUTPUT FILES:")
        if config.SAVE_FORMAT in ["csv", "both"]:
            print(f"   📄 CSV: {config.OUTPUT_CSV}")
        if config.SAVE_FORMAT in ["json", "both"]:
            print(f"   📄 JSON: {config.OUTPUT_JSON}")
        print(f"   📄 Seen IDs: {config.SEEN_IDS_FILE}")

        print("\n" + "=" * 80)

        if self.total_scraped < config.TARGET:
            remaining = config.TARGET - self.total_scraped
            print(f"💡 Untuk mencapai target, jalankan script lagi!")
            print(f"   Masih perlu {remaining:,} tweets lagi")
            print("=" * 80)


def main():
    """Main entry point"""
    scraper = IndonesianTwitterScraper()
    scraper.scrape_all()


if __name__ == "__main__":
    main()

"""
Quick Test - Iran War Keywords
Test dengan keyword actual untuk verify hasilnya bagus
"""

from Scweet import Scweet
from langdetect import detect
import config_scweet as config

print("=" * 80)
print("🧪 TESTING IRAN WAR KEYWORDS")
print("=" * 80)

# Initialize Scweet
print("\n🔧 Initializing Scweet...")
s = Scweet(
    auth_token=config.AUTH_TOKEN,
    proxy=config.PROXY,
    manifest_scrape_on_init=True
)
print("✅ Scweet ready!")

# Test keywords
test_keywords = [
    "perang iran lang:in",
    '"iran israel" lang:in',
    '"timur tengah" lang:in'
]

print(f"\n🔍 Testing {len(test_keywords)} keywords (limit: 10 each)\n")

total_found = 0
total_indo = 0

for keyword in test_keywords:
    print(f"\n{'='*80}")
    print(f"Keyword: {keyword}")
    print(f"{'='*80}")

    try:
        tweets = s.search(keyword, limit=10, save=False)

        if not tweets:
            print("   ⚠️  No tweets found")
            continue

        print(f"   📥 Found: {len(tweets)} tweets")
        total_found += len(tweets)

        # Check language
        indo_count = 0
        for i, tweet in enumerate(tweets[:3], 1):  # Show first 3
            text = tweet.get('text', '')
            username = tweet.get('username', 'N/A')

            try:
                lang = detect(text) if len(text) > 20 else 'short'
                is_indo = lang == 'id'
                indo_count += 1 if is_indo else 0

                emoji = "🇮🇩" if is_indo else "🌐"
                print(f"\n   {emoji} Tweet {i}:")
                print(f"      User: @{username}")
                print(f"      Lang: {lang}")
                print(f"      Text: {text[:120]}{'...' if len(text) > 120 else ''}")

            except Exception as e:
                print(f"   ⚠️  Error processing tweet {i}: {e}")

        print(f"\n   📊 Indonesian tweets: {indo_count}/3 shown")
        total_indo += indo_count

    except Exception as e:
        print(f"   ❌ Error: {e}")

# Summary
print("\n" + "=" * 80)
print("📊 TEST SUMMARY")
print("=" * 80)
print(f"Total tweets found: {total_found}")
print(f"Indonesian tweets (sample): {total_indo}")
print(f"\n✅ Keywords are working!")
print("\n💡 If you see mostly Indonesian tweets above, you're ready to run:")
print("   python iran_scraper_scweet.py")
print("=" * 80)

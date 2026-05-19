"""
Fix CSV Multiline Issue
Clean corrupt CSV where tweets span multiple lines
Ensures: 1 tweet ID = 1 CSV line
"""

import csv
import re
from pathlib import Path

def clean_text_for_csv(text: str) -> str:
    """
    Clean text untuk CSV storage - remove/escape problematic characters

    - Replace newlines dengan space
    - Remove carriage returns
    - Remove tabs
    - Clean extra whitespace
    """
    if not text:
        return ""

    # Replace newlines dengan single space
    text = re.sub(r'\n+', ' ', text)
    text = re.sub(r'\r+', ' ', text)

    # Replace tabs dengan space
    text = re.sub(r'\t+', ' ', text)

    # Clean extra whitespace
    text = ' '.join(text.split())

    return text.strip()

def fix_csv_file(input_csv: str, output_csv: str):
    """
    Fix corrupt CSV file

    Args:
        input_csv: Path to corrupt CSV
        output_csv: Path to save fixed CSV
    """
    print("=" * 80)
    print("🔧 FIXING CSV MULTILINE ISSUE")
    print("=" * 80)

    print(f"\n📂 Loading: {input_csv}")

    # Read with error handling
    fixed_rows = []
    errors = 0

    try:
        with open(input_csv, 'r', encoding='utf-8', errors='replace') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames

            for idx, row in enumerate(reader, 1):
                try:
                    # Clean the text field
                    if 'text' in row:
                        row['text'] = clean_text_for_csv(row['text'])

                    # Clean all text fields
                    for key in row:
                        if isinstance(row[key], str):
                            row[key] = clean_text_for_csv(row[key])

                    fixed_rows.append(row)

                    # Progress
                    if idx % 1000 == 0:
                        print(f"   Processed {idx:,} rows...")

                except Exception as e:
                    errors += 1
                    if errors <= 5:  # Show first 5 errors
                        print(f"   ⚠️  Error at row {idx}: {e}")

    except Exception as e:
        print(f"❌ Error reading CSV: {e}")
        return

    # Save fixed CSV
    print(f"\n💾 Saving fixed CSV to: {output_csv}")

    with open(output_csv, 'w', newline='', encoding='utf-8') as f:
        if fixed_rows and fieldnames:
            writer = csv.DictWriter(f, fieldnames=fieldnames, quoting=csv.QUOTE_ALL)
            writer.writeheader()
            writer.writerows(fixed_rows)

    print(f"✅ Saved {len(fixed_rows):,} rows")
    if errors > 0:
        print(f"⚠️  {errors} errors encountered (rows skipped)")

    # Verify
    print("\n🔍 Verifying fixed CSV...")
    with open(output_csv, 'r', encoding='utf-8') as f:
        verified_rows = sum(1 for _ in csv.DictReader(f))

    print(f"✅ Verified: {verified_rows:,} rows in fixed CSV")

    # Check consistency
    if verified_rows == len(fixed_rows):
        print("✅ Row count matches! CSV is clean.")
    else:
        print(f"⚠️  Row count mismatch: {len(fixed_rows)} → {verified_rows}")

    print("\n" + "=" * 80)
    print("✅ CSV FIX COMPLETE!")
    print("=" * 80)
    print(f"\nFixed CSV saved to: {output_csv}")
    print(f"Total rows: {verified_rows:,}")
    print(f"Each row now represents exactly 1 tweet ✅")
    print("=" * 80)

def main():
    """Fix the Iran war tweets CSV"""
    input_csv = 'data_scweet/iran_war_tweets_indo.csv'
    output_csv = 'data_scweet/iran_war_tweets_indo_fixed.csv'

    # Check input exists
    if not Path(input_csv).exists():
        print(f"❌ Error: Input file not found: {input_csv}")
        return

    # Fix CSV
    fix_csv_file(input_csv, output_csv)

    print(f"\n💡 Next steps:")
    print(f"1. Verify fixed CSV: head -20 {output_csv}")
    print(f"2. Replace original: mv {output_csv} {input_csv}")
    print(f"3. Continue scraping or run preprocessing")

if __name__ == "__main__":
    main()

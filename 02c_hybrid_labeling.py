"""
02c. Hybrid Labeling — VADER + Multilingual Ensemble
======================================================
Problem: 
  - VADER labels (labeled.csv): decent distribution (neg 58%, neu 18%, pos 23%)
    but ~25% error rate from translation noise + no war-domain context
  - Multilingual labels (labeled_multilingual.csv): reads Indonesian directly
    but wildly skewed (neg 83%, neu 1%, pos 16%) — over-predicts negative
    
Strategy: Confidence-gated agreement ensemble
  - If BOTH models agree → use that label (highest confidence signal)
  - If models disagree AND multilingual confidence >= 0.75 → trust multilingual
    (high-confidence multilingual is likely catching real sentiment VADER misses)
  - If models disagree AND multilingual confidence < 0.75 → keep VADER label
    (low-confidence disagreement → safer to stay with VADER + clean_labels.py)

This preserves:
  1. Reasonable class distribution (not 83% negative)
  2. Multilingual model's advantage on clear-cut cases (conf>=0.75)
  3. VADER's stability on ambiguous cases

Usage:
    python 02c_hybrid_labeling.py
    # Input : data_scweet/labeled.csv + data_scweet/labeled_multilingual.csv
    # Output: data_scweet/labeled_hybrid.csv
"""

import os
import pandas as pd

DATA_DIR       = 'data_scweet'
VADER_CSV      = os.path.join(DATA_DIR, 'labeled.csv')
ML_CSV         = os.path.join(DATA_DIR, 'labeled_multilingual.csv')
OUTPUT_CSV     = os.path.join(DATA_DIR, 'labeled_hybrid.csv')

# Minimum ML confidence to override VADER on a disagreement
ML_CONF_THRESHOLD = 0.75

def hybrid_label(row):
    vader = row['sentiment_vader']
    ml    = row['sentiment_ml']
    conf  = row['ml_confidence']
    
    if vader == ml:
        return vader   # Both agree — highest confidence
    elif conf >= ML_CONF_THRESHOLD:
        return ml      # ML is confident → trust it over VADER
    else:
        return vader   # Ambiguous disagreement → stay with VADER


if __name__ == '__main__':
    vader_df = pd.read_csv(VADER_CSV)
    ml_df    = pd.read_csv(ML_CSV)

    print(f'VADER  : {len(vader_df):,} tweets  dist={dict(vader_df["sentiment"].value_counts())}')
    print(f'ML     : {len(ml_df):,} tweets  dist={dict(ml_df["sentiment"].value_counts())}')

    # Merge on tweet id
    merged = vader_df.rename(columns={'sentiment': 'sentiment_vader'}).merge(
        ml_df[['id', 'sentiment', 'ml_confidence']].rename(
            columns={'sentiment': 'sentiment_ml'}),
        on='id', how='inner'
    )
    print(f'Merged : {len(merged):,} tweets')

    # Agreement stats
    agree = (merged['sentiment_vader'] == merged['sentiment_ml']).mean()
    print(f'VADER–ML agreement: {agree:.1%}')

    # Apply hybrid rule
    merged['sentiment'] = merged.apply(hybrid_label, axis=1)

    # Stats on what changed
    vader_changed = (merged['sentiment_vader'] != merged['sentiment']).sum()
    ml_override   = ((merged['sentiment_vader'] != merged['sentiment_ml']) &
                     (merged['ml_confidence'] >= ML_CONF_THRESHOLD)).sum()
    print(f'\nLabels overridden by ML (conf≥{ML_CONF_THRESHOLD}): {ml_override:,}  ({ml_override/len(merged)*100:.1f}%)')
    print(f'Total changed from VADER: {vader_changed:,}  ({vader_changed/len(merged)*100:.1f}%)')

    # Final distribution
    final_dist = merged['sentiment'].value_counts()
    final_pct  = (final_dist / len(merged) * 100).round(1)
    print(f'\nHybrid distribution:')
    for lbl in ['negative', 'neutral', 'positive']:
        print(f'  {lbl:8s}: {final_dist.get(lbl,0):6,}  ({final_pct.get(lbl,0):5.1f}%)')

    # Keep all columns from vader_df + ml_confidence
    out = merged.drop(columns=['sentiment_vader', 'sentiment_ml'])
    out.to_csv(OUTPUT_CSV, index=False)
    print(f'\nSaved: {OUTPUT_CSV}')
    print('\nTo use hybrid labels, update config_model.py:')
    print(f"  LABELED_CSV = os.path.join(DATA_DIR, 'labeled_hybrid.csv')")

    # Cross-tab: VADER vs Hybrid
    print('\nLabel changes (VADER → Hybrid):')
    ct = pd.crosstab(merged['sentiment_vader'], merged['sentiment'])
    print(ct)

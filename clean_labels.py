"""
Label Cleaning Script — VADER dengan War-Domain Lexicon Correction
====================================================================
Metode penelitian: VADER-based labeling dengan 3 koreksi berbasis domain:

1. Zero-signal correction: Ketika VADER tidak menemukan kata sentimen sama sekali
   (vader_neg=0, vader_pos=0), gunakan war-domain keyword matching sebagai fallback.

2. Balanced-signal correction: Ketika vader_neg == vader_pos (compound=0),
   artinya VADER tidak bisa menentukan arah — war keywords menentukan label.

3. Mixed-signal correction: Ketika kedua vader_neg DAN vader_pos > 0.2,
   compound tidak dapat diandalkan. Gunakan rasio sub-score + domain context.

4. Standard VADER threshold ±0.15 (lebih ketat dari default ±0.05).

Ini masih sepenuhnya VADER-based — sub-scores VADER tetap jadi sinyal utama,
koreksi hanya diterapkan ketika VADER memberikan sinyal nol atau konflik.
Dapat dideskripsikan dalam paper sebagai:
  "VADER labeling with war-domain lexicon augmentation for zero-signal cases"

Usage:
    python clean_labels.py
    # Input : data_scweet/labeled.csv  (raw VADER labels)
    # Output: data_scweet/labeled.csv  (cleaned, in-place)
"""

import os
import pandas as pd

# ── War-domain negative keywords ──────────────────────────────────────────────
# Events inherently negative in war context — VADER often misses these
NEG_WAR = {
    # English
    'kill','killed','kills','killing','dead','death','deaths','died','dying',
    'shoot','shot','shoots','attack','attacked','attacks','struck','strike',
    'bomb','bombed','bombing','missile','missiles','rocket','rockets',
    'injure','injured','injury','wound','wounded','casualties','casualty',
    'destroy','destroyed','destruction','crash','crashed','blast','explode','explosion',
    'fight','fighting','conflict','hostile','hostility','defeat','defeated',
    'loss','lost','trap','trapped','capture','captured','arrest','arrested',
    'terror','terrorism','siege','sanction','sanctions','genocide','massacre',
    'fallen','fires','fired','downed','downing','drowned','hostage',
    'prisoner','detain','detained',
    # Indonesian
    'tewas','mati','meninggal','korban','serangan','diserang','menyerang',
    'bom','rudal','hancur','hancurkan','ditembak','jatuh','terluka','luka',
    'perang','konflik','ancaman','bahaya','gagal','kalah','ditangkap',
    'dihancurkan','meledak','ledakan','terbakar'
}

# ── War-domain positive keywords ──────────────────────────────────────────────
POS_WAR = {
    # English
    'peace','ceasefire','victory','victories','win','wins','won','triumph',
    'success','successful','succeed','liberate','liberation','liberated',
    'safe','safely','saved','rescue','rescued','free','freed',
    'release','released','agreement','deal','negotiate','negotiation',
    'diplomacy','diplomatic','cooperate','cooperation','alliance',
    'hope','resolve','resolved','celebrate','celebration',
    # Indonesian
    'damai','gencatan','kemenangan','menang','berhasil','sukses','selamat',
    'diselamatkan','bebas','dibebaskan','perjanjian','negosiasi','diplomasi',
    'kerjasama','aliansi','harapan'
}

# Context-reversing negators (flip positive war word to negative context)
NEGATORS = {
    'no','not','never','fail','failed','failure','without','despite',
    'lack','lacking','instead','rather','broken','end','ended',
    'collapse','collapsed','reject','rejected','deny','denied'
}


def clean_label(row):
    """
    Apply war-domain corrections on top of VADER compound score.
    Primary signal is always VADER; corrections only when VADER returns zero/conflicting signal.
    """
    compound  = float(row['vader_compound'])
    vader_neg = float(row['vader_neg'])
    vader_pos = float(row['vader_pos'])

    text_en  = str(row['text_en']).lower()
    text_id  = str(row['text_processed']).lower()
    combined = text_en + ' ' + text_id
    words    = set(combined.split())

    neg_hits = len(words & NEG_WAR)
    pos_hits = len(words & POS_WAR)

    # ── Rule 1: Zero VADER signal → war keyword fallback ─────────────────────
    # VADER found no sentiment words at all → entirely relies on domain keywords
    if vader_neg == 0.0 and vader_pos == 0.0:
        if neg_hits > pos_hits:
            return 'negative'
        elif pos_hits > neg_hits:
            return 'positive'
        else:
            return 'neutral'

    # ── Rule 2: Balanced VADER (neg == pos, compound ≈ 0) → keyword tiebreak ─
    if abs(vader_neg - vader_pos) < 0.001 and abs(compound) < 0.01:
        if neg_hits > pos_hits:
            return 'negative'
        elif pos_hits > neg_hits:
            return 'positive'
        else:
            return 'negative' if neg_hits >= 2 else 'neutral'

    # ── Rule 3: Mixed signal (both neg AND pos > 0.2) → sub-score ratio ──────
    if vader_neg > 0.2 and vader_pos > 0.2:
        if neg_hits > pos_hits + 1:
            return 'negative'
        elif pos_hits > neg_hits + 1:
            return 'positive'
        ratio = vader_neg / (vader_neg + vader_pos)
        if ratio > 0.55:
            return 'negative'
        elif ratio < 0.45:
            return 'positive'
        else:
            return 'neutral'

    # ── Rule 4: War-context trap — positive score but negated positive context ─
    # e.g. "failure of peace agreement" → VADER: positive (sees "peace"), reality: negative
    if compound > 0.15:
        if (words & NEGATORS) and neg_hits >= 2 and pos_hits <= 1:
            return 'negative'

    # ── Rule 5: Standard VADER threshold ±0.15 ───────────────────────────────
    if compound >= 0.15:
        return 'positive'
    elif compound <= -0.15:
        return 'negative'
    else:
        return 'neutral'


if __name__ == '__main__':
    DATA_DIR   = 'data_scweet'
    INPUT_CSV  = os.path.join(DATA_DIR, 'labeled.csv')
    OUTPUT_CSV = os.path.join(DATA_DIR, 'labeled.csv')  # overwrite in-place

    df = pd.read_csv(INPUT_CSV)
    print(f'Input : {len(df):,} tweets')
    print(f'Before: {dict(df["sentiment"].value_counts())}')

    original_labels = df['sentiment'].copy()
    df['sentiment']  = df.apply(clean_label, axis=1)

    changed = (original_labels != df['sentiment']).sum()
    print(f'Labels corrected: {changed} ({changed/len(df)*100:.1f}%)')
    print(f'After : {dict(df["sentiment"].value_counts())}')

    df.to_csv(OUTPUT_CSV, index=False)
    print(f'Saved : {OUTPUT_CSV}')

    # Summary table for paper
    print('\nCorrection summary (original → corrected):')
    ct = pd.crosstab(original_labels, df['sentiment'])
    print(ct)

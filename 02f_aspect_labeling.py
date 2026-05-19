"""
02f. Aspect Labeling — Keyword-based Aspect Detection
======================================================
Strategy:
  - Definisikan 5 aspek: Militer, Diplomatik, Kemanusiaan, Geopolitik, Minyak
  - Deteksi aspek per tweet menggunakan keyword matching (case-insensitive)
  - Gunakan label sentimen dari labeled_hybrid.csv sebagai label aspek
  - Satu tweet bisa menghasilkan beberapa baris (satu per aspek terdeteksi)
  - Output: labeled_aspect.csv

Usage:
    python 02f_aspect_labeling.py
    # Input : data_scweet/labeled_hybrid.csv
    # Output: data_scweet/labeled_aspect.csv
"""

import os
import re
import pandas as pd

DATA_DIR   = "data_scweet"
INPUT_CSV  = os.path.join(DATA_DIR, "labeled_hybrid.csv")
OUTPUT_CSV = os.path.join(DATA_DIR, "labeled_aspect.csv")

# ── Definisi 5 Aspek + keyword ─────────────────────────────────────────────
ASPECTS = {
    "militer": {
        "label"       : "Militer",
        "aspect_text" : "serangan militer perang senjata",   # input ke BERT
        "keywords"    : [
            "serangan", "rudal", "drone", "bom", "tentara", "perang", "senjata",
            "pangkalan", "tembak", "ledakan", "pertempuran", "invasi", "nuklir",
            "pasukan", "angkatan", "operasi militer", "jet tempur", "kapal perang",
            "artileri", "roket", "intersep", "pertahanan udara", "iron dome",
            "tank", "militer", "komandan", "irgc", "idf", "brigade", "korps",
            "missile", "strike", "bomb", "weapon", "fighter jet", "warship",
            "airstrike", "drone strike", "ballistic", "hypersonic",
        ],
    },
    "diplomatik": {
        "label"       : "Diplomatik",
        "aspect_text" : "diplomasi negosiasi perdamaian sanksi",
        "keywords"    : [
            "gencatan senjata", "gencatan", "negosiasi", "pbb", "sanksi",
            "resolusi", "diplomasi", "perundingan", "perjanjian", "embargo",
            "dewan keamanan", "ceasefire", "negotiation", "mediasi",
            "pernyataan diplomatik", "konferensi perdamaian", "menteri luar negeri",
            "menlu", "hubungan diplomatik", "duta besar", "diplomat",
            "un security council", "treaty", "normalisasi", "abraham accords",
            "biden", "trump", "blinken", "erdogan", "zelenskyy",
        ],
    },
    "kemanusiaan": {
        "label"       : "Kemanusiaan",
        "aspect_text" : "korban sipil kemanusiaan pengungsi",
        "keywords"    : [
            "korban", "pengungsi", "warga sipil", "bantuan kemanusiaan",
            "rumah sakit", "anak-anak", "perempuan", "kelaparan",
            "krisis kemanusiaan", "meninggal", "terluka", "tewas",
            "evakuasi", "kamp pengungsi", "palestina", "gaza", "rakyat",
            "jiwa", "kematian", "cedera", "humanitarian", "refugee",
            "civilian", "hospital", "aid", "famine", "displacement",
            "unrwa", "icrc", "who", "unicef", "msf",
        ],
    },
    "geopolitik": {
        "label"       : "Geopolitik",
        "aspect_text" : "geopolitik pengaruh kawasan aliansi",
        "keywords"    : [
            "timur tengah", "kawasan", "pengaruh", "aliansi", "proksi",
            "hezbollah", "hamas", "yaman", "houthi", "suriah", "irak",
            "regional", "geopolitik", "arab", "nato", "rusia", "china",
            "sekutu", "dominasi", "kepentingan nasional", "balance of power",
            "proxy war", "sphere of influence", "middle east", "gulf",
            "saudi arabia", "turki", "erdogan", "arab saudi", "opec plus",
            "as ", " as,", "amerika serikat", "washington", "beijing", "moskow",
        ],
    },
    "minyak": {
        "label"       : "Minyak & Ekonomi",
        "aspect_text" : "harga minyak ekonomi energi",
        "keywords"    : [
            "minyak", "bbm", "harga minyak", "opec", "crude oil",
            "oil price", "pertamina", "bahan bakar", "energi", "gas alam",
            "pasar", "inflasi", "dollar", "perdagangan", "ekspor minyak",
            "impor minyak", "saham", "rupiah", "dampak ekonomi", "resesi",
            "brent", "wti", "barrel", "petroleum", "lng", "lpg",
            "harga bbm", "subsidi", "ekonomi global", "supply chain",
        ],
    },
}


def detect_aspects(text: str) -> dict:
    """
    Deteksi aspek yang muncul dalam tweet.
    Return: {aspect_key: [matched_keywords]}
    """
    text_lower = text.lower()
    found = {}
    for asp_key, asp_info in ASPECTS.items():
        matched = [kw for kw in asp_info["keywords"] if kw in text_lower]
        if matched:
            found[asp_key] = matched
    return found


if __name__ == "__main__":
    df = pd.read_csv(INPUT_CSV).dropna(subset=["text_clean", "sentiment"]).reset_index(drop=True)
    print(f"Input: {len(df):,} tweets dari {INPUT_CSV}")
    print(f"Distribusi label: {dict(df['sentiment'].value_counts())}")

    rows = []
    tweets_with_aspect = 0
    aspect_count = {k: 0 for k in ASPECTS}

    for _, row in df.iterrows():
        text     = str(row["text_clean"])
        found    = detect_aspects(text)
        if not found:
            continue
        tweets_with_aspect += 1
        for asp_key, matched_kw in found.items():
            aspect_count[asp_key] += 1
            rows.append({
                "id"              : row.get("id", ""),
                "text_clean"      : text,
                "aspect"          : asp_key,
                "aspect_label"    : ASPECTS[asp_key]["label"],
                "aspect_text"     : ASPECTS[asp_key]["aspect_text"],
                "sentiment"       : row["sentiment"],
                "ml_confidence"   : row.get("ml_confidence", 0.5),
                "matched_keywords": ", ".join(matched_kw[:5]),   # simpan max 5 kw
            })

    df_out = pd.DataFrame(rows)
    print(f"\nHasil:")
    print(f"  Tweet dengan >= 1 aspek : {tweets_with_aspect:,} / {len(df):,} ({tweets_with_aspect/len(df)*100:.1f}%)")
    print(f"  Total baris (tweet×aspek): {len(df_out):,}")

    print(f"\nPer aspek:")
    for k, n in aspect_count.items():
        pct = n / tweets_with_aspect * 100 if tweets_with_aspect else 0
        print(f"  {ASPECTS[k]['label']:20s}: {n:5,} tweet ({pct:.1f}%)")

    print(f"\nDistribusi sentimen (setelah expand):")
    for lbl in ["negative", "neutral", "positive"]:
        n = (df_out["sentiment"] == lbl).sum()
        print(f"  {lbl:8s}: {n:6,}  ({n/len(df_out)*100:.1f}%)")

    df_out.to_csv(OUTPUT_CSV, index=False)
    print(f"\n✅ Saved: {OUTPUT_CSV}")
    print(f"\nNext: jalankan notebook 06_ac_abilstm_training.ipynb")

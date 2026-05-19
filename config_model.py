"""
Konfigurasi hyperparameter dan path untuk pipeline model SC-ABiLSTM
Self-training iteration: labeled_self_trained.csv (cleaner labels → lower dropout)
"""

import os

# ─── Path data ────────────────────────────────────────────────────────────────
DATA_DIR           = "data_scweet"
# Labeling options — uncomment ONE:
# labeled.csv          : VADER + war-domain clean_labels.py correction (baseline)
# labeled_hybrid.csv   : VADER + multilingual high-conf override (recommended ↑ accuracy)
# labeled_multilingual.csv : raw multilingual only (skewed 83% neg — do NOT use)
LABELED_CSV        = os.path.join(DATA_DIR, "labeled_hybrid.csv")   # hybrid: VADER + multilingual (best proven config)
EMBEDDINGS_FILE    = os.path.join(DATA_DIR, "embeddings.npz")
MODEL_DIR          = "model_output"
BEST_MODEL_PATH    = os.path.join(MODEL_DIR, "best_scabilstm.pt")
RESULTS_PATH       = os.path.join(MODEL_DIR, "eval_results.json")
CONFUSION_MATRIX_PATH = os.path.join(MODEL_DIR, "confusion_matrix.png")

# ─── IndoBERTweet ─────────────────────────────────────────────────────────────
INDOBERTWEET_MODEL = "indolem/indobertweet-base-uncased"
MAX_SEQ_LEN        = 96      # tweet pendek, 64 token sudah cukup
EMBED_BATCH_SIZE   = 64      # batch saat ekstraksi embedding
BERT_DIM           = 768     # dimensi output IndoBERTweet

# ─── SC-ABiLSTM ───────────────────────────────────────────────────────────────
# Arsitektur: 1 BiLSTM layer (mengurangi overfitting vs 2 layer)
# CLS shortcut: concat(BERT CLS [768] + attention context [512]) → classifier [1280→3]
HIDDEN_DIM         = 256     # must match best checkpoint (bilstm weight_ih [1024,768] = 4×256×768)
NUM_LSTM_LAYERS    = 1       # 1 layer cukup, 2 layer terbukti overfit pada dataset ini
DROPOUT            = 0.6     # matches 77% checkpoint training config

# ─── Training ─────────────────────────────────────────────────────────────────
NUM_CLASSES        = 3       # positive, negative, neutral
LABEL_MAP          = {"negative": 0, "neutral": 1, "positive": 2}
LABEL_NAMES        = ["negative", "neutral", "positive"]

TRAIN_RATIO        = 0.70
VAL_RATIO          = 0.15
TEST_RATIO         = 0.15

BATCH_SIZE         = 16       # lebih besar → gradient lebih stabil dengan frozen BERT
LEARNING_RATE      = 2e-4     # 3e-4→2e-4: reduce oscillation (was swinging ±15% val acc early)
BERT_LR            = 0.0      # tidak digunakan — BERT sepenuhnya frozen
BERT_UNFREEZE_FROM = 12       # 12 = semua layer frozen (tidak ada yang di-unfreeze)
NUM_EPOCHS         = 40       # cukup untuk konvergensi dengan frozen BERT
EARLY_STOPPING     = 10        # best proven value
WARMUP_EPOCHS      = 3        # warmup 2 epoch untuk stabilisasi awal
RANDOM_SEED        = 42

# ─── Labeling thresholds (VADER compound score) ───────────────────────────────
# Threshold ±0.15 mengurangi 570 label borderline yang noisy (±0.05 terlalu permissif)
# Semua 10k+ tweet tetap dipertahankan — hanya re-label, bukan filter
VADER_POS_THRESHOLD =  0.15   # compound >= threshold → positive
VADER_NEG_THRESHOLD = -0.15   # compound <= threshold → negative
# compound antara -0.15 dan 0.15 → neutral

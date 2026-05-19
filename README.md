# Iran War Sentiment Analysis

Sentiment analysis of Indonesian tweets about the Iran-Israel war conflict, using **IndoBERTweet** embeddings and **SC-ABiLSTM** (Self-Attention Bidirectional LSTM) classification.

**Universitas Indonesia — Faculty of Computer Science**

---

## Research Architecture

```
Data Crawling (Scweet/X API)
        ↓
01_preprocessing.ipynb   — Text Cleaning → Normalization → Tokenization → Stopwords
        ↓
02_labeling.ipynb        — Translate ID→EN (GoogleTranslator) → VADER Lexicon → Labels
        ↓
03_indobertweet_embedding.ipynb  — IndoBERTweet encoder → CLS embeddings → t-SNE viz
        ↓
04_scabilstm_training.ipynb      — BiLSTM + Bahdanau Attention + Softmax → training
        ↓
05_evaluation.ipynb              — Accuracy · F1 · Confusion Matrix · Error Analysis
```

---

## Project Structure

```
iran-war-sentiment-analysis/
│
├── data_scweet/
│   ├── iran_war_tweets_indo_fixed.csv   # raw scraped tweets
│   ├── preprocessed.csv                 # after notebook 01
│   ├── labeled.csv                      # after notebook 02 (with sentiment column)
│   └── embeddings.npz                   # after notebook 03 (CLS vectors)
│
├── model_output/
│   ├── best_scabilstm.pt                # saved best model checkpoint
│   ├── eval_results.json                # accuracy, F1, classification report
│   ├── tsne_embeddings.png              # t-SNE visualization
│   ├── training_curves.png              # loss & accuracy per epoch
│   └── confusion_matrix.png            # normalized confusion matrix
│
├── 01_preprocessing.ipynb
├── 02_labeling.ipynb
├── 03_indobertweet_embedding.ipynb
├── 04_scabilstm_training.ipynb
├── 05_evaluation.ipynb
│
├── config_model.py          # hyperparameters & paths for model pipeline
├── config_scweet.py         # scraper config (keywords, auth token, target)
├── iran_scraper_scweet.py   # Twitter/X scraper (Scweet-based)
├── label_sentiment.py       # standalone VADER labeling script
├── fix_csv_multiline.py     # CSV repair utility
├── generate_notebooks.py    # regenerates all .ipynb files from scratch
└── requirements.txt
```

---

## Setup

### 1. Clone & create virtual environment

```bash
git clone <repo-url>
cd iran-war-sentiment-analysis
python3 -m venv .
source bin/activate          # Windows: bin\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

Key packages:
| Package | Purpose |
|---|---|
| `scweet` | Twitter/X scraping |
| `vaderSentiment` | Sentiment lexicon labeling |
| `deep-translator` | Indonesian → English translation |
| `transformers` | IndoBERTweet model (HuggingFace) |
| `torch` | PyTorch for SC-ABiLSTM training |
| `scikit-learn` | Metrics, PCA, t-SNE |
| `nltk` | Indonesian stopwords |

### 3. Download NLTK data

```python
import nltk
nltk.download('stopwords')
```

### 4. Configure scraper (optional — data already included)

Edit `config_scweet.py`:
```python
AUTH_TOKEN = "your_x_auth_token_here"   # from x.com browser cookies
TARGET     = 20000                        # number of tweets to collect
```

---

## Running the Pipeline

Run notebooks **in order** — each notebook's output is the next one's input.

```bash
jupyter notebook
```

| # | Notebook | Input | Output | Est. Time |
|---|---|---|---|---|
| 01 | `01_preprocessing.ipynb` | `iran_war_tweets_indo_fixed.csv` | `preprocessed.csv` | ~2 min |
| 02 | `02_labeling.ipynb` | `preprocessed.csv` | `labeled.csv` | ~15–30 min* |
| 03 | `03_indobertweet_embedding.ipynb` | `labeled.csv` | `embeddings.npz` + t-SNE plot | ~10–20 min** |
| 04 | `04_scabilstm_training.ipynb` | `labeled.csv` | `best_scabilstm.pt` | ~30–60 min** |
| 05 | `05_evaluation.ipynb` | `best_scabilstm.pt` | `eval_results.json` + plots | ~5 min |

\* Notebook 02 requires internet access for Google Translate. It auto-checkpoints every 30 tweets — safe to restart if interrupted.

\*\* First run downloads IndoBERTweet from HuggingFace (~500MB). Cached locally after that.

---

## Model: SC-ABiLSTM

**SC-ABiLSTM** = Sentiment Classification with Attention-Based Bidirectional LSTM

```
IndoBERTweet (frozen encoder)
    → hidden states [batch, seq_len, 768]
BiLSTM (2 layers, hidden=256, bidirectional)
    → output [batch, seq_len, 512]
Bahdanau Self-Attention
    → context vector [batch, 512]
Dropout (p=0.3)
Linear → Softmax
    → {negative, neutral, positive}
```

| Component | Parameters |
|---|---|
| IndoBERTweet encoder | ~110M (frozen) |
| BiLSTM + Attention + Classifier | ~4.4M (trainable) |

**Training config** (see `config_model.py`):

```python
MAX_SEQ_LEN    = 64
HIDDEN_DIM     = 256
NUM_LSTM_LAYERS= 2
DROPOUT        = 0.3
LEARNING_RATE  = 2e-4
BATCH_SIZE     = 32
NUM_EPOCHS     = 20      # with early stopping (patience=4)
```

**Train/Val/Test split:** 70% / 15% / 15% (stratified)

---

## Dataset

- **Source:** Twitter/X, scraped via Scweet
- **Language:** Indonesian (`lang:in`)
- **Keywords:** perang israel, serangan iran, israel iran, hezbollah, houthi, lebanon israel, nato iran, etc.
- **Size:** ~10,000 tweets (post-deduplication and language filtering)
- **Period:** 2026

**Label distribution (VADER on translated text):**

| Label | Count | % |
|---|---|---|
| Negative | ~6,300 | ~62% |
| Neutral | ~2,500 | ~25% |
| Positive | ~1,300 | ~13% |

---

## Known Issues & Fixes

| Issue | Fix Applied |
|---|---|
| `TSNE() got unexpected keyword argument 'n_iter'` | Changed to `max_iter` (scikit-learn ≥ 1.2) |
| `FileNotFoundError: model_output/tsne_embeddings.png` | Added `Path('model_output').mkdir(exist_ok=True)` |
| Google Translate rate limit during labeling | Batch size 30 + 2s delay + auto-checkpoint |

---

## Training Observations

The training curves show **overfitting from epoch 2** — Train Acc reaches ~84% while Val Acc plateaus at ~72%. This is expected given frozen IndoBERTweet weights and class imbalance (62% negative).

**Recommended improvements:**
1. Unfreeze last 2–4 BERT layers with low LR (1e-5) — partial fine-tuning
2. Add class weights to CrossEntropyLoss for imbalance
3. Increase dropout to 0.4–0.5
4. Reduce BiLSTM hidden dim to 128

---

## References

- Koto et al. (2021). *IndoBERTweet: A Pretrained Language Model for Indonesian Twitter*. EMNLP.
- Hutto & Gilbert (2014). *VADER: A Parsimonious Rule-based Model for Sentiment Analysis of Social Media Text*. ICWSM.
- Graves & Schmidhuber (2005). *Framewise phoneme classification with bidirectional LSTM and other neural network architectures*. Neural Networks.

# Investing Research Retrieval

CS410 Fall 2026 course project by Vikas Ramasubban (vikasr2).

This tool searches investing news, earnings and policy documents. It tags each document with tickers, themes and sentiment, removes off-topic documents, and can make a digest of the most important recent items.

The `data/` folder has 29 synthetic sample documents for testing. `fetch.py` can download real data.

## Setup

Needs Python 3.

```
pip install -r requirements.txt
python3 tests.py
```

The tests should print `All tests passed.` and `Fetch parsing tests passed.`

## How to use

**Search**

Put any search you want in quotes. These are just examples:
```
python3 search.py "AMD guidance"
python3 search.py "data center" --ticker NVDA
python3 search.py "export rules" --type policy
python3 search.py "cloud capex spending" --sort impact
```

You can combine any of these options:
- `--k 10` number of results (default 5)
- `--ticker AMD` only documents about that company
- `--theme "Export controls"` only documents with that theme (names are in `data/themes.json`)
- `--type earnings` only `news`, `earnings` or `policy`
- `--sort impact` order by impact instead of relevance
- `--mode bm25` search method: `bm25`, `dense`, `rrf` (default) or `hybrid`
- `--data realdata` search a different data folder

Example with several options:
```
python3 search.py "data center" --ticker AMD --type earnings --sort impact --k 10
```
Run `python3 search.py -h` to see all options. `digest.py`, `fetch.py` and `evaluate.py` also have `-h`.

**Digest** (top recent documents grouped by theme or ticker)
```
python3 digest.py
python3 digest.py --by ticker --days 30 --top 2
```

**Download real data**
```
python3 fetch.py
python3 search.py "export controls" --data realdata
python3 digest.py --data realdata --days 14
```
This pulls Federal Reserve press releases, Yahoo Finance and Google News headlines, and SEC filings into `realdata/`. Options: `--tickers`, `--per-source`, `--no-sec`. The `realdata/` folder is not committed.

**Add your own documents** from a CSV with columns `date,type,title,text`:
```
cp -r data mydata
python3 ingest.py examples/sample_import.csv --data mydata
```

**Evaluate**
```
python3 evaluate.py
```

Every command takes `--data <folder>` (default `data`). To track other companies or topics, edit `data/tickers.json` and `data/themes.json`.

## How it works

- `pipeline.py` has the main code. The other scripts are command-line wrappers.
- **Tokenizing:** lowercase, remove stop words, simple suffix stemming ("rules" becomes "rule").
- **Tickers:** found by matching company names and aliases from `tickers.json`.
- **Themes:** a theme is tagged when 2 or more of its keywords appear.
- **Sentiment:** counts positive and negative words from the Loughran-McDonald finance word lists (`data/lm_*.txt`), plus some market words (jumps, falls, etc.), and treats "rate hike" and "export controls" as negative. A "not" or "no" right before a word flips it.
- **Off-topic filter:** documents with no ticker and no theme words are skipped.
- **Search:** BM25 keyword search and LSA vector search (TF-IDF + SVD). The default `rrf` mode combines both with Reciprocal Rank Fusion. Ticker names in a query are expanded to all their aliases.
- **Impact score:** 0.4 × recency + 0.4 × document type (earnings > policy > news) + 0.2 × sentiment strength.
- **Digest:** groups recent documents by theme or ticker and keeps the highest-impact ones.
- `fetch.py` downloads the RSS feeds and SEC data, `ingest.py` adds CSV rows, and `evaluate.py` scores search and sentiment.

## Results

Search on 10 test queries (sample data):

| Method | P@5 | R@5 |
|---|---|---|
| BM25 | 0.52 | 0.85 |
| LSA vectors | 0.54 | 0.88 |
| RRF (default) | 0.56 | 0.91 |

Sentiment on hand-labeled real headlines (`data/sentiment_labels.csv`, test half): 37/58 correct, compared to 32/58 for always guessing neutral. VADER got 17/58 and an earlier word list got 32/58.

## Limitations

- Search and digest work on real data, but the search scores (P@5, R@5) are measured on the sample data, since the real documents don't have relevance labels. The search test set is also small (10 queries).
- Sentiment is word counting, so it misses context.
- Real data is headlines and filing info only, not full articles.
- Ticker and theme lists are written by hand.

---

Assisted by Claude.

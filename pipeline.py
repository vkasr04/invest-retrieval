import json
import os
import re
from datetime import date
import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD

STOP = ["a", "an", "the", "of", "on", "in", "for", "to", "and", "or", "is", "are", "was", "its", "it", "how", "did", "what", "with", "as", "at", "by", "from", "this", "that", "be", "will", "who", "which", "do", "does", "besides"]

NEGATORS = ["not", "no", "never", "without", "nor"]

MARKET_POSITIVE = ["rise", "rises", "rose", "rising", "jump", "jumps", "jumped", "soar", "soars", "soared", "rally", "rallies", "rallied", "surge", "surges", "surged", "climb", "climbs", "climbed", "rebound", "rebounds", "rebounded", "record", "growth", "grow", "grows", "grew", "beat", "beats", "tops", "upgrade", "upgrades", "outperform", "outperforms", "boost", "boosts", "higher"]
MARKET_NEGATIVE = ["fall", "falls", "fell", "drop", "drops", "dropped", "dip", "dips", "slip", "slips", "slide", "slides", "slump", "slumps", "plunge", "plunges", "tumble", "tumbles", "tumbling", "sink", "sinks", "sank", "downgrade", "downgrades", "miss", "misses", "halt", "halts", "halted", "squeeze", "lawsuit", "lawsuits", "fines", "probe", "warns", "bailing", "outage", "lower"]
NEGATIVE_PHRASES = [r"\b(raise[sd]?|hike[sd]?|hiking)\b[^.]{0,30}\brates?\b", r"\brate hikes?\b", r"\bexport (controls?|restrictions?|curbs?|limits?)\b", r"\b(tighten\w*|curbs?|restricts?)\b"]

TYPE_WEIGHT = {"earnings": 1.0, "policy": 0.9, "news": 0.7}
RRF_K = 60

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def load_json(path):
    f = open(path)
    data = json.load(f)
    f.close()
    return data


def save_json(path, data):
    f = open(path, "w")
    json.dump(data, f, indent=1)
    f.close()


def load_words(path):
    f = open(path)
    words = f.read().split()
    f.close()
    return words


def build_word_sets():
    positive = set()
    negative = set()
    lm_pos = load_words(DATA_DIR + "/lm_positive.txt")
    lm_neg = load_words(DATA_DIR + "/lm_negative.txt")
    for i in range(len(lm_pos)):
        positive.add(lm_pos[i])
    for i in range(len(MARKET_POSITIVE)):
        positive.add(MARKET_POSITIVE[i])
    for i in range(len(lm_neg)):
        if lm_neg[i] not in positive:
            negative.add(lm_neg[i])
    for i in range(len(MARKET_NEGATIVE)):
        negative.add(MARKET_NEGATIVE[i])
    return positive, negative


POSITIVE_WORDS, NEGATIVE_WORDS = build_word_sets()


def stem(word):
    if len(word) > 5 and word.endswith("ing"):
        return word[:-3]
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith("ed"):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    result = []
    for i in range(len(words)):
        if words[i] not in STOP:
            result.append(stem(words[i]))
    return result


def has_phrase(text, phrase):
    if re.search(r"\b" + re.escape(phrase) + r"\b", text):
        return True
    return False


def find_tickers(text, tickers):
    text = text.lower()
    found = []
    for ticker in tickers:
        aliases = tickers[ticker]
        for i in range(len(aliases)):
            if has_phrase(text, aliases[i]):
                found.append(ticker)
                break
    return found


def find_themes(text, themes, min_hits=2):
    text = text.lower()
    found = []
    for theme in themes:
        words = themes[theme]
        count = 0
        for i in range(len(words)):
            if has_phrase(text, words[i]):
                count = count + 1
        if count >= min_hits:
            found.append(theme)
    return found


def sentiment_score(text):
    words = re.findall(r"[a-z]+(?:'[a-z]+)?", text.lower())
    score = 0
    for i in range(len(words)):
        value = 0
        if words[i] in POSITIVE_WORDS:
            value = 1
        if words[i] in NEGATIVE_WORDS:
            value = -1
        if value != 0:
            start = i - 3
            if start < 0:
                start = 0
            for j in range(start, i):
                if words[j] in NEGATORS or words[j].endswith("n't"):
                    value = -value
                    break
        score = score + value
    low = text.lower()
    for i in range(len(NEGATIVE_PHRASES)):
        if re.search(NEGATIVE_PHRASES[i], low):
            score = score - 1
            break
    return score


def sentiment_label(score):
    if score > 0:
        return "positive"
    if score < 0:
        return "negative"
    return "neutral"


def to_date(s):
    parts = s.split("-")
    return date(int(parts[0]), int(parts[1]), int(parts[2]))


def impact_score(doc, newest):
    days_old = (newest - to_date(doc["date"])).days
    recency = 1 - days_old / 30
    if recency < 0:
        recency = 0
    type_w = 0.5
    if doc["type"] in TYPE_WEIGHT:
        type_w = TYPE_WEIGHT[doc["type"]]
    strength = abs(doc["sentiment_score"])
    if strength > 3:
        strength = 3
    return round(0.4 * recency + 0.4 * type_w + 0.2 * strength / 3, 3)


def tag_docs(docs, tickers, themes):
    newest = to_date(docs[0]["date"])
    for i in range(len(docs)):
        if to_date(docs[i]["date"]) > newest:
            newest = to_date(docs[i]["date"])
    for i in range(len(docs)):
        full = docs[i]["title"] + " " + docs[i]["text"]
        docs[i]["tickers"] = find_tickers(full, tickers)
        docs[i]["themes"] = find_themes(full, themes)
        docs[i]["sentiment_score"] = sentiment_score(full)
        docs[i]["sentiment"] = sentiment_label(docs[i]["sentiment_score"])
        if len(docs[i]["tickers"]) == 0 and len(find_themes(full, themes, 1)) == 0:
            docs[i]["relevant"] = False
        else:
            docs[i]["relevant"] = True
    for i in range(len(docs)):
        docs[i]["impact"] = impact_score(docs[i], newest)
    return docs, newest


def expand_query(query, tickers):
    found = find_tickers(query, tickers)
    extra = []
    for i in range(len(found)):
        extra.append(found[i].lower())
        aliases = tickers[found[i]]
        for j in range(len(aliases)):
            extra.append(aliases[j])
    return query + " " + " ".join(extra)


def top_first(scores, min_score):
    pairs = []
    for i in range(len(scores)):
        if scores[i] > min_score:
            pairs.append([scores[i], -i])
    pairs.sort(reverse=True)
    order = []
    for i in range(len(pairs)):
        order.append(-pairs[i][1])
    return order


def rrf(lists, weights):
    totals = {}
    first_seen = []
    for i in range(len(lists)):
        for r in range(len(lists[i])):
            d = lists[i][r]
            if d not in totals:
                totals[d] = 0
                first_seen.append(d)
            totals[d] = totals[d] + weights[i] / (RRF_K + r + 1)
    pairs = []
    for i in range(len(first_seen)):
        pairs.append([totals[first_seen[i]], -i])
    pairs.sort(reverse=True)
    order = []
    for i in range(len(pairs)):
        order.append(first_seen[-pairs[i][1]])
    return order


def sort_by_impact(docs):
    pairs = []
    for i in range(len(docs)):
        pairs.append([docs[i]["impact"], -i])
    pairs.sort(reverse=True)
    result = []
    for i in range(len(pairs)):
        result.append(docs[-pairs[i][1]])
    return result


class Index:
    def __init__(self, docs, tickers, themes):
        self.tickers = tickers
        self.themes = themes
        self.docs, self.newest = tag_docs(docs, tickers, themes)
        texts = []
        tokens = []
        for i in range(len(self.docs)):
            d = self.docs[i]
            texts.append(d["title"] + " " + d["text"] + " " + " ".join(d["tickers"]))
            tokens.append(tokenize(texts[i]))
        self.bm25 = BM25Okapi(tokens)
        self.tfidf = TfidfVectorizer(tokenizer=tokenize, lowercase=False, token_pattern=None)
        matrix = self.tfidf.fit_transform(texts)
        n = min(20, len(texts) - 1, matrix.shape[1] - 1)
        self.svd = TruncatedSVD(n_components=n, random_state=0)
        vecs = self.svd.fit_transform(matrix)
        for i in range(len(vecs)):
            vecs[i] = vecs[i] / (np.linalg.norm(vecs[i]) + 1e-9)
        self.vecs = vecs

    def bm25_order(self, query):
        scores = self.bm25.get_scores(tokenize(query))
        return top_first(scores, 0)

    def dense_order(self, query):
        q = self.svd.transform(self.tfidf.transform([query]))[0]
        q = q / (np.linalg.norm(q) + 1e-9)
        scores = np.dot(self.vecs, q)
        return top_first(scores, 0.2)

    def ranked_ids(self, query, mode="rrf", expand=True):
        if expand:
            query = expand_query(query, self.tickers)
        if mode == "bm25":
            return self.bm25_order(query)
        if mode == "dense":
            return self.dense_order(query)
        if mode == "hybrid":
            return rrf([self.bm25_order(query), self.dense_order(query)], [1.0, 0.5])
        return rrf([self.bm25_order(query), self.dense_order(query)], [1.0, 1.0])

    def search(self, query, k=5, mode="rrf", expand=True, ticker=None, theme=None, doc_type=None, sort="relevance"):
        order = self.ranked_ids(query, mode, expand)
        results = []
        for i in range(len(order)):
            d = self.docs[order[i]]
            if not d["relevant"]:
                continue
            if ticker is not None and ticker.upper() not in d["tickers"]:
                continue
            if theme is not None and theme not in d["themes"]:
                continue
            if doc_type is not None and d["type"] != doc_type:
                continue
            results.append(d)
            if len(results) == k:
                break
        if sort == "impact":
            results = sort_by_impact(results)
        return results

    def digest(self, days=7, by="theme", top=3):
        groups = {}
        for i in range(len(self.docs)):
            d = self.docs[i]
            if not d["relevant"]:
                continue
            if (self.newest - to_date(d["date"])).days > days:
                continue
            if by == "ticker":
                keys = d["tickers"]
            else:
                keys = d["themes"]
            for j in range(len(keys)):
                if keys[j] not in groups:
                    groups[keys[j]] = []
                groups[keys[j]].append(d)
        for key in groups:
            groups[key] = sort_by_impact(groups[key])[:top]
        return groups


def build_index(folder="data"):
    docs = load_json(folder + "/docs.json")
    tickers = load_json(folder + "/tickers.json")
    themes = load_json(folder + "/themes.json")
    return Index(docs, tickers, themes)

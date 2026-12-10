import argparse
import json
import re
import shutil
import os
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from html import unescape

USER_AGENT = "CS410 investing retrieval project (student use) vikasr2@illinois.edu"

FED_FEED = "https://www.federalreserve.gov/feeds/press_all.xml"
YAHOO_FEED = "https://feeds.finance.yahoo.com/rss/2.0/headline?s={ticker}&region=US&lang=en-US"
GOOGLE_FEED = "https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en"
SEC_FEED = "https://data.sec.gov/submissions/CIK{cik}.json"

SEC_CIK = {
    "NVDA": "0001045810",
    "AMD": "0000002488",
    "AAPL": "0000320193",
    "MSFT": "0000789019",
    "TSLA": "0001318605",
    "AMZN": "0001018724",
    "GOOGL": "0001652044"
}

SEC_ITEMS = {
    "1.01": "Entry into a material definitive agreement",
    "2.02": "Results of operations and financial condition",
    "5.02": "Departure or appointment of directors or officers",
    "7.01": "Regulation FD disclosure",
    "8.01": "Other events",
    "9.01": "Financial statements and exhibits"
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    resp = urllib.request.urlopen(req, timeout=20)
    data = resp.read()
    resp.close()
    return data


def clean(text):
    if text is None:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = unescape(text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def to_iso(pub):
    try:
        return parsedate_to_datetime(pub).strftime("%Y-%m-%d")
    except Exception:
        return None


def parse_rss(xml_bytes, doc_type, limit):
    root = ET.fromstring(xml_bytes)
    items = root.findall(".//item")
    docs = []
    for i in range(len(items)):
        if len(docs) == limit:
            break
        title = clean(items[i].findtext("title"))
        text = clean(items[i].findtext("description"))
        link = clean(items[i].findtext("link"))
        day = to_iso(clean(items[i].findtext("pubDate")))
        if title == "" or day is None:
            continue
        if text == "" or text == title:
            text = title
        docs.append({"type": doc_type, "date": day, "title": title, "text": text, "url": link})
    return docs


def parse_sec(json_bytes, ticker, limit):
    data = json.loads(json_bytes)
    recent = data["filings"]["recent"]
    cik = str(int(data["cik"]))
    docs = []
    for i in range(len(recent["form"])):
        if len(docs) == limit:
            break
        form = recent["form"][i]
        if form not in ["8-K", "10-Q", "10-K"]:
            continue
        day = recent["filingDate"][i]
        parts = []
        if form == "8-K":
            codes = recent["items"][i].split(",")
            for j in range(len(codes)):
                code = codes[j].strip()
                if code in SEC_ITEMS:
                    parts.append(SEC_ITEMS[code])
            if "2.02" in recent["items"][i]:
                parts.append("earnings release quarterly results revenue")
        else:
            parts.append("periodic report with financial statements revenue and risk factors")
        name = ticker
        if "name" in data:
            name = data["name"]
        title = ticker + " " + form + " filing (" + day + ")"
        text = name + " filed a " + form + ". " + ". ".join(parts)
        acc = recent["accessionNumber"][i].replace("-", "")
        url = "https://www.sec.gov/Archives/edgar/data/" + cik + "/" + acc + "/" + recent["primaryDocument"][i]
        docs.append({"type": "earnings", "date": day, "title": title, "text": text, "url": url})
    return docs


def fetch_rss(name, url, doc_type, limit):
    try:
        docs = parse_rss(get(url), doc_type, limit)
    except Exception as e:
        print("  " + name + ": failed (" + str(e)[:80] + ")")
        return []
    print("  " + name + ": " + str(len(docs)) + " documents")
    return docs


def fetch_sec(ticker, limit):
    try:
        docs = parse_sec(get(SEC_FEED.format(cik=SEC_CIK[ticker])), ticker, limit)
    except Exception as e:
        print("  SEC " + ticker + ": failed (" + str(e)[:80] + ")")
        return []
    print("  SEC " + ticker + ": " + str(len(docs)) + " documents")
    return docs


def main():
    parser = argparse.ArgumentParser(description="Download real documents from public feeds")
    parser.add_argument("--out", default="realdata")
    parser.add_argument("--tickers", default="NVDA,AMD,AAPL,MSFT,TSLA,AMZN,GOOGL")
    parser.add_argument("--per-source", type=int, default=10)
    parser.add_argument("--no-sec", action="store_true")
    args = parser.parse_args()

    tickers = args.tickers.split(",")
    limit = args.per_source
    all_docs = []

    print("Fetching Federal Reserve press releases")
    all_docs = all_docs + fetch_rss("Federal Reserve", FED_FEED, "policy", limit)

    print("Fetching news headlines")
    for i in range(len(tickers)):
        t = tickers[i].strip().upper()
        found = fetch_rss("Yahoo Finance " + t, YAHOO_FEED.format(ticker=t), "news", limit)
        if len(found) == 0:
            q = urllib.parse.quote(t + " stock")
            found = fetch_rss("Google News " + t, GOOGLE_FEED.format(query=q), "news", limit)
        all_docs = all_docs + found

    print("Fetching policy news")
    policy_queries = ["export controls semiconductors", "Federal Reserve interest rates", "electric vehicle tax credit", "CHIPS Act"]
    for i in range(len(policy_queries)):
        q = urllib.parse.quote(policy_queries[i])
        all_docs = all_docs + fetch_rss("Google News '" + policy_queries[i] + "'", GOOGLE_FEED.format(query=q), "news", limit)

    if not args.no_sec:
        print("Fetching SEC filings")
        for i in range(len(tickers)):
            t = tickers[i].strip().upper()
            if t in SEC_CIK:
                all_docs = all_docs + fetch_sec(t, 5)

    seen = {}
    docs = []
    for i in range(len(all_docs)):
        key = all_docs[i]["title"].lower()
        if key in seen:
            continue
        seen[key] = True
        all_docs[i]["id"] = "r" + str(len(docs) + 1).zfill(4)
        docs.append(all_docs[i])

    if len(docs) == 0:
        print("No documents downloaded. Check your internet connection.")
    else:
        if not os.path.exists(args.out):
            os.makedirs(args.out)
        f = open(args.out + "/docs.json", "w")
        json.dump(docs, f, indent=1)
        f.close()
        names = ["tickers.json", "themes.json"]
        for i in range(len(names)):
            if not os.path.exists(args.out + "/" + names[i]):
                shutil.copy("data/" + names[i], args.out + "/" + names[i])
        print("Saved " + str(len(docs)) + " documents to " + args.out + "/docs.json")


if __name__ == "__main__":
    main()

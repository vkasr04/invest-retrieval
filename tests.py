from pipeline import tokenize, find_tickers, find_themes, sentiment_score, rrf, build_index, load_json
from fetch import parse_rss, parse_sec

tickers = load_json("data/tickers.json")
themes = load_json("data/themes.json")

assert tokenize("Export rules") == ["export", "rule"]
assert find_tickers("Advanced Micro Devices reported growth", tickers) == ["AMD"]
assert "Export controls" in find_themes("new export controls and licensing rules", themes)
assert sentiment_score("record growth") > 0
assert sentiment_score("weaker demand and decline") < 0
assert sentiment_score("demand is not strong") < 0
assert sentiment_score("Fed raises interest rates again") < 0
assert sentiment_score("Micron shares jump after report") > 0

order = rrf([[0, 1, 2], [1, 0, 3]], [1.0, 1.0])
assert order[0] in [0, 1]
assert order[-1] in [2, 3]

index = build_index("data")
ids = []
results = index.search("AMD guidance", k=5)
for i in range(len(results)):
    ids.append(results[i]["id"])
assert "e02" in ids

results = index.search("data center", k=5, ticker="NVDA")
for i in range(len(results)):
    assert "NVDA" in results[i]["tickers"]

results = index.search("chef restaurant", k=5)
for i in range(len(results)):
    assert results[i]["id"] != "n16"

groups = index.digest(days=7, by="theme")
assert len(groups) > 0

print("All tests passed.")


SAMPLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Sample feed</title>
<item><title>Sample: Fed keeps rates unchanged</title><link>https://example.com/a</link><description>&lt;p&gt;The Federal Reserve held interest rates &amp;amp; signaled patience.&lt;/p&gt;</description><pubDate>Wed, 09 Dec 2026 19:00:00 GMT</pubDate></item>
<item><title>Sample: Nvidia data center demand</title><link>https://example.com/b</link><description></description><pubDate>Tue, 08 Dec 2026 14:30:00 +0000</pubDate></item>
<item><title>No date item</title><link>https://example.com/c</link><description>x</description></item>
</channel></rss>"""

rss_docs = parse_rss(SAMPLE_RSS.encode(), "news", 10)
assert len(rss_docs) == 2
assert rss_docs[0]["date"] == "2026-12-09"
assert rss_docs[0]["text"] == "The Federal Reserve held interest rates & signaled patience."
assert rss_docs[1]["text"] == rss_docs[1]["title"]

SAMPLE_SEC = """{"cik": "1045810", "name": "NVIDIA CORP", "filings": {"recent": {
"form": ["8-K", "4", "10-Q", "8-K"],
"filingDate": ["2026-11-19", "2026-11-18", "2026-11-19", "2026-10-01"],
"items": ["2.02,9.01", "", "", "5.02"],
"accessionNumber": ["0001045810-26-000100", "0001045810-26-000099", "0001045810-26-000098", "0001045810-26-000090"],
"primaryDocument": ["a.htm", "b.xml", "c.htm", "d.htm"]}}}"""

sec_docs = parse_sec(SAMPLE_SEC.encode(), "NVDA", 5)
assert len(sec_docs) == 3
assert sec_docs[0]["title"] == "NVDA 8-K filing (2026-11-19)"
assert "earnings release" in sec_docs[0]["text"]
assert sec_docs[0]["url"] == "https://www.sec.gov/Archives/edgar/data/1045810/000104581026000100/a.htm"

print("Fetch parsing tests passed.")

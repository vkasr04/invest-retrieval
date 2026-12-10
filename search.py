import argparse
from pipeline import build_index

parser = argparse.ArgumentParser(description="Search investing research documents")
parser.add_argument("query")
parser.add_argument("--data", default="data")
parser.add_argument("--k", type=int, default=5)
parser.add_argument("--mode", default="rrf", choices=["bm25", "dense", "rrf", "hybrid"])
parser.add_argument("--ticker", default=None)
parser.add_argument("--theme", default=None)
parser.add_argument("--type", default=None, choices=["news", "earnings", "policy"])
parser.add_argument("--sort", default="relevance", choices=["relevance", "impact"])
args = parser.parse_args()

index = build_index(args.data)
results = index.search(args.query, k=args.k, mode=args.mode, ticker=args.ticker, theme=args.theme, doc_type=args.type, sort=args.sort)

print("Query: " + args.query + "  (mode: " + args.mode + ", sort: " + args.sort + ")")
print()
if len(results) == 0:
    print("No results.")
for i in range(len(results)):
    d = results[i]
    print(str(i + 1) + ". [" + d["type"] + "] " + d["date"] + "  " + d["title"])
    print("   tickers: " + (", ".join(d["tickers"]) or "-") + " | themes: " + (", ".join(d["themes"]) or "-") + " | sentiment: " + d["sentiment"] + " | impact: " + str(d["impact"]))

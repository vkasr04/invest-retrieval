import argparse
from pipeline import build_index

parser = argparse.ArgumentParser(description="Weekly digest grouped by theme or ticker")
parser.add_argument("--data", default="data")
parser.add_argument("--days", type=int, default=7)
parser.add_argument("--by", default="theme", choices=["theme", "ticker"])
parser.add_argument("--top", type=int, default=3)
args = parser.parse_args()

index = build_index(args.data)
groups = index.digest(days=args.days, by=args.by, top=args.top)

print("Digest: last " + str(args.days) + " days up to " + str(index.newest) + ", grouped by " + args.by)
if len(groups) == 0:
    print("No documents in this window.")
for key in sorted(groups):
    docs = groups[key]
    pos = 0
    neg = 0
    for i in range(len(docs)):
        if docs[i]["sentiment"] == "positive":
            pos = pos + 1
        if docs[i]["sentiment"] == "negative":
            neg = neg + 1
    print()
    print("== " + key + "  (" + str(pos) + " positive, " + str(neg) + " negative)")
    for i in range(len(docs)):
        d = docs[i]
        print("  - [" + d["type"] + "] " + d["date"] + "  " + d["title"] + "  (impact " + str(d["impact"]) + ", " + d["sentiment"] + ")")

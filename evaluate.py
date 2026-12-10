import argparse
import csv
from pipeline import build_index, load_json, sentiment_score, sentiment_label

parser = argparse.ArgumentParser()
parser.add_argument("--data", default="data")
parser.add_argument("--k", type=int, default=5)
parser.add_argument("--detail", action="store_true")
args = parser.parse_args()

index = build_index(args.data)
queries = load_json(args.data + "/eval_queries.json")
k = args.k

noise = 0
for i in range(len(index.docs)):
    if not index.docs[i]["relevant"]:
        noise = noise + 1
print("Docs:", len(index.docs), "| filtered as off-topic:", noise, "| queries:", len(queries))
print()

settings = [
    ("BM25", "bm25", False),
    ("BM25 + ticker expansion", "bm25", True),
    ("LSA vectors", "dense", True),
    ("RRF (equal weights)", "rrf", True),
    ("Hybrid (weighted RRF)", "hybrid", True),
]

print("Method".ljust(28) + "P@" + str(k) + "    R@" + str(k))
for s in range(len(settings)):
    name = settings[s][0]
    mode = settings[s][1]
    expand = settings[s][2]
    total_p = 0
    total_r = 0
    lines = []
    for i in range(len(queries)):
        q = queries[i]
        results = index.search(q["query"], k=k, mode=mode, expand=expand)
        hits = 0
        for j in range(len(results)):
            if results[j]["id"] in q["relevant"]:
                hits = hits + 1
        p = hits / k
        r = hits / min(len(q["relevant"]), k)
        total_p = total_p + p
        total_r = total_r + r
        lines.append("    " + q["query"].ljust(36) + "P=" + str(round(p, 2)) + "  R=" + str(round(r, 2)))
    print(name.ljust(28) + str(round(total_p / len(queries), 2)).ljust(6) + str(round(total_r / len(queries), 2)))
    if args.detail:
        for i in range(len(lines)):
            print(lines[i])


f = open(args.data + "/sentiment_labels.csv", newline="")
rows = list(csv.DictReader(f))
f.close()
print()
print("Sentiment accuracy (hand-labeled)")
for name in ["sample", "real_dev", "real_test"]:
    total = 0
    right = 0
    neutral = 0
    for i in range(len(rows)):
        if rows[i]["set"] != name:
            continue
        total = total + 1
        if sentiment_label(sentiment_score(rows[i]["text"])) == rows[i]["label"]:
            right = right + 1
        if rows[i]["label"] == "neutral":
            neutral = neutral + 1
    if total > 0:
        print("  " + name.ljust(10) + str(right) + "/" + str(total) + "  (always-neutral baseline " + str(neutral) + "/" + str(total) + ")")

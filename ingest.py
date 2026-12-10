import argparse
import csv
from pipeline import load_json, save_json

parser = argparse.ArgumentParser(description="Add documents from a CSV file (columns: date,type,title,text)")
parser.add_argument("csv_file")
parser.add_argument("--data", default="data")
args = parser.parse_args()

path = args.data + "/docs.json"
docs = load_json(path)

f = open(args.csv_file, newline="")
rows = list(csv.DictReader(f))
f.close()

count = 0
for i in range(len(rows)):
    row = rows[i]
    if "type" not in row or row["type"] not in ["news", "earnings", "policy"]:
        print("Skipping row " + str(i + 1) + ": type must be news, earnings or policy")
        continue
    if not row["title"] or not row["text"] or not row["date"]:
        print("Skipping row " + str(i + 1) + ": missing date, title or text")
        continue
    new_id = "u" + str(len(docs) + 1).zfill(3)
    docs.append({"id": new_id, "type": row["type"], "date": row["date"], "title": row["title"], "text": row["text"]})
    count = count + 1

save_json(path, docs)
print("Added " + str(count) + " documents. Total: " + str(len(docs)))

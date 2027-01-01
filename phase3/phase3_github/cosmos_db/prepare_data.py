from deltalake import DeltaTable
from collections import Counter
import json
import csv
import random

table = DeltaTable("silver_snapshot/electronics_delta")
rows = table.to_pyarrow_table(engine="datafusion").to_pylist()

assert len(rows) == 9000
assert len({r["record_id"] for r in rows}) == len(rows)

rows.sort(key=lambda r: r["record_id"])
sample = random.Random(2087731).sample(rows, 1000)

docs = [
    {
        "id": r["record_id"],
        "product_id": str(r["product_id"]),
        "category": r["category"],
        "primary_metric": float(r["primary_metric"]),
        "secondary_metric": float(r["secondary_metric"]),
        "target_label": int(r["target_label"])
    }
    for r in sample
]

with open("products.json", "w") as f:
    json.dump(docs, f, indent=2, allow_nan=False)

with open("silver_cleaned.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

print("Silver records:", len(rows))
print("Prepared documents:", len(docs))
print("Unique product IDs:", len({d["product_id"] for d in docs}))
print("Category distribution:", dict(Counter(d["category"] for d in docs)))
print("PASS: Data preparation completed")

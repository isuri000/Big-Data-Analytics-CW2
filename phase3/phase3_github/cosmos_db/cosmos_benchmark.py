import os
import json
from collections import Counter
from azure.cosmos import CosmosClient, PartitionKey

client = CosmosClient(
    os.environ["COSMOS_ENDPOINT"],
    credential=os.environ["COSMOS_KEY"]
)

database = client.create_database_if_not_exists(
    id=os.environ["COSMOS_DATABASE"]
)

container = database.create_container_if_not_exists(
    id=os.environ["COSMOS_CONTAINER"],
    partition_key=PartitionKey(path="/product_id")
)

with open("products.json") as f:
    docs = json.load(f)

print("Partition key: /product_id")
print("Uploading product documents...")

for i, doc in enumerate(docs, 1):
    container.upsert_item(doc)
    if i % 100 == 0:
        print("Upserted:", i)

print("\n=== PARTITION ANALYSIS ===")
print("Stored documents:", len(docs))
print("Unique product IDs:",
      len({d["product_id"] for d in docs}))
print("Category distribution:",
      dict(Counter(d["category"] for d in docs)))

sample = docs[0]

print("\n=== REQUEST UNIT BENCHMARK ===")

container.read_item(
    item=sample["id"],
    partition_key=sample["product_id"]
)
print("Point read:",
      container.client_connection.last_response_headers[
          "x-ms-request-charge"], "RU")

def benchmark(query, **kwargs):
    charges = []

    def capture(headers, response):
        charges.append(float(headers.get(
            "x-ms-request-charge", 0)))

    results = list(container.query_items(
        query=query,
        response_hook=capture,
        **kwargs
    ))
    return results, sum(charges)

_, ru = benchmark(
    "SELECT * FROM c WHERE c.product_id = @pid",
    parameters=[
        {"name": "@pid", "value": sample["product_id"]}
    ],
    partition_key=sample["product_id"]
)
print(f"Single-partition query: {ru:.2f} RU")

results, ru = benchmark(
    "SELECT * FROM c WHERE c.secondary_metric <= 2",
    enable_cross_partition_query=True
)
print(f"Cross-partition query: {ru:.2f} RU")
print("Low satisfaction records:", len(results))
print("PASS: Cosmos DB benchmarking completed")

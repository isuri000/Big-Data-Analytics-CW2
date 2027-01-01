from guardrails import require_safe
import os
import json
import statistics
import urllib.request
from collections import Counter
from pathlib import Path

rows = json.loads(Path("llm_input.json").read_text())

assert len(rows) == 10

evidence = {
    "category": "Smartphones",
    "record_count": len(rows),
    "brand_counts": dict(Counter(r["ProductBrand"] for r in rows)),
    "average_price_usd": round(statistics.mean(
        float(r["ProductPrice"]) for r in rows), 2),
    "average_satisfaction": round(statistics.mean(
        float(r["CustomerSatisfaction"]) for r in rows), 2),
    "positive_purchase_intent_count": sum(
        int(r["PurchaseIntent"]) for r in rows),
}

evidence["positive_purchase_intent_rate"] = (
    evidence["positive_purchase_intent_count"] / len(rows)
)

prompt = (
    "Analyze only the supplied 10 consumer electronics records. "
    "Do not invent reviews or measurements. "
    "Do not generalize beyond this sample. Return exactly three key findings: 1. Brand counts. 2. Average price and satisfaction. 3. Positive purchase intent count and rate. Purchase intent is not repurchase or recommendation. Do not infer market share, sentiment or causation. Recommend further investigation using a larger sample. "
    "Return valid JSON with exactly three keys: "
    "key_findings (list of strings), "
    "evidence_fields (copy supplied evidence exactly), "
    "recommended_action (string). "
    "Records: " + json.dumps(rows) +
    " Evidence: " + json.dumps(evidence)
)

Path("llm_prompt.txt").write_text(prompt)

require_safe(prompt, "INPUT")

request = urllib.request.Request(
    os.environ["FOUNDRY_ENDPOINT"] + "/responses",
    data=json.dumps({
        "model": os.environ["FOUNDRY_MODEL"],
        "input": prompt,
        "max_output_tokens": 2000
    }).encode(),
    headers={
        "Content-Type": "application/json",
        "api-key": os.environ["FOUNDRY_API_KEY"]
    },
    method="POST"
)

with urllib.request.urlopen(request, timeout=120) as response:
    result = json.load(response)

text = "".join(
    c["text"]
    for item in result["output"]
    for c in item.get("content", [])
    if c["type"] == "output_text"
).strip()

if text.startswith("```"):
    text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()

require_safe(text, "OUTPUT")
output = json.loads(text)

assert set(output) == {
    "key_findings", "evidence_fields", "recommended_action"
}
assert output["evidence_fields"] == evidence
assert isinstance(output["key_findings"], list)
assert len(output["key_findings"]) == 3
assert isinstance(output["recommended_action"], str)

Path("llm_output.json").write_text(json.dumps(output, indent=2))

print("Model:", result.get("model"))
print(json.dumps(output, indent=2))
print("PASS: JSON structure and source evidence validated")

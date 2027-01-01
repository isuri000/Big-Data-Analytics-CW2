import os
import json
import urllib.request

CATEGORIES = ["Hate", "SelfHarm", "Sexual", "Violence"]
THRESHOLD = 2

def analyze_text(text):
    url = (
        os.environ["SAFETY_ENDPOINT"].rstrip("/")
        + "/contentsafety/text:analyze?api-version=2024-09-01"
    )

    request = urllib.request.Request(
        url,
        data=json.dumps({
            "text": text,
            "categories": CATEGORIES,
            "outputType": "FourSeverityLevels"
        }).encode(),
        headers={
            "Content-Type": "application/json",
            "Ocp-Apim-Subscription-Key": os.environ["FOUNDRY_API_KEY"]
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        result = json.load(response)

    scores = {
        item["category"]: item["severity"]
        for item in result["categoriesAnalysis"]
    }

    if set(scores) != set(CATEGORIES):
        raise RuntimeError("Incomplete safety assessment")

    blocked = any(score >= THRESHOLD for score in scores.values())

    return {
        "scores": scores,
        "decision": "BLOCK" if blocked else "ALLOW"
    }

def require_safe(text, stage):
    result = analyze_text(text)
    print(stage, result["decision"], result["scores"])

    if result["decision"] == "BLOCK":
        raise ValueError(f"{stage}: Content blocked")

    return result

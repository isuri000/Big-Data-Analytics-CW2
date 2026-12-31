import azure.functions as func
import logging
import json
import math

app = func.FunctionApp()

@app.function_name(name="electronics_satisfaction_validator")
@app.blob_trigger(
    arg_name="blob",
    path="streamingsink/{name}",
    connection="AzureWebJobsStorage",
    source="EventGrid"
)
def validate(blob: func.InputStream):

    content = blob.read().decode("utf-8-sig")

    for line in content.splitlines():
        if not line.strip():
            continue

        try:
            row = {
                k.lower(): v
                for k, v in json.loads(line).items()
            }

            metric = float(row["avgmetricvalue"])
            volume = int(row["eventvolume"])
            latency = float(row["maxlatencyms"])

            if not math.isfinite(metric) or not -1 <= metric <= 1:
                raise ValueError("Invalid satisfaction metric")

            if volume <= 0 or latency < 0:
                raise ValueError("Invalid window statistics")

            alert = metric < 0

            result = {
                "category": row["category"],
                "window_end": row["window_end"],
                "event_volume": volume,
                "avg_metric_value": metric,
                "max_latency_ms": latency,
                "threshold": 0,
                "status": "LOW_SATISFACTION" if alert else "NORMAL",
                "blob": blob.name
            }

            if alert:
                logging.warning(
                    "ELECTRONICS_ALERT %s", json.dumps(result)
                )
            else:
                logging.info(
                    "ELECTRONICS_NORMAL %s", json.dumps(result)
                )

        except (ValueError, KeyError, TypeError) as e:
            logging.error("INVALID_WINDOW: %s", str(e))

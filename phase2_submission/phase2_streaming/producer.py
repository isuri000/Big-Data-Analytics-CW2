import asyncio
import csv
import json
import os
import random
import uuid
from datetime import datetime, timezone, timedelta
from time import perf_counter
from azure.eventhub import EventData
from azure.eventhub.aio import EventHubProducerClient

SEED = 2087731
rng = random.Random(SEED)

async def main():
    with open("electronics.csv", encoding="utf-8-sig") as f:
        rows = sorted(
            csv.DictReader(f),
            key=lambda r: int(r["ProductID"])
        )

    low = rng.sample([
        r for r in rows
        if int(r["CustomerSatisfaction"]) <= 2
    ], 100)

    high = rng.sample([
        r for r in rows
        if int(r["CustomerSatisfaction"]) >= 4
    ], 100)

    used = {r["ProductID"] for r in low + high}
    mixed = rng.sample([
        r for r in rows
        if r["ProductID"] not in used
    ], 100)

    records = low + high + mixed
    sent = failed = 0

    client = EventHubProducerClient.from_connection_string(
        conn_str=os.environ["EH_CONNECTION"],
        eventhub_name="electronics-events"
    )

    async with client:
        await client.create_batch()
        replay_start = datetime.now(timezone.utc)
        start = perf_counter()

        print("TRACK ODD: Simulated shopping events")
        print("Source records:", len(rows))
        print("Seed:", SEED)
        print("Replay start:", replay_start.isoformat())

        try:
            for second in range(30):
                await asyncio.sleep(
                    max(0, start + second - perf_counter())
                )

                batch = await client.create_batch()

                for i in range(second * 10, second * 10 + 10):
                    r = records[i]
                    satisfaction = int(r["CustomerSatisfaction"])

                    event_type = rng.choice(
                        ["view", "cart", "purchase"]
                        if int(r["PurchaseIntent"]) == 1
                        else ["view", "cart"]
                    )

                    event = {
                        "event_id": str(uuid.uuid5(
                            uuid.NAMESPACE_URL,
                            f"{replay_start.isoformat()}-{i}"
                        )),
                        "product_id": r["ProductID"],
                        "category": r["ProductCategory"],
                        "event_type": event_type,
                        "metric_value": (satisfaction - 3) / 2,
                        "latency_ms": rng.randint(50, 500),
                        "event_timestamp": (
                            replay_start + timedelta(seconds=second)
                        ).isoformat(),
                        "origin": "simulated",
                        "scenario": (
                            "low_satisfaction" if i < 100
                            else "high_satisfaction" if i < 200
                            else "mixed"
                        )
                    }

                    batch.add(EventData(json.dumps(event)))

                try:
                    await client.send_batch(batch)
                    sent += 10
                except Exception as e:
                    failed += 10
                    print("Unconfirmed batch:", type(e).__name__)

                print("Events sent:", sent)

            await asyncio.sleep(
                max(0, start + 30 - perf_counter())
            )

        finally:
            elapsed = perf_counter() - start
            print("===== PRODUCER RESULTS =====")
            print("Events sent:", sent)
            print("Unconfirmed sends:", failed)
            print("Duration:", round(elapsed, 2), "seconds")
            print("Rate:", round(sent / elapsed, 2), "events/sec")
            print("PASS" if sent == 300 and failed == 0
                  else "INCOMPLETE - REVIEW LOG")

try:
    asyncio.run(main())
except KeyboardInterrupt:
    print("Graceful shutdown")

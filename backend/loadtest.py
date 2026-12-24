"""Connect many WebSocket clients and measure how fast each ball reaches them.

1. Start the server.
2. pip install websockets
3. python loadtest.py ADMIN_EMAIL ADMIN_PASSWORD
It pauses and restarts the demo match, so only run it against a test server.
"""
import asyncio
import json
import statistics
import sys
import urllib.request
from datetime import datetime, timezone

import websockets

API = "http://localhost:8000/api"
CLIENTS = 50
SECONDS = 45


def post(path, body, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(API + path, json.dumps(body).encode(), headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


async def client(arrivals, since):
    url = f"ws://localhost:8000/ws?matchId=demo&since={since}"
    async with websockets.connect(url) as socket:
        async for raw in socket:
            message = json.loads(raw)
            if message["type"] == "ball":
                saved = datetime.fromisoformat(message["created_at"])
                delay = (datetime.now(timezone.utc) - saved).total_seconds() * 1000
                arrivals.append((message["seq"], delay))


async def main(email, password):
    token = post("/auth/login", {"email": email, "password": password})["access"]
    post("/matches/demo/simulate", {"action": "pause"}, token)
    with urllib.request.urlopen(API + "/matches", timeout=30) as response:
        since = json.load(response)["matches"][0]["last_seq"]
    lists = [[] for _ in range(CLIENTS)]
    tasks = [asyncio.create_task(client(items, since)) for items in lists]
    await asyncio.sleep(3)
    post("/matches/demo/simulate", {"action": "start"}, token)
    await asyncio.sleep(SECONDS)
    post("/matches/demo/simulate", {"action": "pause"}, token)
    await asyncio.sleep(2)
    for task in tasks:
        task.cancel()

    in_order = sum(1 for items in lists if [s for s, _ in items] == sorted({s for s, _ in items}))
    same = len({tuple(s for s, _ in items) for items in lists}) == 1
    delays = sorted(delay for items in lists for _, delay in items)
    print(f"clients={CLIENTS} balls_each={len(lists[0])} in_order_no_duplicates={in_order}/{CLIENTS} all_identical={same}")
    print(f"save-to-receive ms: median={statistics.median(delays):.0f} "
          f"p95={delays[int(len(delays) * 0.95)]:.0f} max={delays[-1]:.0f}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2]))

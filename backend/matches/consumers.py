"""The WebSocket: /ws?matchId=demo&since=0

Hub: ONE per match on each server. It reads the database once and shares what is
new with every connected fan, so 50 or 5,000 viewers cost the same database work.

Consumer: one per fan. It first replays what the fan missed, then passes on live
messages from the Hub, skipping anything already sent.

PostgreSQL is the source of truth. Redis only says "look now".
"""
import asyncio
import logging
from datetime import timedelta
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.utils import timezone

from . import ai, scoreboard, simulator
from .models import AICommentary, Match
from .realtime import group_name

log = logging.getLogger(__name__)
CHECK_EVERY_SECONDS = 0.25


def _number(value):
    try:
        return max(0, min(int(value), 2_000_000_000))
    except (TypeError, ValueError):
        return 0


def chat_messages(match, after):
    """Chat newer than `after`. With after=0, the latest 50."""
    rows = match.messages.select_related("user")
    rows = rows.filter(id__gt=after).order_by("id") if after else list(rows.order_by("-id")[:50])[::-1]
    return [{"type": "chat", **scoreboard.chat_json(m)} for m in rows]


class Hub:
    hubs = {}  # (event loop, match id) -> Hub

    def __init__(self, match_id):
        self.match_id = match_id
        self.queues = set()
        self.wake_event = asyncio.Event()
        self.ready = asyncio.Event()
        self.ai_task = None
        self.sent_ai = set()
        self.task = asyncio.create_task(self._run())

    @classmethod
    async def join(cls, match_id, queue):
        key = (asyncio.get_running_loop(), match_id)
        hub = cls.hubs.get(key)
        if hub is None:
            hub = cls.hubs[key] = cls(match_id)
        hub.queues.add(queue)
        await hub.ready.wait()
        return hub

    def leave(self, queue):
        self.queues.discard(queue)
        if not self.queues:
            self.task.cancel()
            self.hubs.pop((asyncio.get_running_loop(), self.match_id), None)

    async def _run(self):
        await database_sync_to_async(self._start)()
        self.ready.set()
        while True:
            self.wake_event.clear()
            try:
                for message in await database_sync_to_async(self._step)():
                    for queue in self.queues:
                        queue.put_nowait(message)
            except Exception:  # a short database problem must not stop the feed
                log.exception("Live feed step failed")
            # AI runs in its own task, so the score is never waiting for it.
            if self.ai_task is None or self.ai_task.done():
                self.ai_task = asyncio.create_task(
                    database_sync_to_async(ai.generate_commentary, thread_sensitive=False)(self.match_id)
                )
            try:
                await asyncio.wait_for(self.wake_event.wait(), CHECK_EVERY_SECONDS)
            except asyncio.TimeoutError:
                pass

    def _start(self):
        match = Match.objects.get(pk=self.match_id)
        last_chat = match.messages.order_by("-id").first()
        self.cursor = match.last_seq
        self.chat_cursor = last_chat.id if last_chat else 0
        self.version = match.version

    def _step(self):
        simulator.tick(self.match_id)
        match = Match.objects.get(pk=self.match_id)
        if match.version == self.version:
            return []
        messages = scoreboard.balls_since(match, self.cursor)
        if messages:
            self.cursor = messages[-1]["seq"]

        # AI sentences that arrived after their ball was already sent.
        recent = AICommentary.objects.filter(
            ball__match=match, status="done",
            updated_at__gte=timezone.now() - timedelta(seconds=30),
        ).select_related("ball")
        for item in recent:
            if item.pk not in self.sent_ai:
                self.sent_ai.add(item.pk)
                messages.append({"type": "commentary", "seq": item.ball.seq, "commentary": item.text})

        # "> 0" would mean "latest 50", so ask from at least 0 and filter.
        chats = [c for c in chat_messages(match, self.chat_cursor) if c["id"] > self.chat_cursor]
        if chats:
            self.chat_cursor = chats[-1]["id"]
        messages += chats
        messages.append({"type": "score", "match": scoreboard.match_snapshot(match)})
        self.version = match.version
        return messages


class MatchConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        query = parse_qs(self.scope["query_string"].decode())
        self.match_id = query.get("matchId", ["demo"])[0]
        self.cursor = _number(query.get("since", [0])[0])
        self.chat_cursor = 0
        self.hub = None
        self.sender = None
        self.queue = asyncio.Queue()

        if not self.match_id.replace("-", "").replace("_", "").isalnum() or not await self._exists():
            await self.close(code=4404)
            return
        await self.accept()
        await self.channel_layer.group_add(group_name(self.match_id), self.channel_name)
        # Join FIRST, then replay: nothing can fall in the gap between the two.
        self.hub = await Hub.join(self.match_id, self.queue)
        self.sender = asyncio.create_task(self._send_all())

    async def disconnect(self, code):
        if self.sender:
            self.sender.cancel()
        if self.hub:
            self.hub.leave(self.queue)
            await self.channel_layer.group_discard(group_name(self.match_id), self.channel_name)

    async def receive_json(self, content, **kwargs):
        pass  # clients only listen; they send data through the REST API

    async def wake(self, event):
        if self.hub:
            self.hub.wake_event.set()

    async def _send_all(self):
        for message in await database_sync_to_async(self._replay)():
            await self._deliver(message)
        await self.send_json({"type": "replay_complete", "seq": self.cursor})
        while True:
            await self._deliver(await self.queue.get())

    async def _deliver(self, message):
        """Send a message unless this fan already has it."""
        if message["type"] == "ball":
            if message["seq"] <= self.cursor:
                return
            self.cursor = message["seq"]
        elif message["type"] == "chat":
            if message["id"] <= self.chat_cursor:
                return
            self.chat_cursor = message["id"]
        await self.send_json(message)

    @database_sync_to_async
    def _exists(self):
        return Match.objects.filter(pk=self.match_id).exists()

    def _replay(self):
        match = Match.objects.get(pk=self.match_id)
        return (
            scoreboard.balls_since(match, self.cursor)
            + chat_messages(match, 0)
            + [{"type": "score", "match": scoreboard.match_snapshot(match)}]
        )

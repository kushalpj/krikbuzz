"""Automated tests. Run with: python manage.py test"""
import asyncio
from unittest.mock import patch

from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.test import TestCase, TransactionTestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import CustomUser
from config.asgi import application

from . import ai, cricket, scoreboard, simulator
from .models import Ball, ChatMessage, Match, Prediction

ORIGIN = [(b"origin", b"http://localhost:5173")]


def make_match():
    return Match.objects.update_or_create(
        id="demo",
        defaults={"title": "Test", "team_a": "Bengaluru Blazers", "team_b": "Mumbai Mariners",
                  "status": "scheduled", "overs_limit": 2},
    )[0]


def bowl(*outcomes):
    for outcome in outcomes:
        simulator.tick("demo", outcome=outcome, force=True)


@override_settings(GEMINI_API_KEY="")
class Base(TestCase):
    def setUp(self):
        cache.clear()
        self.match = make_match()
        self.fan = CustomUser.objects.create_user("fan@x.com", "password123", "Fan One")
        self.admin = CustomUser.objects.create_superuser("boss@x.com", "password123", "Boss")
        self.api = APIClient()

    def login(self, user):
        self.api.force_authenticate(user)


class AuthTests(Base):
    def test_signup_login_logout(self):
        body = {"email": "new@x.com", "password": "password123", "name": "New", "role": "admin"}
        response = self.api.post("/api/auth/signup", body, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["user"]["role"], "fan")  # cannot choose admin
        self.assertNotEqual(CustomUser.objects.get(email="new@x.com").password, "password123")
        login = self.api.post("/api/auth/login", body, format="json")
        self.assertEqual(login.status_code, 200)
        token = {"refresh": login.data["refresh"]}
        self.assertEqual(self.api.post("/api/auth/logout", token, format="json").status_code, 204)
        self.assertEqual(self.api.post("/api/auth/refresh", token, format="json").status_code, 401)

    def test_bad_login_and_duplicate_email(self):
        self.assertEqual(
            self.api.post("/api/auth/login", {"email": "fan@x.com", "password": "nope12345"}, format="json").status_code, 401)
        self.assertEqual(
            self.api.post("/api/auth/signup", {"email": "FAN@x.com", "password": "password123", "name": "Two"}, format="json").status_code, 400)

    def test_only_admin_can_simulate(self):
        url = "/api/matches/demo/simulate"
        self.assertEqual(self.api.post(url).status_code, 401)
        self.login(self.fan)
        self.assertEqual(self.api.post(url).status_code, 403)
        self.login(self.admin)
        self.assertEqual(self.api.post(url, {"action": "start"}, format="json").status_code, 200)


class SimulatorTests(Base):
    def setUp(self):
        super().setUp()
        simulator.control("demo", "start")

    def test_score_and_legal_balls(self):
        bowl("4", "wide", "1", "wicket", "noball", "dot")
        summary = scoreboard.innings_summary(self.match.innings.get(number=1))
        expected = sum(b.total for b in Ball.objects.all())
        self.assertEqual(summary["runs"], expected)
        self.assertEqual(summary["wickets"], 1)
        self.assertEqual(summary["overs"], "0.4")  # wide and no-ball do not count

    def test_sequence_is_increasing_and_unique(self):
        bowl(*["dot"] * 8)
        self.assertEqual(list(Ball.objects.values_list("seq", flat=True)), list(range(1, 9)))
        ball = Ball.objects.first()
        ball.pk = None
        with self.assertRaises(IntegrityError), transaction.atomic():
            ball.save()

    def test_no_second_ball_before_interval(self):
        self.assertIsNotNone(simulator.tick("demo"))
        self.assertIsNone(simulator.tick("demo"))

    def test_innings_change_and_completion(self):
        bowl(*["1"] * 12)
        self.assertTrue(self.match.innings.get(number=1).completed)
        bowl(*["6"] * 3)
        self.match.refresh_from_db()
        self.assertEqual(self.match.status, "completed")
        self.assertEqual(self.match.result, "Mumbai Mariners won by 10 wickets")
        bowl("1")  # the demo loops: a new game begins
        self.match.refresh_from_db()
        self.assertEqual((self.match.status, self.match.generation), ("live", 2))
        self.assertEqual(scoreboard.match_snapshot(self.match)["innings"][0]["runs"], 1)
        self.assertEqual(Ball.objects.count(), 16)  # history is kept

    def test_pause_and_start_after_a_game_ends(self):
        bowl(*["1"] * 12, *["6"] * 3)
        simulator.control("demo", "pause")
        simulator.control("demo", "start")
        bowl("1")
        self.match.refresh_from_db()
        self.assertEqual((self.match.status, self.match.generation), ("live", 2))

    def test_reset_keeps_sequence_monotonic(self):
        bowl("1", "1")
        simulator.control("demo", "reset")
        simulator.control("demo", "start")
        bowl("1")
        self.assertEqual(Ball.objects.last().seq, 3)

    def test_balls_api(self):
        bowl("1", "2", "3")
        with patch("matches.simulator.tick"):
            data = self.api.get("/api/matches/demo/balls?since=1").data
        self.assertEqual([b["seq"] for b in data["balls"]], [2, 3])
        self.assertEqual(self.api.get("/api/matches/demo/balls?since=abc").status_code, 400)


class PredictionTests(Base):
    def predict(self, over, bucket, innings=1):
        return self.api.post("/api/matches/demo/predictions",
                             {"innings": innings, "over": over, "bucket": bucket}, format="json")

    def test_points(self):
        self.assertEqual(cricket.points_for("6-10", 8), 10)
        self.assertEqual(cricket.points_for("0-5", 8), 3)
        self.assertEqual(cricket.points_for("0-5", 14), 0)

    def test_submit_lock_score_leaderboard(self):
        self.login(self.fan)
        self.assertEqual(self.predict(1, "6-10").status_code, 201)
        self.assertEqual(self.predict(1, "11+").status_code, 409)  # only one per over
        simulator.control("demo", "start")
        bowl("1")
        self.login(self.admin)
        self.assertEqual(self.predict(1, "11+").status_code, 409)  # locked
        self.assertEqual(self.predict(2, "0-5").status_code, 201)
        bowl(*["1"] * 5)  # over 1 = 6 runs
        self.assertEqual(Prediction.objects.get(user=self.fan).points, 10)
        board = self.api.get("/api/matches/demo/leaderboard").data["leaderboard"]
        self.assertEqual((board[0]["name"], board[0]["points"], board[0]["correct"]), ("Fan One", 10, 1))


class ChatAndAITests(Base):
    def say(self, text):
        return self.api.post("/api/matches/demo/chat", {"text": text}, format="json")

    def test_rate_limit(self):
        self.login(self.fan)
        self.assertEqual([self.say(f"go {i}").status_code for i in range(6)], [201] * 5 + [429])

    def test_abuse_rejected_and_not_saved(self):
        self.login(self.fan)
        self.assertEqual(self.say("you idiot").status_code, 422)
        self.assertEqual(self.say("   ").status_code, 400)
        self.assertEqual(ChatMessage.objects.count(), 0)

    def test_gemini_moderation(self):
        with patch("matches.ai.ask_gemini", return_value="BLOCK"):
            self.assertTrue(ai.is_abusive("something nasty"))

    def test_answers_come_from_database(self):
        self.assertEqual(ai.answer_question(self.match, "What is the score?"), ai.UNAVAILABLE)
        simulator.control("demo", "start")
        bowl("4", "6", "wicket")
        self.assertIn("10/1", ai.answer_question(self.match, "What is the current score?"))
        self.assertIn("10 from", ai.answer_question(self.match, "Who scored the most runs?"))

    def test_invented_numbers_are_blocked(self):
        simulator.control("demo", "start")
        bowl("4")
        with patch("matches.ai.ask_gemini", return_value="He has made 987 runs."):
            self.assertEqual(ai.answer_question(self.match, "Tell me about the captain"), ai.UNAVAILABLE)

    def test_unsafe_commentary_rejected(self):
        simulator.control("demo", "start")
        bowl("1")
        ball = Ball.objects.get()
        self.assertFalse(ai.commentary_is_safe("He is bowled out!", ball))
        self.assertTrue(ai.commentary_is_safe("A quick single taken.", ball))

    def test_match_continues_when_gemini_fails(self):
        simulator.control("demo", "start")
        with override_settings(GEMINI_API_KEY="x"), patch("urllib.request.urlopen", side_effect=OSError):
            bowl("4")
            ai.generate_commentary("demo")
            bowl("1")
        self.assertEqual(Ball.objects.count(), 2)


class ContractTests(Base):
    def test_signup_and_login_return_token_that_works(self):
        body = {"email": "c@x.com", "password": "password123", "name": "Contract"}
        for path in ("signup", "login"):
            data = self.api.post(f"/api/auth/{path}", body, format="json").data
            self.assertEqual(data["user"]["email"], "c@x.com")
            client = APIClient()
            client.credentials(HTTP_AUTHORIZATION=f"Bearer {data['token']}")
            self.assertEqual(client.get("/api/auth/me").status_code, 200)

    def test_summary_has_three_highlights(self):
        simulator.control("demo", "start")
        bowl(*["1"] * 12)
        summary = self.api.get("/api/matches/demo/summary").data["summaries"][0]
        self.assertEqual(len(summary["highlights"]), 3)
        self.assertIn("12/0", summary["summary"])

    def test_refuses_what_data_cannot_answer(self):
        simulator.control("demo", "start")
        bowl("4")
        for question in ("What was the score in 2019?", "Who will win the match score?"):
            self.assertEqual(ai.answer_question(self.match, question), ai.UNAVAILABLE)


@override_settings(GEMINI_API_KEY="", SIM_INTERVAL_SECONDS=999)
class WebSocketTests(TransactionTestCase):
    def setUp(self):
        make_match()
        simulator.control("demo", "start")
        bowl("1", "2", "3", "4")

    async def read_until(self, socket, kind):
        seen = []
        while True:
            message = await socket.receive_json_from(timeout=5)
            seen.append(message)
            if message["type"] == kind:
                return seen

    async def test_replay_then_live_without_duplicates(self):
        socket = WebsocketCommunicator(application, "/ws?matchId=demo&since=2", headers=ORIGIN)
        connected, _ = await socket.connect()
        self.assertTrue(connected)
        replay = await self.read_until(socket, "replay_complete")
        self.assertEqual([m["seq"] for m in replay if m["type"] == "ball"], [3, 4])
        await sync_to_async(bowl)("6")
        live = await self.read_until(socket, "score")
        self.assertEqual([m["seq"] for m in live if m["type"] == "ball"], [5])
        await socket.disconnect()

    async def test_unknown_match_refused_and_no_origin_allowed(self):
        connected, _ = await WebsocketCommunicator(application, "/ws?matchId=nope").connect()
        self.assertFalse(connected)
        socket = WebsocketCommunicator(application, "/ws?matchId=demo")
        connected, _ = await socket.connect()
        self.assertTrue(connected)
        await socket.disconnect()

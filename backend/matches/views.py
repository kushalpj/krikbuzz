"""The REST API for matches."""
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import Throttled
from rest_framework.permissions import AllowAny, BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import CustomUser

from . import ai, scoreboard, simulator
from .models import ChatMessage, Match, Prediction, RateHit
from .realtime import bump_version, wake_clients


class IsAdminRole(BasePermission):
    """Checked on the server. Hiding a button in React is not security."""

    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and request.user.role == CustomUser.ADMIN)


def get_match(match_id):
    try:
        return Match.objects.get(pk=match_id)
    except Match.DoesNotExist:
        from django.http import Http404

        raise Http404("Match not found")


def limit_rate(user, scope, limit, seconds):
    """Allow `limit` actions per `seconds`. Works across many servers."""
    with transaction.atomic():
        CustomUser.objects.select_for_update().get(pk=user.pk)  # one check at a time per user
        since = timezone.now() - timedelta(seconds=seconds)
        RateHit.objects.filter(user=user, scope=scope, created_at__lt=since).delete()
        if RateHit.objects.filter(user=user, scope=scope).count() >= limit:
            raise Throttled(wait=seconds, detail=f"Slow down: {limit} per {seconds} seconds.")
        RateHit.objects.create(user=user, scope=scope)


class PublicRead(APIView):
    """Anyone may watch. No login needed."""

    permission_classes = [AllowAny]
    authentication_classes = []


class MatchList(PublicRead):
    def get(self, request):
        return Response({"matches": [scoreboard.match_snapshot(m) for m in Match.objects.all()]})


class MatchDetail(PublicRead):
    def get(self, request, match_id):
        match = get_match(match_id)
        data = scoreboard.match_snapshot(match)
        data["scorecard"] = [
            {
                "number": i.number,
                "batting_team": i.batting_team,
                "batting": scoreboard.batting_card(i),
                "bowling": scoreboard.bowling_card(i),
            }
            for i in scoreboard.current_innings_list(match)
        ]
        return Response(data)


class Balls(PublicRead):
    def get(self, request, match_id):
        try:
            since = int(request.query_params.get("since", 0))
            if not 0 <= since <= 2_000_000_000:
                raise ValueError
        except ValueError:
            return Response({"detail": "since must be a whole number, 0 or more."}, status=400)
        get_match(match_id)
        simulator.tick(match_id)  # keeps the match moving if WebSockets are not used
        return Response({"balls": scoreboard.balls_since(get_match(match_id), since)})


class PredictionSerializer(serializers.Serializer):
    innings = serializers.IntegerField(min_value=1, max_value=2)
    over = serializers.IntegerField(min_value=1, max_value=50)
    bucket = serializers.ChoiceField(choices=["0-5", "6-10", "11+"])


class Predictions(APIView):
    def get(self, request, match_id):
        rows = Prediction.objects.filter(match=get_match(match_id), user=request.user).order_by(
            "-game", "-innings_number", "-over_number"
        )[:30]
        return Response(
            {
                "predictions": [
                    {"game": p.game, "innings": p.innings_number, "over": p.over_number, "bucket": p.bucket, "points": p.points}
                    for p in rows
                ]
            }
        )

    def post(self, request, match_id):
        form = PredictionSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        get_match(match_id)
        try:
            with transaction.atomic():
                # Same lock as the simulator: an over cannot start while we check.
                match = Match.objects.select_for_update().get(pk=match_id)
                game, innings, over = scoreboard.open_prediction_over(match)
                if (data["innings"], data["over"]) != (innings, over):
                    return Response({"detail": "Predictions for this over are not open."}, status=409)
                Prediction.objects.create(
                    user=request.user, match=match, game=game, innings_number=data["innings"],
                    over_number=data["over"], bucket=data["bucket"],
                )
        except IntegrityError:
            return Response({"detail": "You already predicted this over."}, status=409)
        return Response(data, status=201)


class Leaderboard(PublicRead):
    def get(self, request, match_id):
        rows = (
            Prediction.objects.filter(match=get_match(match_id), points__isnull=False)
            .values("user_id", "user__name")
            .annotate(total=Sum("points"), correct=Count("id", filter=Q(points=10)))
            .order_by("-total", "-correct", "user__name")[:100]
        )
        board, previous, rank = [], None, 0
        for position, row in enumerate(rows, start=1):
            key = (row["total"], row["correct"])
            if key != previous:  # equal scores share a rank
                rank, previous = position, key
            board.append(
                {"rank": rank, "user_id": row["user_id"], "name": row["user__name"],
                 "points": row["total"], "correct": row["correct"]}
            )
        return Response({"leaderboard": board})


class ChatSerializer(serializers.Serializer):
    text = serializers.CharField(min_length=1, max_length=300)


class Chat(APIView):
    def get_permissions(self):
        return [AllowAny()] if self.request.method == "GET" else super().get_permissions()

    def get(self, request, match_id):
        rows = list(get_match(match_id).messages.select_related("user").order_by("-id")[:50])[::-1]
        return Response({"messages": [scoreboard.chat_json(m) for m in rows]})

    def post(self, request, match_id):
        get_match(match_id)
        form = ChatSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        text = form.validated_data["text"]
        limit_rate(request.user, "chat", 5, 10)
        if ai.is_abusive(text):
            return Response({"detail": "Message rejected: please keep the chat friendly."}, status=422)
        with transaction.atomic():
            match = Match.objects.select_for_update().get(pk=match_id)  # keeps ids in order
            message = ChatMessage.objects.create(user=request.user, match=match, text=text)
            bump_version(match_id)
        wake_clients(match_id)
        return Response(scoreboard.chat_json(message), status=201)


class AskSerializer(serializers.Serializer):
    question = serializers.CharField(min_length=3, max_length=300)


class Ask(APIView):
    def post(self, request, match_id):
        match = get_match(match_id)
        form = AskSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        limit_rate(request.user, "ask", 10, 60)
        return Response({"answer": ai.answer_question(match, form.validated_data["question"])})


class Summary(PublicRead):
    """AI summary and 3 highlights for the last two finished innings."""

    def get(self, request, match_id):
        finished = get_match(match_id).innings.filter(completed=True).order_by("-game", "-number")[:2]
        return Response({"summaries": [ai.innings_summary(i) for i in finished]})


class SimulateSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["start", "pause", "reset", "step"], default="start")


class Simulate(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, match_id):
        get_match(match_id)
        form = SimulateSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        try:
            simulator.control(match_id, form.validated_data["action"])
        except ValueError as error:
            return Response({"detail": str(error)}, status=409)
        return Response(scoreboard.match_snapshot(get_match(match_id)))

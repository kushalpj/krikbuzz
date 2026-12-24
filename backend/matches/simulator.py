"""The match simulator.

There is no endless loop here. Anyone who is watching calls tick(). tick() bowls
ONE ball, and only if enough time has passed. A database row lock means only one
caller can bowl at a time, so balls are never duplicated.
"""
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import Sum, F
from django.utils import timezone

from . import cricket, scoreboard
from .models import Ball, Innings, Match, Prediction
from .realtime import bump_version, wake_clients


KEEP_GAMES = 20  # older games are removed so the database stays small


def _is_due(match):
    if match.status not in (Match.LIVE, Match.COMPLETED):
        return False
    if match.last_ball_at is None:
        return True
    return timezone.now() - match.last_ball_at >= timedelta(seconds=settings.SIM_INTERVAL_SECONDS)


def tick(match_id, outcome=None, force=False):
    """Bowl one ball if it is due. Returns the new Ball, or None."""
    quick = Match.objects.filter(pk=match_id).first()  # cheap check without a lock
    if quick is None or (not force and not _is_due(quick)):
        return None

    with transaction.atomic():
        # skip_locked: if another server is already bowling, do nothing.
        match = Match.objects.select_for_update(skip_locked=True).filter(pk=match_id).first()
        if match is None or match.status not in (Match.LIVE, Match.COMPLETED):
            return None
        if not force and not _is_due(match):
            return None
        if _game_over(match):
            _new_game(match)  # the demo never ends: the next game begins
        ball = _bowl(match, outcome or cricket.random_outcome())

    wake_clients(match_id)
    return ball


def _game_over(match):
    """True once the second innings has finished, even if the match was then paused."""
    return scoreboard.current_innings_list(match).filter(number=2, completed=True).exists()


def _new_game(match):
    # Guesses for overs that were never played are removed.
    match.predictions.filter(game=match.generation, points__isnull=True).delete()
    match.generation += 1
    match.status = Match.LIVE
    match.innings.filter(game__lte=match.generation - KEEP_GAMES).delete()


def _current_innings(match):
    innings = scoreboard.current_innings_list(match).last()
    if innings is None:
        return Innings.objects.create(
            match=match, game=match.generation, number=1,
            batting_team=match.team_a, bowling_team=match.team_b,
        )
    if innings.completed:
        return Innings.objects.create(
            match=match, game=match.generation, number=2,
            batting_team=match.team_b, bowling_team=match.team_a,
        )
    return innings


def _bowl(match, outcome):
    innings = _current_innings(match)
    before = scoreboard.innings_summary(innings)
    over_number = before["legal_balls"] // 6 + 1

    data = cricket.describe(outcome)
    batter = cricket.PLAYERS[innings.batting_team][innings.striker - 1]
    # Five bowlers from the bottom of the list take turns, one over each.
    bowler = cricket.PLAYERS[innings.bowling_team][6 + (over_number - 1) % 5]
    legal_in_over = before["legal_balls"] % 6 + (1 if data["is_legal"] else 0)

    match.last_seq += 1
    ball = Ball.objects.create(
        match=match,
        innings=innings,
        seq=match.last_seq,
        over_number=over_number,
        ball_in_over=legal_in_over,
        batter=batter,
        bowler=bowler,
        commentary=cricket.commentary_for(data, batter, bowler),
        **data,
    )

    wickets = before["wickets"] + (1 if ball.is_wicket else 0)
    runs = before["runs"] + ball.total
    legal = before["legal_balls"] + (1 if ball.is_legal else 0)

    # Who faces next?
    if ball.is_wicket:
        innings.striker = min(wickets + 2, 11)
    elif cricket.runs_ran(data) % 2 == 1:
        innings.striker, innings.non_striker = innings.non_striker, innings.striker
    over_done = ball.is_legal and legal % 6 == 0
    if over_done:
        innings.striker, innings.non_striker = innings.non_striker, innings.striker

    first = scoreboard.current_innings_list(match).first()
    chased = False
    if innings.number == 2:
        first_runs = scoreboard.innings_summary(first)["runs"]
        chased = runs > first_runs

    innings.completed = wickets >= 10 or legal >= match.overs_limit * 6 or chased
    innings.save()

    if over_done or innings.completed:
        score_over(match, innings, over_number)

    if innings.completed and innings.number == 2:
        match.status = Match.COMPLETED
        if chased:
            match.result = f"{innings.batting_team} won by {10 - wickets} wickets"
        elif runs == first_runs:
            match.result = "Match tied"
        else:
            match.result = f"{innings.bowling_team} won by {first_runs - runs} runs"

    match.last_ball_at = timezone.now()
    match.version += 1
    match.save()
    return ball


def score_over(match, innings, over_number):
    """Give points to everyone who predicted this over."""
    runs = innings.balls.filter(over_number=over_number).aggregate(
        total=Sum(F("runs_bat") + F("extras"), default=0)
    )["total"]
    waiting = list(
        Prediction.objects.filter(
            match=match, game=innings.game, innings_number=innings.number,
            over_number=over_number, points__isnull=True
        )
    )
    for prediction in waiting:
        prediction.points = cricket.points_for(prediction.bucket, runs)
    Prediction.objects.bulk_update(waiting, ["points"])


def control(match_id, action):
    """Admin actions: start, pause, reset, step."""
    with transaction.atomic():
        match = Match.objects.select_for_update().get(pk=match_id)
        if action == "start":
            if _game_over(match):
                _new_game(match)
            match.status = Match.LIVE
        elif action == "pause":
            if match.status not in (Match.LIVE, Match.COMPLETED):
                raise ValueError("The match is not live.")
            match.status = Match.PAUSED
        elif action == "reset":  # abandon this game and begin a new one
            _new_game(match)
            match.result = ""
            match.last_ball_at = None
        match.save()
        bump_version(match_id)
    wake_clients(match_id)

    if action == "step":
        match = Match.objects.get(pk=match_id)
        if match.status != Match.LIVE:
            raise ValueError("Start the match before bowling a ball.")
        tick(match_id, force=True)

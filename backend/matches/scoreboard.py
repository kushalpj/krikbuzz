"""Builds the scoreboard from stored balls, and turns rows into JSON."""
from django.db.models import Count, F, Q, Sum

from .cricket import overs_text


def innings_summary(innings):
    totals = innings.balls.aggregate(
        runs=Sum(F("runs_bat") + F("extras"), default=0),
        wickets=Count("id", filter=Q(is_wicket=True)),
        legal=Count("id", filter=Q(is_legal=True)),
    )
    legal = totals["legal"]
    return {
        "number": innings.number,
        "batting_team": innings.batting_team,
        "bowling_team": innings.bowling_team,
        "runs": totals["runs"],
        "wickets": totals["wickets"],
        "legal_balls": legal,
        "overs": overs_text(legal),
        "run_rate": round(totals["runs"] * 6 / legal, 2) if legal else 0.0,
        "completed": innings.completed,
    }


def batting_card(innings):
    rows = (
        innings.balls.values("batter")
        .annotate(
            runs=Sum("runs_bat"),
            balls=Count("id", filter=~Q(kind="wide")),
            fours=Count("id", filter=Q(runs_bat=4)),
            sixes=Count("id", filter=Q(runs_bat=6)),
            outs=Count("id", filter=Q(is_wicket=True)),
        )
        .order_by("-runs", "batter")
    )
    return [{**row, "outs": row["outs"] > 0} for row in rows]


def bowling_card(innings):
    rows = (
        innings.balls.values("bowler")
        .annotate(
            legal=Count("id", filter=Q(is_legal=True)),
            # Byes and leg-byes do not count against the bowler.
            runs=Sum("runs_bat", default=0)
            + Sum("extras", filter=Q(kind__in=["wide", "noball"]), default=0),
            wickets=Count("id", filter=Q(is_wicket=True)),
        )
        .order_by("-wickets", "runs")
    )
    return [{**row, "overs": overs_text(row["legal"])} for row in rows]


def current_innings_list(match):
    return match.innings.filter(game=match.generation).order_by("number")


def open_prediction_over(match):
    """The next over that has not started. Returns (game, innings, over)."""
    game = match.generation
    if match.status == match.COMPLETED:
        return (game + 1, 1, 1)
    innings = current_innings_list(match).last()
    if innings is None:
        return (game, 1, 1)
    if innings.completed:
        return (game, 2, 1) if innings.number == 1 else (game + 1, 1, 1)
    last = innings.balls.order_by("-seq").first()
    next_over = (last.over_number if last else 0) + 1
    if next_over > match.overs_limit:
        return (game, 2, 1) if innings.number == 1 else (game + 1, 1, 1)
    return (game, innings.number, next_over)


def match_snapshot(match):
    """Everything the dashboard needs about the current state."""
    summaries = [innings_summary(i) for i in current_innings_list(match)]
    target = summaries[0]["runs"] + 1 if len(summaries) == 2 else None
    open_over = open_prediction_over(match)
    return {
        "id": match.id,
        "title": match.title,
        "team_a": match.team_a,
        "team_b": match.team_b,
        "status": match.status,
        "overs_limit": match.overs_limit,
        "result": match.result,
        "last_seq": match.last_seq,
        "generation": match.generation,
        "innings": summaries,
        "target": target,
        "open_prediction": {"game": open_over[0], "innings": open_over[1], "over": open_over[2]},
    }


def ball_json(ball):
    ai = getattr(ball, "ai", None)
    return {
        "type": "ball",
        "seq": ball.seq,
        "game": ball.innings.game,
        "created_at": ball.created_at.isoformat(),
        "innings": ball.innings.number,
        "over": ball.over_number,
        "ball": ball.ball_in_over,
        "kind": ball.kind,
        "runs": ball.total,
        "runs_bat": ball.runs_bat,
        "extras": ball.extras,
        "wicket": ball.is_wicket,
        "legal": ball.is_legal,
        "batter": ball.batter,
        "bowler": ball.bowler,
        "commentary": ai.text if ai and ai.status == "done" else ball.commentary,
    }


def chat_json(message):
    return {
        "id": message.id,
        "name": message.user.name,
        "text": message.text,
        "created_at": message.created_at.isoformat(),
    }


def balls_since(match, seq):
    """Every stored ball after seq, oldest first."""
    rows = match.balls.filter(seq__gt=seq).select_related("innings", "ai").order_by("seq")
    return [ball_json(b) for b in rows]

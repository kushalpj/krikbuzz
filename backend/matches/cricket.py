"""Cricket rules with no database code, so they are easy to read and test."""
import random

PLAYERS = {
    "Bengaluru Blazers": [
        "A. Rao", "V. Shetty", "K. Iyer", "R. Gowda", "S. Menon", "D. Kumar",
        "M. Bhat", "N. Hegde", "P. Nair", "T. Joseph", "H. Reddy",
    ],
    "Mumbai Mariners": [
        "J. Desai", "R. Patil", "S. Kulkarni", "A. Khan", "M. Fernandes", "V. Joshi",
        "K. Shah", "P. Mehta", "I. Qureshi", "D. Sawant", "G. Naik",
    ],
}

# (outcome, how often it happens out of 100)
OUTCOMES = [
    ("dot", 32), ("1", 27), ("2", 8), ("3", 1), ("4", 11), ("6", 6),
    ("wicket", 5), ("wide", 5), ("noball", 2), ("bye", 1), ("legbye", 2),
]


def random_outcome(rng=random):
    names, weights = zip(*OUTCOMES)
    return rng.choices(names, weights=weights)[0]


def describe(outcome, rng=random):
    """Turn an outcome name into the numbers we store."""
    ball = {"kind": "run", "runs_bat": 0, "extras": 0, "is_wicket": False, "is_legal": True}
    if outcome in ("1", "2", "3", "4", "6"):
        ball["runs_bat"] = int(outcome)
    elif outcome == "wicket":
        ball.update(kind="wicket", is_wicket=True)
    elif outcome == "wide":
        ball.update(kind="wide", extras=1, is_legal=False)
    elif outcome == "noball":
        ball.update(kind="noball", extras=1, is_legal=False, runs_bat=rng.choice([0, 0, 1, 4]))
    elif outcome in ("bye", "legbye"):
        ball.update(kind=outcome, extras=rng.choice([1, 1, 2, 4]))
    return ball


def runs_ran(ball):
    """Runs the batters physically ran. An odd number swaps the strike."""
    if ball["kind"] in ("wide", "noball"):
        return ball["runs_bat"]  # the 1 penalty run is not run
    return ball["runs_bat"] + ball["extras"]


def commentary_for(ball, batter, bowler):
    """An instant, factual sentence. Used until (or unless) Gemini writes one."""
    who = f"{bowler} to {batter}"
    if ball["is_wicket"]:
        return f"OUT! {who}, {batter} has to go."
    if ball["kind"] == "wide":
        return f"{who}, wide ball, 1 extra run."
    if ball["kind"] == "noball":
        return f"{who}, no-ball, {ball['runs_bat']} off the bat plus 1 extra."
    if ball["kind"] in ("bye", "legbye"):
        label = "bye" if ball["kind"] == "bye" else "leg-bye"
        return f"{who}, {ball['extras']} {label} run(s)."
    runs = ball["runs_bat"]
    if runs == 4:
        return f"FOUR! {who}, it races to the boundary."
    if runs == 6:
        return f"SIX! {who}, all the way over the rope."
    if runs == 0:
        return f"{who}, no run."
    return f"{who}, {runs} run{'s' if runs > 1 else ''}."


def bucket_for(runs):
    if runs <= 5:
        return "0-5"
    return "6-10" if runs <= 10 else "11+"


def points_for(guess, runs):
    """10 for exact, 3 for the next-door bucket, otherwise 0."""
    order = ["0-5", "6-10", "11+"]
    distance = abs(order.index(guess) - order.index(bucket_for(runs)))
    return {0: 10, 1: 3}.get(distance, 0)


def overs_text(legal_balls):
    """17 legal balls is written as 2.5 overs."""
    return f"{legal_balls // 6}.{legal_balls % 6}"

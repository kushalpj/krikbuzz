"""Database tables for the cricket match."""
from django.conf import settings
from django.db import models


class Match(models.Model):
    """One cricket match. Its id is a short word such as "demo"."""

    SCHEDULED, LIVE, PAUSED, COMPLETED = "scheduled", "live", "paused", "completed"
    STATUSES = [(s, s.title()) for s in (SCHEDULED, LIVE, PAUSED, COMPLETED)]

    id = models.SlugField(primary_key=True, max_length=30)
    title = models.CharField(max_length=100)
    team_a = models.CharField(max_length=50)
    team_b = models.CharField(max_length=50)
    status = models.CharField(max_length=10, choices=STATUSES, default=SCHEDULED)
    overs_limit = models.PositiveSmallIntegerField(default=10)
    result = models.CharField(max_length=120, blank=True)
    last_seq = models.PositiveIntegerField(default=0)  # only ever goes up
    version = models.PositiveBigIntegerField(default=0)  # goes up when anything changes
    generation = models.PositiveIntegerField(default=1)  # the game number; the demo loops
    last_ball_at = models.DateTimeField(null=True, blank=True)


class Innings(models.Model):
    """One team's turn to bat."""

    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name="innings")
    game = models.PositiveIntegerField(default=1)
    number = models.PositiveSmallIntegerField()
    batting_team = models.CharField(max_length=50)
    bowling_team = models.CharField(max_length=50)
    striker = models.PositiveSmallIntegerField(default=1)  # batting positions 1 to 11
    non_striker = models.PositiveSmallIntegerField(default=2)
    completed = models.BooleanField(default=False)
    summary = models.JSONField(null=True, blank=True)

    class Meta:
        ordering = ["number"]
        constraints = [models.UniqueConstraint(fields=["match", "game", "number"], name="one_innings_per_game")]


class Ball(models.Model):
    """One delivery. The scoreboard is calculated from these rows."""

    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name="balls")
    innings = models.ForeignKey(Innings, on_delete=models.CASCADE, related_name="balls")
    seq = models.PositiveIntegerField()
    over_number = models.PositiveSmallIntegerField()  # first over is 1
    ball_in_over = models.PositiveSmallIntegerField()  # legal balls so far in the over
    kind = models.CharField(max_length=8)  # run, wicket, wide, noball, bye, legbye
    runs_bat = models.PositiveSmallIntegerField(default=0)
    extras = models.PositiveSmallIntegerField(default=0)
    is_wicket = models.BooleanField(default=False)
    is_legal = models.BooleanField(default=True)
    batter = models.CharField(max_length=40)
    bowler = models.CharField(max_length=40)
    commentary = models.CharField(max_length=200)  # instant, rule-based sentence
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["seq"]
        # Stops two workers from saving the same ball, and speeds up "since" queries.
        constraints = [models.UniqueConstraint(fields=["match", "seq"], name="unique_seq_per_match")]
        indexes = [models.Index(fields=["innings", "over_number"])]

    @property
    def total(self):
        return self.runs_bat + self.extras


class AICommentary(models.Model):
    """Gemini's sentence for a ball. Separate, so AI never delays the score."""

    ball = models.OneToOneField(Ball, on_delete=models.CASCADE, related_name="ai")
    text = models.CharField(max_length=250, blank=True)
    status = models.CharField(max_length=8, default="pending")  # pending, done, failed
    updated_at = models.DateTimeField(auto_now=True)


class Prediction(models.Model):
    """A fan's guess for the runs in one over."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name="predictions")
    game = models.PositiveIntegerField(default=1)
    innings_number = models.PositiveSmallIntegerField()
    over_number = models.PositiveSmallIntegerField()
    bucket = models.CharField(max_length=4)
    points = models.PositiveSmallIntegerField(null=True, blank=True)  # empty until scored
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "match", "game", "innings_number", "over_number"],
                name="one_prediction_per_over",
            ),
            models.CheckConstraint(
                condition=models.Q(bucket__in=["0-5", "6-10", "11+"]), name="valid_bucket"
            ),
        ]
        indexes = [models.Index(fields=["match", "innings_number", "over_number"])]


class ChatMessage(models.Model):
    """A fan chat message that passed moderation."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name="messages")
    text = models.CharField(max_length=300)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["match", "id"])]


class RateHit(models.Model):
    """One use of a limited action. Kept in the database so all servers agree."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    scope = models.CharField(max_length=10)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["user", "scope", "created_at"])]

from django.urls import path

from . import views

urlpatterns = [
    path("", views.MatchList.as_view()),
    path("/<slug:match_id>", views.MatchDetail.as_view()),
    path("/<slug:match_id>/balls", views.Balls.as_view()),
    path("/<slug:match_id>/predictions", views.Predictions.as_view()),
    path("/<slug:match_id>/leaderboard", views.Leaderboard.as_view()),
    path("/<slug:match_id>/chat", views.Chat.as_view()),
    path("/<slug:match_id>/ask", views.Ask.as_view()),
    path("/<slug:match_id>/summary", views.Summary.as_view()),
    path("/<slug:match_id>/simulate", views.Simulate.as_view()),
]

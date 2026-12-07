
"""Tests for domain model definitions."""

from dataclasses import FrozenInstanceError

import pytest

from wayne_league.models import (
    Match,
    MatchReport,
    Player,
    Team,
    User,
)


def test_user_model():
    user = User(1, "admin", "Administrator", "admin")

    assert user.username == "admin"
    assert user.role == "admin"


def test_team_model():
    team = Team(1, "Riverside FC", "Riverside", "Weir Park", 1921)

    assert team.name == "Riverside FC"
    assert team.founded == 1921


def test_player_model():
    player = Player(
        1, 1, "Daniel Okoye", "Goalkeeper", 1, "Nigeria"
    )

    assert player.position == "Goalkeeper"
    assert player.jersey_number == 1


def test_match_model():
    match = Match(
        1, 1, 2, "2026-12-25 15:00", "Weir Park", None, None
    )

    assert match.home_score is None
    assert match.away_score is None


def test_match_report_model():
    report = MatchReport(
        1,
        "Incident",
        "Report details",
        "General",
        "pending",
        1,
        "2026-12-01",
        "2026-12-01",
    )

    assert report.status == "pending"


def test_models_are_immutable():
    user = User(1, "admin", "Administrator", "admin")

    with pytest.raises(FrozenInstanceError):
        user.username = "changed"

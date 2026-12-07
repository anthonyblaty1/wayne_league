
"""Tests for database repositories and league calculations."""

import pytest

from wayne_league.repositories import (
    create_match,
    create_news,
    create_player,
    create_report,
    create_team,
    create_user,
    delete_news,
    delete_report,
    get_matches,
    get_news,
    get_players,
    get_reports,
    get_standings,
    get_team_by_id,
    get_teams,
    get_user_by_id,
    get_user_by_username,
    init_db,
    update_match_result,
    update_report_status,
)


def test_database_initialization_is_repeatable(app):
    with app.app_context():
        init_db()
        assert len(get_teams()) == 21


def test_seeded_league_records_exist(app):
    with app.app_context():
        teams = get_teams()

        assert len(teams) == 21
        assert len(get_players()) == 24
        assert len(get_matches()) == 11
        assert len(get_news()) >= 3

        sports = {
            sport: sum(team["sport"] == sport for team in teams)
            for sport in (
                "Pickleball",
                "Basketball",
                "Football",
                "Cricket",
                "Volleyball",
            )
        }

        assert sports == {
            "Pickleball": 3,
            "Basketball": 3,
            "Football": 9,
            "Cricket": 3,
            "Volleyball": 3,
        }


def test_create_and_get_team(app):
    with app.app_context():
        team_id = create_team(
            "Repository United",
            "Repository City",
            "Repository Ground",
            2000,
        )

        team = get_team_by_id(team_id)

        assert team["name"] == "Repository United"


def test_missing_team_returns_none(app):
    with app.app_context():
        assert get_team_by_id(99999) is None


def test_create_and_get_player(app):
    with app.app_context():
        team_id = get_teams()[0]["id"]

        player_id = create_player(
            team_id,
            "Repository Player",
            "Forward",
            98,
            "Kenya",
            4,
        )

        player = next(
            player for player in get_players()
            if player["id"] == player_id
        )

        assert player["goals"] == 4


def test_player_filter_by_team(app):
    with app.app_context():
        team = get_teams()[0]

        players = get_players(team["id"])

        assert all(
            player["team_id"] == team["id"]
            for player in players
        )


def test_player_rejects_negative_goals(app):
    with app.app_context():
        team_id = get_teams()[0]["id"]

        with pytest.raises(ValueError):
            create_player(
                team_id,
                "Invalid Player",
                "Forward",
                97,
                "Kenya",
                -1,
            )


def test_create_match(app):
    with app.app_context():
        teams = [
            team
            for team in get_teams()
            if team["sport"] == "Football"
        ]

        match_id = create_match(
            teams[0]["id"],
            teams[1]["id"],
            "2026-12-25 15:00:00",
            "Repository Ground",
        )

        assert any(
            match["id"] == match_id
            for match in get_matches()
        )


def test_match_rejects_same_team(app):
    with app.app_context():
        team_id = get_teams()[0]["id"]

        with pytest.raises(ValueError):
            create_match(
                team_id,
                team_id,
                "2026-12-25 15:00:00",
                "Ground",
            )


def test_update_match_result(app):
    with app.app_context():
        match_id = get_matches()[0]["id"]

        update_match_result(match_id, 2, 1)

        match = next(
            item for item in get_matches()
            if item["id"] == match_id
        )

        assert match["home_score"] == 2
        assert match["away_score"] == 1
        assert match["status"] == "completed"


def test_update_match_rejects_negative_score(app):
    with app.app_context():
        match_id = get_matches()[0]["id"]

        with pytest.raises(ValueError):
            update_match_result(match_id, -1, 0)


def test_update_missing_match_fails(app):
    with app.app_context():
        with pytest.raises(ValueError):
            update_match_result(99999, 1, 0)


def test_standings_are_sorted(app):
    with app.app_context():
        standings = get_standings()

        assert len(standings) == 9

        points = [team["points"] for team in standings]

        assert points == sorted(points, reverse=True)


def test_standings_filter_by_sport(app):
    with app.app_context():
        standings = get_standings("Basketball")

        assert len(standings) == 3


def test_standings_reject_invalid_sport(app):
    with app.app_context():
        with pytest.raises(ValueError):
            get_standings("Rugby")


def test_create_news(app):
    with app.app_context():
        news_id = create_news(
            "Repository News",
            "Repository news content.",
        )

        assert any(
            article["id"] == news_id
            for article in get_news()
        )


def test_delete_news(app):
    with app.app_context():
        news_id = create_news(
            "Delete Repository News",
            "This article will be deleted.",
        )

        delete_news(news_id)

        assert all(
            article["id"] != news_id
            for article in get_news()
        )


def test_delete_missing_news_fails(app):
    with app.app_context():
        with pytest.raises(ValueError):
            delete_news(99999)


def test_create_report(app):
    with app.app_context():
        user = get_user_by_username("testadmin")

        report_id = create_report(
            "Repository Report",
            "Repository report details.",
            "General",
            user["id"],
        )

        assert any(
            report["id"] == report_id
            for report in get_reports()
        )


def test_update_report_status(app):
    with app.app_context():
        user = get_user_by_username("testadmin")

        report_id = create_report(
            "Status Repository Report",
            "Status test.",
            "General",
            user["id"],
        )

        update_report_status(report_id, "resolved")

        report = next(
            item for item in get_reports()
            if item["id"] == report_id
        )

        assert report["status"] == "resolved"


def test_invalid_report_status_fails(app):
    with app.app_context():
        with pytest.raises(ValueError):
            update_report_status(1, "invalid")


def test_update_missing_report_fails(app):
    with app.app_context():
        with pytest.raises(ValueError):
            update_report_status(99999, "resolved")


def test_delete_report(app):
    with app.app_context():
        user = get_user_by_username("testadmin")

        report_id = create_report(
            "Delete Repository Report",
            "This report will be deleted.",
            "General",
            user["id"],
        )

        delete_report(report_id)

        assert all(
            report["id"] != report_id
            for report in get_reports()
        )


def test_delete_missing_report_fails(app):
    with app.app_context():
        with pytest.raises(ValueError):
            delete_report(99999)


def test_create_and_retrieve_user(app):
    with app.app_context():
        user_id = create_user(
            "repositoryuser",
            "Repository User",
            "Password123!",
        )

        user = get_user_by_id(user_id)

        assert user["username"] == "repositoryuser"
        assert user["role"] == "user"


def test_invalid_user_role_rejected(app):
    with app.app_context():
        with pytest.raises(ValueError):
            create_user(
                "invalidrole",
                "Invalid Role",
                "Password123!",
                "superuser",
            )

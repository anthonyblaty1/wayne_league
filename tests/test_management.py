
"""Tests for club, player, and match management."""

from wayne_league.repositories import get_db


def get_team_ids(app):
    with app.app_context():
        return [
            team["id"]
            for team in get_db().execute(
                """
                SELECT id
                FROM teams
                WHERE sport = 'Football'
                ORDER BY id
                LIMIT 2
                """
            ).fetchall()
        ]


def test_teams_page(admin_client):
    response = admin_client.get("/teams")

    assert response.status_code == 200


def test_team_detail_page(client, app):
    team_id = get_team_ids(app)[0]

    response = client.get(f"/teams/{team_id}")

    assert response.status_code == 200


def test_missing_team_returns_404(client):
    response = client.get("/teams/99999")

    assert response.status_code == 404


def test_admin_can_create_team(admin_client):
    response = admin_client.post(
        "/teams/new",
        data={
            "name": "Test United",
            "city": "Test City",
            "stadium": "Test Stadium",
            "founded": "2000",
            "colour": "#123456",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Test United" in response.data


def test_team_creation_rejects_missing_fields(admin_client):
    response = admin_client.post(
        "/teams/new",
        data={
            "name": "",
            "city": "Test City",
            "stadium": "Test Stadium",
            "founded": "2000",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Complete all club fields" in response.data


def test_team_creation_rejects_invalid_year(admin_client):
    response = admin_client.post(
        "/teams/new",
        data={
            "name": "Invalid Club",
            "city": "Test City",
            "stadium": "Test Stadium",
            "founded": "1700",
            "colour": "#123456",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"valid founding year" in response.data


def test_team_edit_page(admin_client, app):
    team_id = get_team_ids(app)[0]

    response = admin_client.get(f"/teams/{team_id}/edit")

    assert response.status_code == 200


def test_admin_can_edit_team(admin_client, app):
    team_id = get_team_ids(app)[0]

    response = admin_client.post(
        f"/teams/{team_id}/edit",
        data={
            "name": "Riverside Updated",
            "city": "Riverside",
            "stadium": "Weir Park",
            "founded": "1921",
            "colour": "#123456",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Club details updated" in response.data



def test_admin_can_delete_team(admin_client, app):
    admin_client.post(
        "/teams/new",
        data={
            "name": "Temporary Club",
            "city": "Temporary City",
            "stadium": "Temporary Ground",
            "founded": "2001",
            "colour": "#123456",
        },
    )

    from wayne_league.repositories import get_db

    with app.app_context():
        row = get_db().execute(
            "SELECT id FROM teams WHERE name = ?",
            ("Temporary Club",),
        ).fetchone()

    assert row is not None

    response = admin_client.post(f"/teams/{row['id']}/delete")

    assert response.status_code == 302

    with app.app_context():
        deleted = get_db().execute(
            "SELECT id FROM teams WHERE id = ?",
            (row["id"],),
        ).fetchone()

    assert deleted is None


def test_players_page(client):
    response = client.get("/players")

    assert response.status_code == 200


def test_player_detail_page(client, app):
    with app.app_context():
        from wayne_league.repositories import get_db

        player = get_db().execute(
            "SELECT id FROM players LIMIT 1"
        ).fetchone()

    response = client.get(f"/players/{player['id']}")

    assert response.status_code == 200


def test_missing_player_returns_404(client):
    response = client.get("/players/99999")

    assert response.status_code == 404


def test_admin_can_create_player(admin_client, app):
    team_id = get_team_ids(app)[0]

    response = admin_client.post(
        "/players/new",
        data={
            "team_id": str(team_id),
            "name": "Test Player",
            "position": "Forward",
            "jersey_number": "99",
            "nationality": "Kenya",
            "goals": "2",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Player registered successfully" in response.data


def test_player_creation_rejects_invalid_position(admin_client, app):
    team_id = get_team_ids(app)[0]

    response = admin_client.post(
        "/players/new",
        data={
            "team_id": str(team_id),
            "name": "Invalid Player",
            "position": "Manager",
            "jersey_number": "90",
            "nationality": "Kenya",
            "goals": "0",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"valid playing position" in response.data


def test_player_creation_rejects_negative_goals(admin_client, app):
    team_id = get_team_ids(app)[0]

    response = admin_client.post(
        "/players/new",
        data={
            "team_id": str(team_id),
            "name": "Invalid Player",
            "position": "Forward",
            "jersey_number": "90",
            "nationality": "Kenya",
            "goals": "-1",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Goals cannot be negative" in response.data


def test_admin_can_edit_player(admin_client, app):
    with app.app_context():
        from wayne_league.repositories import get_db

        player = get_db().execute(
            "SELECT id, team_id FROM players LIMIT 1"
        ).fetchone()

    response = admin_client.post(
        f"/players/{player['id']}/edit",
        data={
            "team_id": str(player["team_id"]),
            "name": "Edited Player",
            "position": "Midfielder",
            "jersey_number": "88",
            "nationality": "Kenya",
            "goals": "3",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Player details updated" in response.data


def test_admin_can_delete_player(admin_client, app):
    team_id = get_team_ids(app)[0]

    admin_client.post(
        "/players/new",
        data={
            "team_id": str(team_id),
            "name": "Temporary Player",
            "position": "Forward",
            "jersey_number": "77",
            "nationality": "Kenya",
            "goals": "0",
        },
    )

    with app.app_context():
        from wayne_league.repositories import get_db

        player = get_db().execute(
            "SELECT id FROM players WHERE name = ?",
            ("Temporary Player",),
        ).fetchone()

    response = admin_client.post(
        f"/players/{player['id']}/delete",
        follow_redirects=True,
    )

    assert response.status_code == 200


def test_admin_can_create_match(admin_client, app):
    team_ids = get_team_ids(app)

    response = admin_client.post(
        "/matches/new",
        data={
            "home_team_id": str(team_ids[0]),
            "away_team_id": str(team_ids[1]),
            "match_date": "2026-12-22T15:30",
            "venue": "Test Stadium",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Match scheduled successfully" in response.data


def test_match_creation_rejects_same_club(admin_client, app):
    team_id = get_team_ids(app)[0]

    response = admin_client.post(
        "/matches/new",
        data={
            "home_team_id": str(team_id),
            "away_team_id": str(team_id),
            "match_date": "2026-12-22T15:30",
            "venue": "Test Stadium",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"different clubs" in response.data


def test_match_creation_rejects_invalid_date(admin_client, app):
    team_ids = get_team_ids(app)

    response = admin_client.post(
        "/matches/new",
        data={
            "home_team_id": str(team_ids[0]),
            "away_team_id": str(team_ids[1]),
            "match_date": "invalid-date",
            "venue": "Test Stadium",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"valid date" in response.data


def test_admin_can_update_match_result(admin_client, app):
    with app.app_context():
        from wayne_league.repositories import get_db

        match = get_db().execute(
            "SELECT id FROM matches LIMIT 1"
        ).fetchone()

    response = admin_client.post(
        f"/matches/{match['id']}/result",
        data={
            "home_score": "3",
            "away_score": "1",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200


def test_admin_can_delete_match(admin_client, app):
    team_ids = get_team_ids(app)

    admin_client.post(
        "/matches/new",
        data={
            "home_team_id": str(team_ids[0]),
            "away_team_id": str(team_ids[1]),
            "match_date": "2026-12-28T15:30",
            "venue": "Temporary Stadium",
        },
    )

    with app.app_context():
        from wayne_league.repositories import get_db

        match = get_db().execute(
            "SELECT id FROM matches WHERE venue = ?",
            ("Temporary Stadium",),
        ).fetchone()

    response = admin_client.post(
        f"/matches/{match['id']}/delete",
        follow_redirects=True,
    )

    assert response.status_code == 200

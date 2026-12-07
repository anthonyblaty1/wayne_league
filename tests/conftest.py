
"""Shared pytest fixtures for Wayne Sports League."""

import pytest

from wayne_league.web import create_app


@pytest.fixture
def app(tmp_path, monkeypatch):
    """Create a test application with an isolated SQLite database."""
    monkeypatch.setenv("WAYNE_ADMIN_USERNAME", "testadmin")
    monkeypatch.setenv("WAYNE_ADMIN_PASSWORD", "TestPassword123!")

    application = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret-key",
        "DATABASE": str(tmp_path / "test_league.sqlite3"),
    })

    application.static_folder = str(tmp_path / "static")
    tmp_path.joinpath("static", "images", "teams").mkdir(
        parents=True,
        exist_ok=True,
    )

    return application


@pytest.fixture
def client(app):
    """Return an unauthenticated test client."""
    return app.test_client()


@pytest.fixture
def admin_client(client):
    """Return a test client authenticated as an administrator."""
    response = client.post(
        "/login",
        data={
            "username": "testadmin",
            "password": "TestPassword123!",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    return client


@pytest.fixture
def database(app):
    """Provide a database connection inside an application context."""
    from wayne_league.repositories import get_db

    with app.app_context():
        yield get_db()

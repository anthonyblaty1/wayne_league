
"""Tests for public pages and administrator authentication."""

from wayne_league.repositories import create_user


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_public_pages_are_accessible(client):
    for path in (
        "/",
        "/teams",
        "/players",
        "/matches",
        "/standings",
        "/news",
    ):
        response = client.get(path)
        assert response.status_code == 200, path


def test_public_reports_require_login(client):
    response = client.get("/reports")

    assert response.status_code == 302
    assert "/login" in response.location


def test_dashboard_requires_login(client):
    response = client.get("/dashboard")

    assert response.status_code == 302
    assert "/login" in response.location


def test_admin_page_requires_login(client):
    response = client.get("/admin")

    assert response.status_code == 302


def test_admin_login_success(client):
    response = client.post(
        "/login",
        data={
            "username": "testadmin",
            "password": "TestPassword123!",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200


def test_admin_login_rejects_wrong_password(client):
    response = client.post(
        "/login",
        data={
            "username": "testadmin",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 200
    assert b"Invalid administrator" in response.data


def test_admin_login_rejects_unknown_username(client):
    response = client.post(
        "/login",
        data={
            "username": "unknown",
            "password": "password",
        },
    )

    assert response.status_code == 200
    assert b"Invalid administrator" in response.data


def test_non_admin_cannot_login(client, app):
    with app.app_context():
        create_user(
            "ordinaryuser",
            "Ordinary User",
            "UserPassword123!",
            "user",
        )

    response = client.post(
        "/login",
        data={
            "username": "ordinaryuser",
            "password": "UserPassword123!",
        },
    )

    assert response.status_code == 200
    assert b"Invalid administrator" in response.data


def test_authenticated_admin_can_access_dashboard(admin_client):
    response = admin_client.get("/admin")

    assert response.status_code == 200



def test_admin_can_logout(admin_client):
    response = admin_client.post("/logout")

    assert response.status_code == 302
    assert response.location == "/"

    protected_response = admin_client.get("/admin")

    assert protected_response.status_code == 302
    assert "/login" in protected_response.location



def test_non_admin_cannot_access_admin_routes(client, app):
    from wayne_league.repositories import create_user, get_user_by_username

    with app.app_context():
        create_user(
            "ordinaryuser",
            "Ordinary User",
            "UserPassword123!",
            "user",
        )
        user = get_user_by_username("ordinaryuser")

    with client.session_transaction() as session:
        session["user_id"] = user["id"]

    response = client.get("/admin")

    assert response.status_code == 403


def test_non_admin_cannot_submit_reports(client, app):
    from wayne_league.repositories import create_user, get_user_by_username

    with app.app_context():
        create_user(
            "ordinaryuser",
            "Ordinary User",
            "UserPassword123!",
            "user",
        )
        user = get_user_by_username("ordinaryuser")

    with client.session_transaction() as session:
        session["user_id"] = user["id"]

    response = client.post(
        "/reports",
        data={
            "title": "Test report",
            "details": "A test report",
            "category": "Other",
        },
    )

    assert response.status_code == 403


def test_member_registration_success(client, app):
    """A visitor can register and is automatically logged in."""
    response = client.post(
        "/register",
        data={
            "display_name": "Jane Member",
            "email": "JANE@example.com",
            "password": "MemberPassword123!",
            "confirm_password": "MemberPassword123!",
        },
    )

    assert response.status_code == 302
    assert response.location == "/"

    from wayne_league.repositories import get_user_by_username

    with app.app_context():
        user = get_user_by_username("jane@example.com")

        assert user is not None
        assert user["display_name"] == "Jane Member"
        assert user["role"] == "user"
        assert user["password_hash"] != "MemberPassword123!"

    with client.session_transaction() as session:
        assert session.get("user_id") == user["id"]


def test_member_registration_rejects_duplicate_email(client, app):
    """Registration must reject an email address already in use."""
    with app.app_context():
        create_user(
            "existing@example.com",
            "Existing Member",
            "MemberPassword123!",
        )

    response = client.post(
        "/register",
        data={
            "display_name": "Another Member",
            "email": "existing@example.com",
            "password": "AnotherPassword123!",
            "confirm_password": "AnotherPassword123!",
        },
    )

    assert response.status_code == 200
    assert b"already exists" in response.data


def test_member_registration_rejects_invalid_email(client):
    """Registration must reject invalid email addresses."""
    response = client.post(
        "/register",
        data={
            "display_name": "Jane Member",
            "email": "not-an-email",
            "password": "MemberPassword123!",
            "confirm_password": "MemberPassword123!",
        },
    )

    assert response.status_code == 200
    assert b"valid email address" in response.data


def test_member_registration_rejects_mismatched_passwords(client):
    """Registration must require matching passwords."""
    response = client.post(
        "/register",
        data={
            "display_name": "Jane Member",
            "email": "jane@example.com",
            "password": "MemberPassword123!",
            "confirm_password": "DifferentPassword123!",
        },
    )

    assert response.status_code == 200
    assert b"passwords do not match" in response.data


def test_member_login_success(client, app):
    """A registered member can sign in using their email."""
    with app.app_context():
        create_user(
            "jane@example.com",
            "Jane Member",
            "MemberPassword123!",
        )

    response = client.post(
        "/member/login",
        data={
            "email": "JANE@example.com",
            "password": "MemberPassword123!",
        },
    )

    assert response.status_code == 302
    assert response.location == "/"

    with client.session_transaction() as session:
        assert session.get("user_id") is not None


def test_member_login_rejects_administrator_account(client):
    """Administrator credentials cannot be used on member login."""
    response = client.post(
        "/member/login",
        data={
            "email": "testadmin",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 200
    assert b"Invalid member" in response.data


def test_member_logout(client, app):
    """A member can log out of their account."""
    with app.app_context():
        user_id = create_user(
            "jane@example.com",
            "Jane Member",
            "MemberPassword123!",
        )

    with client.session_transaction() as session:
        session["user_id"] = user_id

    response = client.post("/member/logout")

    assert response.status_code == 302
    assert response.location == "/"

    with client.session_transaction() as session:
        assert "user_id" not in session


def test_registered_member_cannot_access_admin_dashboard(client, app):
    """A registered member must not access administrator functions."""
    with app.app_context():
        user_id = create_user(
            "jane@example.com",
            "Jane Member",
            "MemberPassword123!",
        )

    with client.session_transaction() as session:
        session["user_id"] = user_id

    response = client.get("/admin")

    assert response.status_code == 403
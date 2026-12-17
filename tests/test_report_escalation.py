"""Route and migration tests for CR-1."""

import sqlite3

import pytest
from werkzeug.exceptions import Forbidden

from wayne_league.repositories import (
    create_report,
    create_user,
    get_db,
    get_report_by_id,
    get_report_notifications,
    get_user_by_username,
    migrate_report_status,
)
from wayne_league.services import change_report_status
from wayne_league.web import create_app


@pytest.fixture
def report_id(app):
    with app.app_context():
        user = get_user_by_username("testadmin")
        return create_report("Safety incident", "Details", "Safety Concern", user["id"])


def set_status(client, report_id, status):
    return client.post(
        f"/reports/{report_id}/status", data={"status": status}, follow_redirects=True
    )


def test_escalation_notifies_and_resolves(admin_client, app, report_id):
    assert set_status(admin_client, report_id, "reviewed").status_code == 200
    response = set_status(admin_client, report_id, "escalated")
    assert b"Report escalated: Safety incident" in response.data
    with app.app_context():
        assert get_report_by_id(report_id)["status"] == "escalated"
        assert len(get_report_notifications()) == 1
    set_status(admin_client, report_id, "escalated")
    with app.app_context():
        assert len(get_report_notifications()) == 1
    assert set_status(admin_client, report_id, "resolved").status_code == 200
    with app.app_context():
        assert get_report_by_id(report_id)["status"] == "resolved"


def test_member_cannot_resolve_escalation(admin_client, app, report_id):
    set_status(admin_client, report_id, "reviewed")
    set_status(admin_client, report_id, "escalated")
    with app.app_context():
        member_id = create_user("member@example.com", "Member", "MemberPassword123!")
    member = app.test_client()
    with member.session_transaction() as session:
        session["user_id"] = member_id
    assert set_status(member, report_id, "resolved").status_code == 403
    with app.app_context():
        assert get_report_by_id(report_id)["status"] == "escalated"
    with app.test_request_context():
        with pytest.raises(Forbidden) as exc:
            change_report_status(report_id, "resolved")
        assert exc.value.code == 403


def test_invalid_escalation_transition(admin_client, app, report_id):
    response = set_status(admin_client, report_id, "escalated")
    assert b"Invalid report status transition" in response.data
    with app.app_context():
        assert get_report_by_id(report_id)["status"] == "pending"
        assert not get_report_notifications()
    response = set_status(admin_client, 999999, "reviewed")
    assert b"Report not found" in response.data


def test_escalation_persists_after_restart(admin_client, app, report_id):
    set_status(admin_client, report_id, "reviewed")
    set_status(admin_client, report_id, "escalated")
    restarted = create_app({
        "TESTING": True, "DATABASE": app.config["DATABASE"], "SECRET_KEY": "test-key"
    })
    with restarted.app_context():
        assert get_report_by_id(report_id)["status"] == "escalated"
        assert get_report_notifications()[0]["report_id"] == report_id


def test_legacy_migration_preserves_photos(app, report_id):
    with app.app_context():
        source = get_db()
        schema = source.execute(
            "SELECT sql FROM sqlite_master WHERE name = 'match_reports'"
        ).fetchone()["sql"]
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY)")
    db.execute("INSERT INTO users VALUES (1)")
    db.execute(schema.replace("'escalated', ", ""))
    db.execute(
        """INSERT INTO match_reports (id, title, details, category, created_by, photos)
           VALUES (?, 'Old report', 'Details', 'General', 1, '["old.png"]')""",
        (report_id,),
    )
    db.commit()
    migrate_report_status(db)
    migrate_report_status(db)
    row = db.execute("SELECT * FROM match_reports").fetchone()
    assert row["id"] == report_id
    assert row["photos"] == '["old.png"]'
    db.execute("UPDATE match_reports SET status = 'escalated'")
    assert db.execute("SELECT status FROM match_reports").fetchone()[0] == "escalated"
    db.close()

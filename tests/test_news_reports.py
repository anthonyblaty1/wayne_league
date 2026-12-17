
"""Tests for news and match report management."""

import csv
import io
import json

from wayne_league.repositories import get_news, get_reports


def test_public_news_page(client):
    response = client.get("/news")

    assert response.status_code == 200


def test_admin_can_publish_news(admin_client):
    response = admin_client.post(
        "/news/new",
        data={
            "title": "Test League Announcement",
            "body": "This is a test announcement.",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Test League Announcement" in response.data


def test_news_rejects_empty_fields(admin_client):
    response = admin_client.post(
        "/news/new",
        data={
            "title": "",
            "body": "",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Enter both a news title and article" in response.data


def test_admin_can_delete_news(admin_client, app):
    admin_client.post(
        "/news/new",
        data={
            "title": "Temporary News",
            "body": "Temporary article content.",
        },
    )

    with app.app_context():
        article = get_news()

        article_id = next(
            item["id"]
            for item in article
            if item["title"] == "Temporary News"
        )

    response = admin_client.post(
        f"/news/{article_id}/delete",
        follow_redirects=True,
    )

    assert response.status_code == 200


def test_reports_page_requires_admin(client):
    response = client.get("/reports")

    assert response.status_code == 302


def test_admin_can_submit_report(admin_client):
    response = admin_client.post(
        "/reports",
        data={
            "title": "Test Incident",
            "category": "Match Incident",
            "details": "This is a test report.",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Report submitted successfully" in response.data


def test_report_rejects_missing_fields(admin_client):
    response = admin_client.post(
        "/reports",
        data={
            "title": "",
            "category": "",
            "details": "",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Complete all report fields" in response.data


def test_admin_can_update_report_status(admin_client, app):
    admin_client.post(
        "/reports",
        data={
            "title": "Status Test",
            "category": "General",
            "details": "Testing status updates.",
        },
    )

    with app.app_context():
        reports = get_reports()
        report_id = next(
            report["id"]
            for report in reports
            if report["title"] == "Status Test"
        )

    response = admin_client.post(
        f"/reports/{report_id}/status",
        data={"status": "resolved"},
        follow_redirects=True,
    )

    assert response.status_code == 200


def test_report_rejects_invalid_status(admin_client, app):
    admin_client.post(
        "/reports",
        data={
            "title": "Invalid Status Test",
            "category": "General",
            "details": "Testing invalid status.",
        },
    )

    with app.app_context():
        report_id = get_reports()[0]["id"]

    response = admin_client.post(
        f"/reports/{report_id}/status",
        data={"status": "invalid"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Select a valid report status" in response.data


def test_admin_can_delete_report(admin_client, app):
    admin_client.post(
        "/reports",
        data={
            "title": "Delete Test",
            "category": "General",
            "details": "This report will be deleted.",
        },
    )

    with app.app_context():
        report_id = next(
            report["id"]
            for report in get_reports()
            if report["title"] == "Delete Test"
        )

    response = admin_client.post(
        f"/reports/{report_id}/delete",
        follow_redirects=True,
    )

    assert response.status_code == 200


def test_admin_can_export_reports_json(admin_client):
    admin_client.post(
        "/reports",
        data={
            "title": "JSON Export Test",
            "category": "Match Incident",
            "details": "Testing JSON export.",
        },
    )

    response = admin_client.get("/reports/export/json")

    assert response.status_code == 200
    assert response.mimetype == "application/json"
    assert "reports.json" in response.headers["Content-Disposition"]

    records = json.loads(response.data)
    assert any(
        record["title"] == "JSON Export Test"
        for record in records
    )


def test_admin_can_export_reports_csv(admin_client):
    admin_client.post(
        "/reports",
        data={
            "title": "CSV Export Test",
            "category": "Match Incident",
            "details": "Testing CSV export.",
        },
    )

    response = admin_client.get("/reports/export/csv")

    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "reports.csv" in response.headers["Content-Disposition"]

    records = list(
        csv.DictReader(io.StringIO(response.get_data(as_text=True)))
    )
    assert any(
        record["title"] == "CSV Export Test"
        for record in records
    )


def test_report_export_requires_login(client):
    response = client.get("/reports/export/json")

    assert response.status_code == 302


def test_report_export_rejects_invalid_format(admin_client):
    response = admin_client.get("/reports/export/xml")

    assert response.status_code == 400


def test_empty_report_json_export(admin_client):
    response = admin_client.get("/reports/export/json")

    assert response.status_code == 200
    assert isinstance(json.loads(response.data), list)
def test_report_photo_upload_undo_and_redo(admin_client, app):

    admin_client.post(

        "/reports",

        data={

            "title": "Photo History Test",

            "category": "Safety Concern",

            "details": "Testing photo history.",

        },

    )
 
    with app.app_context():

        report_id = next(

            report["id"]

            for report in get_reports()

            if report["title"] == "Photo History Test"

        )
 
    response = admin_client.post(

        f"/reports/{report_id}/photos",

        data={

            "photos": (io.BytesIO(b"first image"), "first.png"),

        },

        content_type="multipart/form-data",

        follow_redirects=True,

    )
 
    assert response.status_code == 200
 
    with app.app_context():

        report = next(

            item for item in get_reports()

            if item["id"] == report_id

        )

        original_photos = json.loads(report["photos"])
 
    assert len(original_photos) == 1
 
    response = admin_client.post(

        f"/reports/{report_id}/photos",

        data={

            "photos": (io.BytesIO(b"second image"), "second.png"),

        },

        content_type="multipart/form-data",

        follow_redirects=True,

    )
 
    assert response.status_code == 200
 
    with app.app_context():

        report = next(

            item for item in get_reports()

            if item["id"] == report_id

        )

        edited_photos = json.loads(report["photos"])
 
    assert len(edited_photos) == 2
 
    response = admin_client.post(

        f"/reports/{report_id}/undo",

        follow_redirects=True,

    )
 
    assert response.status_code == 200
 
    with app.app_context():

        report = next(

            item for item in get_reports()

            if item["id"] == report_id

        )

        assert json.loads(report["photos"]) == original_photos
 
    response = admin_client.post(

        f"/reports/{report_id}/redo",

        follow_redirects=True,

    )
 
    assert response.status_code == 200
 
    with app.app_context():

        report = next(

            item for item in get_reports()

            if item["id"] == report_id

        )

        assert json.loads(report["photos"]) == edited_photos
 
 
def test_report_photo_upload_requires_login(client):

    response = client.post("/reports/1/photos")
 
    assert response.status_code == 302
 
 
def test_report_undo_requires_login(client):

    response = client.post("/reports/1/undo")
 
    assert response.status_code == 302
 
 
def test_report_redo_requires_login(client):

    response = client.post("/reports/1/redo")
 
    assert response.status_code == 302

 

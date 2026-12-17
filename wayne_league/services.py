"""Authentication and authorization services for Wayne Sports League."""

from functools import wraps

from flask import abort, current_app, flash, redirect, session, url_for
from werkzeug.security import check_password_hash

from wayne_league.patterns.memento import EditHistory, ReportOriginator
from wayne_league.patterns.observer import AdminNotificationObserver, EventPublisher
from wayne_league.patterns.strategy import (
    CSVExportStrategy,
    ExportContext,
    JSONExportStrategy,
)
from wayne_league.repositories import (
    get_report_by_id,
    get_report_photos,
    get_reports,
    get_user_by_id,
    get_user_by_username,
    update_report_photos,
    update_report_status,
)


def authenticate_user(username: str, password: str):
    """Verify a user's credentials and return the user if valid."""
    user = get_user_by_username(username.strip())

    if user is None:
        return None

    if not check_password_hash(user["password_hash"], password):
        return None

    return user


def login_user(user) -> None:
    """Store the authenticated user's ID in the session."""
    session.clear()
    session["user_id"] = user["id"]


def logout_user() -> None:
    """End the current user's session."""
    session.clear()


def get_current_user():
    """Return the currently authenticated user, if available."""
    user_id = session.get("user_id")

    if user_id is None:
        return None

    return get_user_by_id(user_id)


def login_required(view):
    """Restrict a route to authenticated users."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if get_current_user() is None:
            flash("Please log in to access that page.", "warning")
            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped_view


def admin_required(view):
    """Restrict a route to authenticated administrators."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        user = get_current_user()

        if user is None:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))

        if user["role"] != "admin":
            abort(403)

        return view(*args, **kwargs)

    return wrapped_view


def export_reports(file_format: str):
    """Export match reports using the selected strategy."""
    strategies = {
        "csv": CSVExportStrategy(),
        "json": JSONExportStrategy(),
    }

    if file_format not in strategies:
        raise ValueError("Unsupported export format.")

    records = [dict(report) for report in get_reports()]
    context = ExportContext(strategies[file_format])

    return context.export(records)


def get_report_history(report_id: int):
    report = get_report_by_id(report_id)

    if report is None:
        raise ValueError("Report not found.")

    histories = current_app.extensions.setdefault("report_histories", {})
    key = (session.get("user_id"), report_id)
    photos = get_report_photos(report_id)

    if key not in histories or histories[key][0].photos != photos:
        originator = ReportOriginator(
            report["title"],
            report["details"],
            report["category"],
            report["status"],
            photos,
        )
        histories[key] = (originator, EditHistory(originator))

    return histories[key]


def edit_report_photos(report_id: int, photos: list[str]) -> None:
    originator, history = get_report_history(report_id)
    state = originator.state

    history.checkpoint()

    originator.edit(
        state["title"],
        state["details"],
        state["category"],
        state["status"],
        photos=photos,
    )

    update_report_photos(report_id, originator.photos)


def undo_report_edit(report_id: int) -> bool:
    originator, history = get_report_history(report_id)

    if not history.undo():
        return False

    update_report_photos(report_id, originator.photos)
    return True


def redo_report_edit(report_id: int) -> bool:
    originator, history = get_report_history(report_id)

    if not history.redo():
        return False

    update_report_photos(report_id, originator.photos)
    return True


def change_report_status(report_id: int, status: str) -> None:
    """Validate report transitions and publish an escalation notification."""
    user = get_current_user()
    if user is None or user["role"] != "admin":
        abort(403)

    report = get_report_by_id(report_id)
    if report is None:
        raise ValueError("Report not found.")

    previous = report["status"]
    if status == previous:
        return

    transitions = {
        "pending": {"reviewed", "resolved"},
        "reviewed": {"escalated", "resolved"},
        "escalated": {"resolved"},
        "resolved": set(),
    }
    if status not in transitions[previous]:
        raise ValueError("Invalid report status transition.")

    message = None
    if status == "escalated":
        publisher = EventPublisher()
        observer = AdminNotificationObserver()
        publisher.subscribe(observer)
        publisher.publish("report_escalated", {
            "report_id": report_id,
            "message": f"Report escalated: {report['title']}",
        })
        message = str(observer.notifications[0]["message"])

    update_report_status(
        report_id, status, previous_status=previous, notification=message
    )


 

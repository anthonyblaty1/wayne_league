
import csv
import json
from io import StringIO

import pytest

from wayne_league.patterns.memento import (
    EditHistory,
    ReportMemento,
    ReportOriginator,
)
from wayne_league.patterns.observer import (
    AdminNotificationObserver,
    EventPublisher,
)
from wayne_league.patterns.strategy import (
    CSVExportStrategy,
    ExportContext,
    JSONExportStrategy,
)

# ---------------------------------------------------------
# MEMENTO PATTERN
# ---------------------------------------------------------


def test_report_memento_is_immutable():
    snapshot = ReportMemento(
        "Original title",
        "Original details",
        "Safety",
        "pending",
    )

    with pytest.raises(AttributeError):
        snapshot._title = "Changed title"


def test_originator_returns_current_state():
    originator = ReportOriginator(
        "Original title",
        "Original details",
        "Safety",
        "pending",
    )

    assert originator.state == {
        "title": "Original title",
        "details": "Original details",
        "category": "Safety",
        "status": "pending",
    }


def test_originator_state_is_a_copy():
    originator = ReportOriginator(
        "Original title",
        "Original details",
        "Safety",
        "pending",
    )

    state = originator.state
    state["title"] = "Changed externally"

    assert originator.state["title"] == "Original title"


def test_originator_can_edit_report():
    originator = ReportOriginator(
        "Original title",
        "Original details",
        "Safety",
        "pending",
    )

    originator.edit(
        "Updated title",
        "Updated details",
        "Security",
        "reviewed",
    )

    assert originator.state == {
        "title": "Updated title",
        "details": "Updated details",
        "category": "Security",
        "status": "reviewed",
    }


def test_originator_can_save_and_restore_snapshot():
    originator = ReportOriginator(
        "Original title",
        "Original details",
        "Safety",
        "pending",
    )

    snapshot = originator.save()

    originator.edit(
        "Updated title",
        "Updated details",
        "Security",
        "resolved",
    )

    originator.restore(snapshot)

    assert originator.state["title"] == "Original title"
    assert originator.state["details"] == "Original details"
    assert originator.state["category"] == "Safety"
    assert originator.state["status"] == "pending"


def test_undo_returns_false_when_history_is_empty():
    originator = ReportOriginator(
        "Title",
        "Details",
        "Safety",
        "pending",
    )
    history = EditHistory(originator)

    assert history.undo() is False


def test_redo_returns_false_when_history_is_empty():
    originator = ReportOriginator(
        "Title",
        "Details",
        "Safety",
        "pending",
    )
    history = EditHistory(originator)

    assert history.redo() is False


def test_undo_restores_previous_report_state():
    originator = ReportOriginator(
        "Original title",
        "Original details",
        "Safety",
        "pending",
    )
    history = EditHistory(originator)

    history.checkpoint()
    originator.edit(
        "Updated title",
        "Updated details",
        "Security",
        "reviewed",
    )

    assert history.undo() is True
    assert originator.state["title"] == "Original title"
    assert originator.state["status"] == "pending"


def test_redo_reapplies_undone_report_state():
    originator = ReportOriginator(
        "Original title",
        "Original details",
        "Safety",
        "pending",
    )
    history = EditHistory(originator)

    history.checkpoint()
    originator.edit(
        "Updated title",
        "Updated details",
        "Security",
        "reviewed",
    )

    history.undo()

    assert history.redo() is True
    assert originator.state["title"] == "Updated title"
    assert originator.state["status"] == "reviewed"


def test_new_checkpoint_clears_redo_history():
    originator = ReportOriginator(
        "Original title",
        "Original details",
        "Safety",
        "pending",
    )
    history = EditHistory(originator)

    history.checkpoint()
    originator.edit(
        "Second title",
        "Second details",
        "Security",
        "reviewed",
    )

    history.undo()

    history.checkpoint()
    originator.edit(
        "Third title",
        "Third details",
        "Other",
        "resolved",
    )

    assert history.redo() is False


def test_history_respects_snapshot_limit():
    originator = ReportOriginator(
        "Title 0",
        "Details",
        "Safety",
        "pending",
    )
    history = EditHistory(originator, limit=2)

    for number in range(1, 4):
        history.checkpoint()
        originator.edit(
            f"Title {number}",
            "Details",
            "Safety",
            "pending",
        )

    assert len(history._undo_stack) == 2


# ---------------------------------------------------------
# OBSERVER PATTERN
# ---------------------------------------------------------


def test_observer_receives_published_event():
    publisher = EventPublisher()
    observer = AdminNotificationObserver()

    publisher.subscribe(observer)
    publisher.publish(
        "report_created",
        {"report_id": 10, "title": "Safety concern"},
    )

    assert observer.notifications == [
        {
            "event": "report_created",
            "report_id": 10,
            "title": "Safety concern",
        }
    ]


def test_observer_does_not_receive_events_before_subscription():
    publisher = EventPublisher()
    observer = AdminNotificationObserver()

    publisher.publish("report_created", {"report_id": 1})

    assert observer.notifications == []


def test_duplicate_subscription_does_not_duplicate_notifications():
    publisher = EventPublisher()
    observer = AdminNotificationObserver()

    publisher.subscribe(observer)
    publisher.subscribe(observer)

    publisher.publish("report_created", {"report_id": 1})

    assert len(observer.notifications) == 1


def test_unsubscribe_stops_notifications():
    publisher = EventPublisher()
    observer = AdminNotificationObserver()

    publisher.subscribe(observer)
    publisher.unsubscribe(observer)
    publisher.publish("report_created", {"report_id": 1})

    assert observer.notifications == []


def test_unsubscribe_unknown_observer_is_safe():
    publisher = EventPublisher()
    observer = AdminNotificationObserver()

    publisher.unsubscribe(observer)

    assert observer.notifications == []


def test_notifications_property_returns_copy():
    publisher = EventPublisher()
    observer = AdminNotificationObserver()

    publisher.subscribe(observer)
    publisher.publish("report_created", {"report_id": 1})

    notifications = observer.notifications
    notifications.clear()

    assert len(observer.notifications) == 1


def test_publisher_can_notify_multiple_observers():
    publisher = EventPublisher()
    first_observer = AdminNotificationObserver()
    second_observer = AdminNotificationObserver()

    publisher.subscribe(first_observer)
    publisher.subscribe(second_observer)

    publisher.publish("report_updated", {"report_id": 5})

    assert len(first_observer.notifications) == 1
    assert len(second_observer.notifications) == 1


# ---------------------------------------------------------
# STRATEGY PATTERN
# ---------------------------------------------------------


def test_csv_export_returns_correct_content_and_mime_type():
    strategy = CSVExportStrategy()

    content, mime_type = strategy.export([
        {"name": "Coastal Rangers", "points": 12},
        {"name": "Harbor United", "points": 9},
    ])

    assert mime_type == "text/csv"

    rows = list(csv.DictReader(StringIO(content)))

    assert rows == [
        {"name": "Coastal Rangers", "points": "12"},
        {"name": "Harbor United", "points": "9"},
    ]


def test_csv_export_handles_empty_records():
    strategy = CSVExportStrategy()

    content, mime_type = strategy.export([])

    assert content == ""
    assert mime_type == "text/csv"


def test_json_export_returns_formatted_json():
    strategy = JSONExportStrategy()

    records = [
        {"name": "Coastal Rangers", "points": 12},
        {"name": "Harbor United", "points": 9},
    ]

    content, mime_type = strategy.export(records)

    assert mime_type == "application/json"
    assert json.loads(content) == records
    assert "\n" in content


def test_json_export_handles_empty_records():
    strategy = JSONExportStrategy()

    content, mime_type = strategy.export([])

    assert json.loads(content) == []
    assert mime_type == "application/json"


def test_export_context_uses_initial_strategy():
    context = ExportContext(CSVExportStrategy())

    content, mime_type = context.export([
        {"club": "Coastal Rangers"},
    ])

    assert mime_type == "text/csv"
    assert "Coastal Rangers" in content


def test_export_context_can_switch_strategy():
    context = ExportContext(CSVExportStrategy())

    context.set_strategy(JSONExportStrategy())

    content, mime_type = context.export([
        {"club": "Coastal Rangers"},
    ])

    assert mime_type == "application/json"
    assert json.loads(content) == [
        {"club": "Coastal Rangers"},
    ]
def test_memento_restores_photo_list():

    originator = ReportOriginator(

        "Match Incident",

        "Incident details",

        "Safety Concern",

        "pending",

        ["photo1.png", "photo2.png"],

    )
 
    snapshot = originator.save()
 
    originator.edit(

        "Match Incident",

        "Incident details",

        "Safety Concern",

        "pending",

        photos=["photo3.png"],

    )
 
    originator.restore(snapshot)
 
    assert originator.photos == ["photo1.png", "photo2.png"]
 
 
def test_photo_snapshot_is_independent():

    photos = ["photo1.png"]
 
    originator = ReportOriginator(

        "Incident",

        "Details",

        "Safety Concern",

        "pending",

        photos,

    )
 
    snapshot = originator.save()

    photos.append("photo2.png")
 
    originator.restore(snapshot)
 
    assert originator.photos == ["photo1.png"]
 
 
def test_photo_list_undo_and_redo():

    originator = ReportOriginator(

        "Incident",

        "Details",

        "Safety Concern",

        "pending",

        ["photo1.png"],

    )
 
    history = EditHistory(originator)

    history.checkpoint()
 
    originator.edit(

        "Incident",

        "Details",

        "Safety Concern",

        "pending",

        photos=["photo1.png", "photo2.png"],

    )
 
    assert history.undo() is True

    assert originator.photos == ["photo1.png"]
 
    assert history.redo() is True

    assert originator.photos == ["photo1.png", "photo2.png"]
 
 
def test_photo_property_returns_copy():

    originator = ReportOriginator(

        "Incident",

        "Details",

        "Safety Concern",

        "pending",

        ["photo1.png"],

    )
 
    photos = originator.photos

    photos.append("photo2.png")
 
    assert originator.photos == ["photo1.png"]

 

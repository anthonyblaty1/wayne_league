
"""Observer pattern for league report notifications."""

from typing import Protocol


class Observer(Protocol):
    """Interface implemented by notification subscribers."""

    def update(self, event: str, payload: dict[str, object]) -> None:
        """Receive a published application event."""


class EventPublisher:
    """Subject that publishes events to registered observers."""

    def __init__(self) -> None:
        """Initialize the observer collection."""
        self._observers: list[Observer] = []

    def subscribe(self, observer: Observer) -> None:
        """Register an observer if it is not already registered."""
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: Observer) -> None:
        """Remove a registered observer."""
        if observer in self._observers:
            self._observers.remove(observer)

    def publish(
        self,
        event: str,
        payload: dict[str, object],
    ) -> None:
        """Notify all registered observers."""
        for observer in tuple(self._observers):
            observer.update(event, payload)


class AdminNotificationObserver:
    """Observer that receives notifications for administrators."""

    def __init__(self) -> None:
        """Create an empty notification collection."""
        self._notifications: list[dict[str, object]] = []

    @property
    def notifications(self) -> list[dict[str, object]]:
        """Return a copy of the notification collection."""
        return [dict(item) for item in self._notifications]

    def update(
        self,
        event: str,
        payload: dict[str, object],
    ) -> None:
        """Store a notification received from the publisher."""
        self._notifications.append({
            "event": event,
            **payload,
        })

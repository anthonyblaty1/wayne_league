
"""Memento pattern for undoing and redoing match-report edits."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ReportMemento:
    """Immutable snapshot of a match report."""

    _title: str
    _details: str
    _category: str
    _status: str


class ReportOriginator:
    """Originator that owns report state and creates/restores snapshots."""

    def __init__(
        self,
        title: str,
        details: str,
        category: str,
        status: str,
    ) -> None:
        """Initialize the report state."""
        self._title = title
        self._details = details
        self._category = category
        self._status = status

    @property
    def state(self) -> dict[str, str]:
        """Return a copy of the current report state."""
        return {
            "title": self._title,
            "details": self._details,
            "category": self._category,
            "status": self._status,
        }

    def edit(
        self,
        title: str,
        details: str,
        category: str,
        status: str,
    ) -> None:
        """Replace the current report state."""
        self._title = title
        self._details = details
        self._category = category
        self._status = status

    def save(self) -> ReportMemento:
        """Create an immutable snapshot of the current state."""
        return ReportMemento(
            self._title,
            self._details,
            self._category,
            self._status,
        )

    def restore(self, snapshot: ReportMemento) -> None:
        """Restore state from a snapshot."""
        self._title = snapshot._title
        self._details = snapshot._details
        self._category = snapshot._category
        self._status = snapshot._status


class EditHistory:
    """Caretaker that stores snapshots without inspecting their contents."""

    def __init__(
        self,
        originator: ReportOriginator,
        limit: int = 20,
    ) -> None:
        """Initialize bounded undo and redo histories."""
        self._originator = originator
        self._limit = limit
        self._undo_stack: list[ReportMemento] = []
        self._redo_stack: list[ReportMemento] = []

    def checkpoint(self) -> None:
        """Save the current state before an edit."""
        self._undo_stack.append(self._originator.save())
        self._undo_stack = self._undo_stack[-self._limit:]
        self._redo_stack.clear()

    def undo(self) -> bool:
        """Restore the previous state if an undo is available."""
        if not self._undo_stack:
            return False

        self._redo_stack.append(self._originator.save())
        snapshot = self._undo_stack.pop()
        self._originator.restore(snapshot)
        return True

    def redo(self) -> bool:
        """Reapply the most recently undone state if available."""
        if not self._redo_stack:
            return False

        self._undo_stack.append(self._originator.save())
        snapshot = self._redo_stack.pop()
        self._originator.restore(snapshot)
        return True

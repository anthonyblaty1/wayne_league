"""Memento pattern for undoing and redoing match-report edits."""
 
from dataclasses import dataclass
 
 
@dataclass(frozen=True)

class ReportMemento:

    """Immutable snapshot of a match report."""
 
    _title: str

    _details: str

    _category: str

    _status: str

    _photos: tuple[str, ...] = ()
 
 
class ReportOriginator:

    """Originator that owns report state and creates/restores snapshots."""
 
    def __init__(

        self,

        title: str,

        details: str,

        category: str,

        status: str,

        photos: list[str] | None = None,

    ) -> None:

        self._title = title

        self._details = details

        self._category = category

        self._status = status

        self._photos = list(photos or [])
 
    @property

    def state(self) -> dict[str, str]:

        return {

            "title": self._title,

            "details": self._details,

            "category": self._category,

            "status": self._status,

        }
 
    @property

    def photos(self) -> list[str]:

        return self._photos.copy()
 
    def edit(

        self,

        title: str,

        details: str,

        category: str,

        status: str,

        photos: list[str] | None = None,

    ) -> None:

        self._title = title

        self._details = details

        self._category = category

        self._status = status
 
        if photos is not None:

            self._photos = list(photos)
 
    def save(self) -> ReportMemento:

        return ReportMemento(

            self._title,

            self._details,

            self._category,

            self._status,

            tuple(self._photos),

        )
 
    def restore(self, snapshot: ReportMemento) -> None:

        self._title = snapshot._title

        self._details = snapshot._details

        self._category = snapshot._category

        self._status = snapshot._status

        self._photos = list(snapshot._photos)
 
 
class EditHistory:

    """Caretaker that stores snapshots without inspecting their contents."""
 
    def __init__(

        self,

        originator: ReportOriginator,

        limit: int = 20,

    ) -> None:

        self._originator = originator

        self._limit = limit

        self._undo_stack: list[ReportMemento] = []

        self._redo_stack: list[ReportMemento] = []
 
    def checkpoint(self) -> None:

        self._undo_stack.append(self._originator.save())

        self._undo_stack = self._undo_stack[-self._limit:]

        self._redo_stack.clear()
 
    def undo(self) -> bool:

        if not self._undo_stack:

            return False
 
        self._redo_stack.append(self._originator.save())

        snapshot = self._undo_stack.pop()

        self._originator.restore(snapshot)

        return True
 
    def redo(self) -> bool:

        if not self._redo_stack:

            return False
 
        self._undo_stack.append(self._originator.save())

        snapshot = self._redo_stack.pop()

        self._originator.restore(snapshot)

        return True

 

        

   

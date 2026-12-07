
"""Strategy pattern for exporting league reports."""

import csv
import io
import json
from typing import Protocol


class ExportStrategy(Protocol):
    """Interface for report-export strategies."""

    def export(
        self,
        records: list[dict[str, object]],
    ) -> tuple[str, str]:
        """Export records and return content and MIME type."""


class CSVExportStrategy:
    """Export records as comma-separated values."""

    def export(
        self,
        records: list[dict[str, object]],
    ) -> tuple[str, str]:
        """Convert records to CSV text."""
        if not records:
            return "", "text/csv"

        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=list(records[0].keys()),
        )
        writer.writeheader()
        writer.writerows(records)

        return output.getvalue(), "text/csv"


class JSONExportStrategy:
    """Export records as JSON."""

    def export(
        self,
        records: list[dict[str, object]],
    ) -> tuple[str, str]:
        """Convert records to formatted JSON."""
        return (
            json.dumps(records, indent=2),
            "application/json",
        )


class ExportContext:
    """Context that delegates exporting to the selected strategy."""

    def __init__(self, strategy: ExportStrategy) -> None:
        """Set the initial export strategy."""
        self._strategy = strategy

    def set_strategy(self, strategy: ExportStrategy) -> None:
        """Replace the active export strategy."""
        self._strategy = strategy

    def export(
        self,
        records: list[dict[str, object]],
    ) -> tuple[str, str]:
        """Execute the active export strategy."""
        return self._strategy.export(records)

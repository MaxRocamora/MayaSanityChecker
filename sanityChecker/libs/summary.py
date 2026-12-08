# ----------------------------------------------------------------------------------------
# Maya Sanity Checker / Maximiliano Rocamora
# https://github.com/MaxRocamora/SanityChecker
# ----------------------------------------------------------------------------------------
"""Qt-free category summary aggregation helpers.

Failed node counts deduplicate reported node names as strings across checks in a
category without making Maya calls to resolve short/long paths.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from sanityChecker.libs.enums import SeverityLevels, Status

SUMMARY_SEVERITIES = (
    SeverityLevels.CRITICAL,
    SeverityLevels.HIGH,
    SeverityLevels.MODERATE,
)


@dataclass(frozen=True)
class CheckResultSnapshot:
    """Immutable snapshot of a check's execution, failure and flagged node names."""

    level: int
    failed_nodes: tuple[str, ...]
    has_run: bool = False
    has_failed: bool = False


@dataclass(frozen=True)
class CategorySummary:
    """Aggregated summary data for a single category."""

    failed_node_count: int
    failed_nodes: frozenset[str]
    severity_status: dict[SeverityLevels, Status]


def extract_node_names(nodes: Iterable) -> tuple[str, ...]:
    """Extract reported node name strings without invoking Maya."""
    names = []
    for node in nodes:
        name_attr = getattr(node, 'name', None)
        names.append(str(name_attr() if callable(name_attr) else node))
    return tuple(names)


def summarize_category(results: Iterable[CheckResultSnapshot]) -> CategorySummary:
    """Aggregate unique failed node names and severity statuses for a category.

    Node names are deduplicated by their reported string value across all checks
    in the category; no Maya scene queries are performed to resolve aliases or
    short/long paths.

    Args:
        results: Check execution snapshots belonging to one category.

    Returns:
        Aggregated CategorySummary for the category.
    """
    entries = tuple(results)
    failed_nodes = frozenset(
        node_name
        for entry in entries
        if entry.has_run
        for node_name in entry.failed_nodes
    )
    all_checks_run = bool(entries) and all(entry.has_run for entry in entries)
    severity_status = {
        severity: _severity_status(entries, severity, all_checks_run)
        for severity in SUMMARY_SEVERITIES
    }
    return CategorySummary(
        failed_node_count=len(failed_nodes),
        failed_nodes=failed_nodes,
        severity_status=severity_status,
    )


def _severity_status(
    entries: tuple[CheckResultSnapshot, ...],
    severity: SeverityLevels,
    all_checks_run: bool,
) -> Status:
    """Compute summary status for a single severity level."""
    level_entries = [entry for entry in entries if entry.level == severity.value]
    if any(
        entry.has_run and (entry.has_failed or entry.failed_nodes)
        for entry in level_entries
    ):
        return Status.FAIL
    if level_entries:
        return (
            Status.PASS
            if all(entry.has_run for entry in level_entries)
            else Status.STAND_BY
        )
    return Status.PASS if all_checks_run else Status.STAND_BY

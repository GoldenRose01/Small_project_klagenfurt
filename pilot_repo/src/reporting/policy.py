"""Visibility policy for reports."""

from collections.abc import Iterable
from .models import Report


def visible_reports(user_groups: Iterable[str], reports: list[Report]) -> list[Report]:
    """Return reports visible to a user with the given group memberships.

    Filters reports to only include those belonging to groups the user is a
    member of.
    """
    groups_set = set(user_groups)
    return [r for r in reports if r["group"] in groups_set]

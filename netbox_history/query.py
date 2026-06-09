"""
Shared changelog-search logic used by both the UI view and the REST API.

A single ``ObjectChange`` row may match in its ``prechange_data`` (the "before"
snapshot) or its ``postchange_data`` (the "after" snapshot), so both JSON
columns are searched and OR'd together.
"""
from django.db.models import Q

from core.models import ObjectChange


def search_changelog(user, content_type, field, value, match_mode='contains',
                     date_after=None, date_before=None):
    """
    Search ``ObjectChange`` snapshots for ``value`` in ``field``.

    Results are restricted to changelog records ``user`` is permitted to view
    (``core.view_objectchange``); a user without that permission gets an empty
    queryset. This matches how stock NetBox gates all changelog access.

    Args:
        user: The requesting ``User``; used to restrict the queryset.
        content_type: A ``ContentType`` instance identifying the changed object
            type to restrict the search to.
        field: The snapshot JSON key to search (e.g. ``"dns_name"``).
        value: The value to search for.
        match_mode: ``"exact"`` for an exact match, anything else
            (``"contains"`` / ``"partial"``) for a case-insensitive substring
            match.
        date_after: Optional ``date``; restrict to changes on/after this date.
        date_before: Optional ``date``; restrict to changes on/before this date.

    Returns:
        A ``QuerySet`` of matching ``ObjectChange`` rows, newest first.
    """
    lookup = 'exact' if match_mode == 'exact' else 'icontains'
    pre_filter = {f'prechange_data__{field}__{lookup}': value}
    post_filter = {f'postchange_data__{field}__{lookup}': value}

    qs = ObjectChange.objects.restrict(user, 'view').filter(
        changed_object_type=content_type
    ).filter(
        Q(**pre_filter) | Q(**post_filter)
    ).select_related('user', 'changed_object_type')

    if date_after:
        qs = qs.filter(time__date__gte=date_after)
    if date_before:
        qs = qs.filter(time__date__lte=date_before)

    return qs.order_by('-time')

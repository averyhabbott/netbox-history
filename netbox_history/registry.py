"""
Registry of changelog-searchable models and their snapshot-safe fields.

Keys are ``"<app_label>.<model_name>"`` strings. Values are lists of
``{'name': ..., 'label': ...}`` dicts describing fields that appear as direct
keys in the serialized JSON stored in ``ObjectChange.prechange_data`` /
``ObjectChange.postchange_data``.

Only simple string/choice fields are included. Foreign-key fields (which
serialize as integer IDs) and computed/method values are intentionally
excluded, since searching them by value is not meaningful.

To make a new object type searchable, add one entry here. Both the UI and the
REST API key off this registry.
"""

SEARCHABLE_FIELDS = {
    'ipam.ipaddress': [
        {'name': 'dns_name', 'label': 'DNS Name'},
        {'name': 'address', 'label': 'Address'},
        {'name': 'description', 'label': 'Description'},
        {'name': 'status', 'label': 'Status'},
        {'name': 'role', 'label': 'Role'},
    ],
    'ipam.prefix': [
        {'name': 'prefix', 'label': 'Prefix'},
        {'name': 'description', 'label': 'Description'},
        {'name': 'status', 'label': 'Status'},
    ],
    'dcim.device': [
        {'name': 'name', 'label': 'Name'},
        {'name': 'serial', 'label': 'Serial Number'},
        {'name': 'asset_tag', 'label': 'Asset Tag'},
        {'name': 'description', 'label': 'Description'},
        {'name': 'status', 'label': 'Status'},
    ],
    'dcim.site': [
        {'name': 'name', 'label': 'Name'},
        {'name': 'slug', 'label': 'Slug'},
        {'name': 'facility', 'label': 'Facility'},
        {'name': 'description', 'label': 'Description'},
        {'name': 'status', 'label': 'Status'},
    ],
}


def get_registry_key(model_name):
    """
    Resolve a case-insensitive model name (e.g. ``"IPAddress"`` or
    ``"ipaddress"``) to its ``"<app_label>.<model_name>"`` registry key.

    Returns ``None`` if the model is not in the registry.
    """
    target = model_name.lower()
    return next(
        (key for key in SEARCHABLE_FIELDS if key.split('.')[1] == target),
        None,
    )


def get_field_names(registry_key):
    """Return the set of valid field names for a registry key."""
    return {f['name'] for f in SEARCHABLE_FIELDS.get(registry_key, [])}

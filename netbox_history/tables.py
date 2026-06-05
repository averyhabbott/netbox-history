import django_tables2 as tables

from core.tables import ObjectChangeTable

PLACEHOLDER = '—'  # em dash


class ChangelogSearchResultTable(ObjectChangeTable):
    """
    Extends NetBox's ``ObjectChangeTable`` with two columns that surface the
    searched field's value from the before/after JSON snapshots.

    The column *names* are static (``pre_value`` / ``post_value``) so that
    ``render_*`` methods resolve, while their *labels* are set dynamically in
    ``__init__`` to reflect the searched field.
    """

    pre_value = tables.Column(
        verbose_name='Value (before)',
        orderable=False,
        empty_values=(),  # force render_pre_value() even when no attr exists
    )
    post_value = tables.Column(
        verbose_name='Value (after)',
        orderable=False,
        empty_values=(),
    )

    class Meta(ObjectChangeTable.Meta):
        fields = (
            'time', 'user_name', 'action', 'changed_object_type',
            'object_repr', 'pre_value', 'post_value', 'request_id',
        )
        default_columns = (
            'time', 'user_name', 'action', 'changed_object_type',
            'object_repr', 'pre_value', 'post_value',
        )

    def __init__(self, *args, searched_field=None, **kwargs):
        self.searched_field = searched_field
        super().__init__(*args, **kwargs)
        if searched_field:
            self.columns['pre_value'].column.verbose_name = f'{searched_field} (before)'
            self.columns['post_value'].column.verbose_name = f'{searched_field} (after)'

    def _snapshot_value(self, snapshot):
        if not snapshot or not self.searched_field:
            return PLACEHOLDER
        value = snapshot.get(self.searched_field)
        return PLACEHOLDER if value in (None, '') else value

    def render_pre_value(self, record):
        return self._snapshot_value(record.prechange_data)

    def render_post_value(self, record):
        return self._snapshot_value(record.postchange_data)

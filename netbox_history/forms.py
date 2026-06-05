from django import forms
from django.contrib.contenttypes.models import ContentType
from django.db.models import Q

from utilities.forms.fields import ContentTypeChoiceField

from .registry import SEARCHABLE_FIELDS, get_field_names

MATCH_MODE_CHOICES = [
    ('contains', 'Contains'),
    ('exact', 'Exact'),
]


def _searchable_content_types_q():
    """Build a Q object selecting only the ContentTypes in the registry."""
    q = Q(pk__in=[])
    for key in SEARCHABLE_FIELDS:
        app_label, model = key.split('.')
        q |= Q(app_label=app_label, model=model)
    return q


def _all_field_choices():
    """Union of every (name, label) across the registry, de-duplicated by name."""
    seen = {}
    for fields in SEARCHABLE_FIELDS.values():
        for field in fields:
            seen.setdefault(field['name'], field['label'])
    return [(name, label) for name, label in seen.items()]


class HistorySearchForm(forms.Form):
    object_type = ContentTypeChoiceField(
        label='Object Type',
        queryset=ContentType.objects.filter(_searchable_content_types_q()),
    )
    field = forms.ChoiceField(
        label='Field',
        choices=_all_field_choices,
    )
    value = forms.CharField(
        label='Value',
    )
    match_mode = forms.ChoiceField(
        label='Match Mode',
        choices=MATCH_MODE_CHOICES,
        initial='contains',
    )
    date_after = forms.DateField(
        label='Changed After',
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'}),
    )
    date_before = forms.DateField(
        label='Changed Before',
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Narrow the field choices to the selected object type, when one is bound.
        registry_key = self._bound_registry_key()
        if registry_key:
            self.fields['field'].choices = [
                (f['name'], f['label']) for f in SEARCHABLE_FIELDS[registry_key]
            ]

    def _bound_registry_key(self):
        """Resolve the submitted object_type to a registry key, if valid."""
        if not self.is_bound:
            return None
        ct_id = self.data.get('object_type')
        if not ct_id:
            return None
        try:
            ct = ContentType.objects.get(pk=ct_id)
        except (ContentType.DoesNotExist, ValueError, TypeError):
            return None
        key = f'{ct.app_label}.{ct.model}'
        return key if key in SEARCHABLE_FIELDS else None

    def clean(self):
        cleaned = super().clean()
        object_type = cleaned.get('object_type')
        field = cleaned.get('field')
        if object_type and field:
            key = f'{object_type.app_label}.{object_type.model}'
            if key not in SEARCHABLE_FIELDS:
                self.add_error('object_type', 'This object type is not searchable.')
            elif field not in get_field_names(key):
                self.add_error('field', 'This field is not searchable for the selected object type.')
        return cleaned

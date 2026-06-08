from django import forms
from django.contrib.contenttypes.models import ContentType
from django.db.models import Q

from utilities.forms.fields import ContentTypeChoiceField
from utilities.forms.utils import get_field_value
from utilities.forms.widgets import HTMXSelect

from .registry import SEARCHABLE_FIELDS, get_field_names

MATCH_MODE_CHOICES = [
    ('contains', 'Contains'),
    ('exact', 'Exact'),
]

# Placeholder shown in the Field dropdown until an object type is selected.
FIELD_PLACEHOLDER = [('', '--- Select an object type first ---')]


def _searchable_content_types_q():
    """Build a Q object selecting only the ContentTypes in the registry."""
    q = Q(pk__in=[])
    for key in SEARCHABLE_FIELDS:
        app_label, model = key.split('.')
        q |= Q(app_label=app_label, model=model)
    return q


class HistorySearchForm(forms.Form):
    object_type = ContentTypeChoiceField(
        label='Object Type',
        queryset=ContentType.objects.filter(_searchable_content_types_q()),
        # Re-render the form when the type changes so `field` repopulates.
        widget=HTMXSelect(),
    )
    field = forms.ChoiceField(
        label='Field',
        # Choices are populated in __init__ based on the selected object_type.
        choices=FIELD_PLACEHOLDER,
    )
    value = forms.CharField(
        label='Value',
        help_text='Case-insensitive substring match unless "Exact" is selected.',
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
        # Narrow the field choices to the selected object type. This runs on
        # the HTMX re-render (object_type submitted as `initial`) and on a real
        # bound submission, so the Field dropdown always matches the type.
        registry_key = self._selected_registry_key()
        if registry_key:
            self.fields['field'].choices = [
                (f['name'], f['label']) for f in SEARCHABLE_FIELDS[registry_key]
            ]
        else:
            self.fields['field'].choices = FIELD_PLACEHOLDER

    def _selected_registry_key(self):
        """Resolve the currently selected object_type to a registry key, if valid."""
        ct_id = get_field_value(self, 'object_type')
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

        date_after = cleaned.get('date_after')
        date_before = cleaned.get('date_before')
        if date_after and date_before and date_after > date_before:
            self.add_error('date_before', '"Changed Before" must be on or after "Changed After".')

        return cleaned

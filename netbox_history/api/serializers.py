from django.contrib.contenttypes.models import ContentType
from rest_framework import serializers

from core.api.serializers import ObjectChangeSerializer

from ..registry import get_field_names, get_registry_key


class HistoryQuerySerializer(serializers.Serializer):
    field = serializers.CharField()
    match_type = serializers.ChoiceField(choices=['partial', 'exact'])
    search_text = serializers.CharField()


class HistorySearchRequestSerializer(serializers.Serializer):
    """Validates a changelog-search request body."""

    model = serializers.CharField()
    query = HistoryQuerySerializer()
    max_results = serializers.IntegerField(default=100, min_value=1, max_value=1000)
    search_history_days = serializers.IntegerField(required=False, min_value=1)

    def validate(self, data):
        registry_key = get_registry_key(data['model'])
        if registry_key is None:
            raise serializers.ValidationError(
                {'model': f"'{data['model']}' is not a searchable model."}
            )

        field = data['query']['field']
        if field not in get_field_names(registry_key):
            raise serializers.ValidationError(
                {'query': {'field': f"'{field}' is not searchable for model '{data['model']}'."}}
            )

        app_label, model_name = registry_key.split('.')
        # Resolve and stash the ContentType for the view (underscore = internal).
        data['_content_type'] = ContentType.objects.get(
            app_label=app_label, model=model_name
        )
        return data


class HistorySearchResultSerializer(ObjectChangeSerializer):
    """
    Extends the core ObjectChange serializer with the searched field's value
    pulled out of each snapshot. The searched field name is supplied via the
    serializer ``context['searched_field']``.
    """

    matched_field = serializers.SerializerMethodField()
    prechange_value = serializers.SerializerMethodField()
    postchange_value = serializers.SerializerMethodField()

    class Meta(ObjectChangeSerializer.Meta):
        fields = ObjectChangeSerializer.Meta.fields + [
            'matched_field', 'prechange_value', 'postchange_value',
        ]

    def _searched_field(self):
        return self.context.get('searched_field')

    def get_matched_field(self, obj):
        return self._searched_field()

    def _snapshot_value(self, snapshot):
        field = self._searched_field()
        if not snapshot or not field:
            return None
        return snapshot.get(field)

    def get_prechange_value(self, obj):
        return self._snapshot_value(obj.prechange_data)

    def get_postchange_value(self, obj):
        return self._snapshot_value(obj.postchange_data)

from datetime import timedelta

from django.apps import apps
from django.urls import reverse
from django.utils import timezone
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from ..query import search_changelog
from ..registry import SEARCHABLE_FIELDS, get_registry_key
from .serializers import HistorySearchRequestSerializer, HistorySearchResultSerializer

MATCH_TYPES = ['partial', 'exact']


class HasObjectChangePermission(BasePermission):
    """Require ``core.view_objectchange`` — the same gate NetBox uses for the changelog."""

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user and user.is_authenticated and user.has_perm('core.view_objectchange')
        )


def _model_payload(request, registry_key):
    app_label, model_name = registry_key.split('.')
    model_class = apps.get_model(app_label, model_name)
    return {
        'model': model_class.__name__,
        'app_label': app_label,
        'model_name': model_name,
        'url': request.build_absolute_uri(
            reverse(
                'plugins-api:netbox_history-api:model-detail',
                kwargs={'model': model_class.__name__},
            )
        ),
    }


class ModelListAPIView(APIView):
    """List every changelog-searchable model in the registry."""

    permission_classes = [HasObjectChangePermission]

    def get(self, request):
        results = [
            _model_payload(request, key) for key in SEARCHABLE_FIELDS
        ]
        return Response(results)


class ModelDetailAPIView(APIView):
    """Return the searchable field structure for a single model."""

    permission_classes = [HasObjectChangePermission]

    def get(self, request, model):
        registry_key = get_registry_key(model)
        if registry_key is None:
            return Response({'detail': 'Not found.'}, status=404)

        payload = _model_payload(request, registry_key)
        payload['fields'] = SEARCHABLE_FIELDS[registry_key]
        payload['match_types'] = MATCH_TYPES
        return Response(payload)


class HistorySearchAPIView(APIView):
    """Execute a changelog-snapshot search."""

    permission_classes = [HasObjectChangePermission]

    def post(self, request):
        req = HistorySearchRequestSerializer(data=request.data)
        req.is_valid(raise_exception=True)
        data = req.validated_data
        query = data['query']

        date_after = None
        if data.get('search_history_days'):
            date_after = (timezone.now() - timedelta(days=data['search_history_days'])).date()

        qs = search_changelog(
            request.user,
            content_type=data['_content_type'],
            field=query['field'],
            value=query['search_text'],
            match_mode=query['match_type'],  # 'partial' falls through to icontains
            date_after=date_after,
        )[:data['max_results']]

        serializer = HistorySearchResultSerializer(
            qs, many=True,
            context={'request': request, 'searched_field': query['field']},
        )
        return Response(serializer.data)

"""
Permission tests for netbox-history.

The plugin must gate all changelog access behind ``core.view_objectchange`` —
the same permission NetBox itself requires to view the changelog. A user
without it must get no results (and a 403 from the views); a user with it must
get results.
"""
import uuid

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from core.models import ObjectChange
from users.models import ObjectPermission

from netbox_history.query import search_changelog

User = get_user_model()

DNS_NAME = 'host.example.com'


class HistoryPermissionTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ipaddress_ct = ContentType.objects.get(app_label='ipam', model='ipaddress')

        # A changelog record for an IP address, searchable by its dns_name.
        ObjectChange.objects.create(
            user_name='someone',
            request_id=uuid.uuid4(),
            action='update',
            changed_object_type=cls.ipaddress_ct,
            changed_object_id=1,
            object_repr='192.0.2.1/24',
            prechange_data={'dns_name': 'old.example.com'},
            postchange_data={'dns_name': DNS_NAME},
        )

    def setUp(self):
        # A plain (non-superuser) user with no permissions by default.
        self.user = User.objects.create_user(username='tester', password='pass')

    def _grant_objectchange_view(self):
        obj_perm = ObjectPermission(name='View changelog', actions=['view'])
        obj_perm.save()
        obj_perm.users.add(self.user)
        obj_perm.object_types.add(ContentType.objects.get_for_model(ObjectChange))

    # --- data layer -------------------------------------------------------

    def test_search_changelog_denied_without_permission(self):
        qs = search_changelog(self.user, self.ipaddress_ct, 'dns_name', DNS_NAME)
        self.assertEqual(qs.count(), 0)

    def test_search_changelog_allowed_with_permission(self):
        self._grant_objectchange_view()
        qs = search_changelog(self.user, self.ipaddress_ct, 'dns_name', DNS_NAME)
        self.assertEqual(qs.count(), 1)

    # --- UI view ----------------------------------------------------------

    def test_ui_search_forbidden_without_permission(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('plugins:netbox_history:search'))
        self.assertEqual(response.status_code, 403)

    def test_ui_search_allowed_with_permission(self):
        self._grant_objectchange_view()
        self.client.force_login(self.user)
        response = self.client.get(
            reverse('plugins:netbox_history:search'),
            {
                '_search': '1',
                'object_type': self.ipaddress_ct.pk,
                'field': 'dns_name',
                'value': DNS_NAME,
                'match_mode': 'contains',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['result_count'], 1)

    # --- REST API ---------------------------------------------------------

    def _search_payload(self):
        return {
            'model': 'IPAddress',
            'query': {
                'field': 'dns_name',
                'match_type': 'partial',
                'search_text': DNS_NAME,
            },
        }

    def test_api_search_forbidden_without_permission(self):
        client = APIClient()
        client.force_authenticate(user=self.user)
        response = client.post(
            reverse('plugins-api:netbox_history-api:search'),
            self._search_payload(),
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_api_search_allowed_with_permission(self):
        self._grant_objectchange_view()
        client = APIClient()
        client.force_authenticate(user=self.user)
        response = client.post(
            reverse('plugins-api:netbox_history-api:search'),
            self._search_payload(),
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['postchange_value'], DNS_NAME)

    def test_api_model_list_forbidden_without_permission(self):
        client = APIClient()
        client.force_authenticate(user=self.user)
        response = client.get(reverse('plugins-api:netbox_history-api:model-list'))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_api_model_detail_forbidden_without_permission(self):
        client = APIClient()
        client.force_authenticate(user=self.user)
        response = client.get(
            reverse(
                'plugins-api:netbox_history-api:model-detail',
                kwargs={'model': 'IPAddress'},
            )
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_api_model_list_allowed_with_permission(self):
        self._grant_objectchange_view()
        client = APIClient()
        client.force_authenticate(user=self.user)
        response = client.get(reverse('plugins-api:netbox_history-api:model-list'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

from django.urls import path

from netbox.api.routers import NetBoxRouter

from .views import HistorySearchAPIView, ModelDetailAPIView, ModelListAPIView

# NOTE: The plugin loader wraps these patterns in the 'netbox_history-api'
# namespace, so no module-level app_name is needed here.
router = NetBoxRouter()

urlpatterns = router.urls + [
    path('models/', ModelListAPIView.as_view(), name='model-list'),
    path('models/<str:model>/', ModelDetailAPIView.as_view(), name='model-detail'),
    path('search/', HistorySearchAPIView.as_view(), name='search'),
]

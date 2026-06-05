from django.urls import path

from .views import HistorySearchView

urlpatterns = [
    path('search/', HistorySearchView.as_view(), name='search'),
]

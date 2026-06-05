from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render
from django.views import View

from .forms import HistorySearchForm
from .query import search_changelog
from .tables import ChangelogSearchResultTable

TEMPLATE = 'netbox_history/search.html'


class HistorySearchView(LoginRequiredMixin, View):
    """
    Interactive changelog-snapshot search.

    The form is submitted via GET so that result pagination and shareable URLs
    work with ``table.configure()``. A search is executed only once the form's
    required fields are present and valid.
    """

    def get(self, request):
        # Treat the form as submitted only when search params are present.
        submitted = bool(request.GET.get('value'))
        form = HistorySearchForm(request.GET or None) if submitted else HistorySearchForm()

        table = None
        result_count = None

        if submitted and form.is_valid():
            qs = search_changelog(
                content_type=form.cleaned_data['object_type'],
                field=form.cleaned_data['field'],
                value=form.cleaned_data['value'],
                match_mode=form.cleaned_data['match_mode'],
                date_after=form.cleaned_data.get('date_after'),
                date_before=form.cleaned_data.get('date_before'),
            )
            result_count = qs.count()
            table = ChangelogSearchResultTable(
                qs, searched_field=form.cleaned_data['field']
            )
            table.configure(request)

        return render(request, TEMPLATE, {
            'form': form,
            'table': table,
            'result_count': result_count,
        })

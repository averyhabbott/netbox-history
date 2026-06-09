from django.shortcuts import render
from django.views import View

from core.models import ObjectChange
from utilities.htmx import htmx_partial
from utilities.querydict import normalize_querydict
from utilities.views import ObjectPermissionRequiredMixin

from .forms import HistorySearchForm
from .query import search_changelog
from .tables import ChangelogSearchResultTable

TEMPLATE = 'netbox_history/search.html'
FIELDS_PARTIAL = 'netbox_history/_search_fields.html'


class HistorySearchView(ObjectPermissionRequiredMixin, View):
    """
    Interactive changelog-snapshot search.

    Gated behind ``core.view_objectchange`` (the same permission NetBox requires
    to view the changelog); users without it get a 403.

    The form is submitted via GET so that result pagination and shareable URLs
    work with ``table.configure()``. A search runs only when the Search button
    (``_search``) is submitted; changing the object type fires an HTMX request
    that merely re-renders the form so the dependent Field dropdown updates.
    """

    queryset = ObjectChange.objects.all()

    def get_required_permission(self):
        return 'core.view_objectchange'

    def get(self, request):
        # HTMX dependent-field refresh: rebuild the form (unbound, via initial)
        # so HistorySearchForm.__init__ recomputes the Field choices for the
        # newly-selected object type, and return only the fields partial.
        if htmx_partial(request):
            form = HistorySearchForm(initial=normalize_querydict(request.GET))
            return render(request, FIELDS_PARTIAL, {'form': form})

        # A real search only when the Search button was used. That button lives
        # outside #form_fields, so HTMX field-refresh GETs never carry it.
        submitted = '_search' in request.GET
        form = HistorySearchForm(request.GET or None) if submitted else HistorySearchForm()

        table = None
        result_count = None

        if submitted and form.is_valid():
            qs = search_changelog(
                request.user,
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
            # NOTE: the inherited `object_repr` column resolves each row's
            # `changed_object` GenericForeignKey (a per-row lookup for live
            # objects). This is inherent to ObjectChangeTable and bounded by
            # pagination, so it's left as-is.
            table.configure(request)

        return render(request, TEMPLATE, {
            'form': form,
            'table': table,
            'result_count': result_count,
        })

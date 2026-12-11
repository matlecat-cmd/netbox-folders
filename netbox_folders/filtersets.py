import django_filters
from django.contrib.contenttypes.models import ContentType
from django.db.models import Q
from django.utils.translation import gettext as _

from netbox.filtersets import NetBoxModelFilterSet
from utilities.filters import MultiValueContentTypeFilter
from utilities.filtersets import register_filterset

from .models import Document, DocumentType, Folder

__all__ = (
    'DocumentTypeFilterSet',
    'DocumentFilterSet',
    'FolderFilterSet',
)


@register_filterset
class DocumentTypeFilterSet(NetBoxModelFilterSet):

    class Meta:
        model = DocumentType
        fields = ('id', 'name', 'slug', 'description')

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        return queryset.filter(Q(name__icontains=value) | Q(description__icontains=value))


@register_filterset
class FolderFilterSet(NetBoxModelFilterSet):
    assigned_object_type = MultiValueContentTypeFilter()
    assigned_object_type_id = django_filters.ModelMultipleChoiceFilter(
        queryset=ContentType.objects.all(),
        distinct=False,
    )
    parent_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Folder.objects.all(),
        distinct=False,
        label=_('Parent folder (ID)'),
    )
    is_root = django_filters.BooleanFilter(
        field_name='parent',
        lookup_expr='isnull',
        label=_('Root folders only'),
    )

    class Meta:
        model = Folder
        fields = ('id', 'assigned_object_type_id', 'assigned_object_id', 'name', 'description')

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        return queryset.filter(
            Q(name__icontains=value) |
            Q(description__icontains=value) |
            Q(comments__icontains=value)
        )


@register_filterset
class DocumentFilterSet(NetBoxModelFilterSet):
    document_type_id = django_filters.ModelMultipleChoiceFilter(
        queryset=DocumentType.objects.all(),
        distinct=False,
        label=_('Document type (ID)'),
    )
    document_type = django_filters.ModelMultipleChoiceFilter(
        field_name='document_type__slug',
        queryset=DocumentType.objects.all(),
        to_field_name='slug',
        distinct=False,
        label=_('Document type (slug)'),
    )
    folder_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Folder.objects.all(),
        distinct=False,
        label=_('Folder (ID)'),
    )
    assigned_object_type_id = django_filters.ModelMultipleChoiceFilter(
        field_name='folder__assigned_object_type',
        queryset=ContentType.objects.all(),
        distinct=False,
        label=_('Object type (ID)'),
    )
    assigned_object_id = django_filters.NumberFilter(
        field_name='folder__assigned_object_id',
        label=_('Object (ID)'),
    )
    date = django_filters.DateFromToRangeFilter()
    year = django_filters.NumberFilter(
        method='filter_year',
        label=_('Year'),
    )

    class Meta:
        model = Document
        fields = ('id', 'name', 'description', 'size')

    def filter_year(self, queryset, name, value):
        return queryset.filter(date__year=value)

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        return queryset.filter(
            Q(name__icontains=value) |
            Q(file__icontains=value) |
            Q(description__icontains=value) |
            Q(comments__icontains=value)
        )

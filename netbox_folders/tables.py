import django_tables2 as tables
from django.template.defaultfilters import filesizeformat
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from netbox.tables import NetBoxTable, columns

from .models import Document, DocumentType, Folder

__all__ = (
    'DocumentTypeTable',
    'DocumentTable',
    'FolderTable',
)


class DocumentTypeTable(NetBoxTable):
    name = tables.Column(
        verbose_name=_('Name'),
        linkify=True,
    )
    document_count = columns.LinkedCountColumn(
        viewname='plugins:netbox_folders:document_list',
        url_params={'document_type_id': 'pk'},
        verbose_name=_('Documents'),
    )
    tags = columns.TagColumn(
        url_name='plugins:netbox_folders:documenttype_list',
    )

    class Meta(NetBoxTable.Meta):
        model = DocumentType
        fields = ('pk', 'id', 'name', 'slug', 'document_count', 'description', 'tags', 'created', 'last_updated')
        default_columns = ('name', 'document_count', 'description')


class FolderTable(NetBoxTable):
    name = tables.Column(
        verbose_name=_('Name'),
        linkify=True,
    )
    path = tables.Column(
        verbose_name=_('Path'),
        orderable=False,
        linkify=True,
        accessor='path',
    )
    assigned_object_type = columns.ContentTypeColumn(
        verbose_name=_('Object type'),
    )
    assigned_object = tables.Column(
        verbose_name=_('Object'),
        linkify=True,
        orderable=False,
    )
    parent = tables.Column(
        verbose_name=_('Parent folder'),
        linkify=True,
        accessor='parent__name',
    )
    document_count = columns.LinkedCountColumn(
        viewname='plugins:netbox_folders:document_list',
        url_params={'folder_id': 'pk'},
        verbose_name=_('Documents'),
    )
    tags = columns.TagColumn(
        url_name='plugins:netbox_folders:folder_list',
    )

    class Meta(NetBoxTable.Meta):
        model = Folder
        fields = (
            'pk', 'id', 'name', 'path', 'assigned_object_type', 'assigned_object', 'parent', 'document_count',
            'description', 'tags', 'created', 'last_updated',
        )
        default_columns = ('name', 'assigned_object', 'parent', 'document_count', 'description')


class DocumentTable(NetBoxTable):
    name = tables.Column(
        verbose_name=_('Name'),
        linkify=True,
    )
    document_type = tables.Column(
        verbose_name=_('Folder template'),
        linkify=True,
    )
    folder = tables.Column(
        verbose_name=_('Folder'),
        linkify=True,
        accessor='folder__name',
    )
    assigned_object = tables.Column(
        verbose_name=_('Object'),
        linkify=True,
        orderable=False,
    )
    date = columns.DateColumn(
        verbose_name=_('Date'),
    )
    filename = tables.Column(
        verbose_name=_('File'),
        orderable=False,
        linkify=lambda record: reverse('plugins:netbox_folders:document_download', args=[record.pk]),
    )
    size = tables.Column(
        verbose_name=_('Size'),
    )
    tags = columns.TagColumn(
        url_name='plugins:netbox_folders:document_list',
    )

    class Meta(NetBoxTable.Meta):
        model = Document
        fields = (
            'pk', 'id', 'name', 'document_type', 'folder', 'assigned_object', 'date', 'filename', 'size', 'description',
            'tags',
            'created', 'last_updated',
        )
        default_columns = (
            'name', 'document_type', 'assigned_object', 'folder', 'date', 'filename', 'size', 'description',
        )

    def render_size(self, value):
        return filesizeformat(value)

    def value_size(self, value):
        return value

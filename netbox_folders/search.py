from netbox.search import SearchIndex, register_search

from .models import Document, DocumentType, Folder


@register_search
class DocumentTypeIndex(SearchIndex):
    model = DocumentType
    fields = (
        ('name', 100),
        ('slug', 110),
        ('description', 500),
        ('comments', 5000),
    )
    display_attrs = ('description',)


@register_search
class FolderIndex(SearchIndex):
    model = Folder
    fields = (
        ('name', 100),
        ('description', 500),
        ('comments', 5000),
    )
    display_attrs = ('description',)


@register_search
class DocumentIndex(SearchIndex):
    model = Document
    fields = (
        ('name', 100),
        ('description', 500),
        ('comments', 5000),
    )
    display_attrs = ('folder', 'date', 'description')

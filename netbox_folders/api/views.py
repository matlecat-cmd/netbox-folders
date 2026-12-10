from netbox.api.viewsets import NetBoxModelViewSet
from utilities.query import count_related

from .. import filtersets
from ..models import Document, Folder
from .serializers import DocumentSerializer, FolderSerializer


class FolderViewSet(NetBoxModelViewSet):
    queryset = Folder.objects.annotate(document_count=count_related(Document, 'folder'))
    serializer_class = FolderSerializer
    filterset_class = filtersets.FolderFilterSet


class DocumentViewSet(NetBoxModelViewSet):
    queryset = Document.objects.all()
    serializer_class = DocumentSerializer
    filterset_class = filtersets.DocumentFilterSet

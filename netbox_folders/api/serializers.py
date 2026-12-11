
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone
from rest_framework import serializers
from rest_framework.utils import html

from core.models import ObjectType
from netbox.api.fields import ContentTypeField
from netbox.api.gfk_fields import GFKSerializerField
from netbox.api.serializers import NetBoxModelSerializer

from ..filing import find_month_folder, get_assigned_object, get_or_create_month_folder
from ..models import Document, DocumentType, Folder

__all__ = (
    'DocumentTypeSerializer',
    'DocumentSerializer',
    'FolderSerializer',
)


class DocumentTypeSerializer(NetBoxModelSerializer):
    document_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = DocumentType
        fields = (
            'id', 'url', 'display_url', 'display', 'name', 'slug', 'description', 'comments', 'document_count',
            'tags', 'custom_fields', 'created', 'last_updated',
        )
        brief_fields = ('id', 'url', 'display', 'name', 'slug', 'description')


class FolderSerializer(NetBoxModelSerializer):
    assigned_object_type = ContentTypeField(
        queryset=ObjectType.objects.all(),
    )
    assigned_object = GFKSerializerField(read_only=True, allow_missing_serializer=True)
    path = serializers.CharField(read_only=True)
    document_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Folder
        fields = (
            'id', 'url', 'display_url', 'display', 'assigned_object_type', 'assigned_object_id', 'assigned_object',
            'parent', 'name', 'path', 'description', 'comments', 'document_count', 'tags', 'custom_fields',
            'created', 'last_updated',
        )
        brief_fields = ('id', 'url', 'display', 'name', 'description')

    def validate(self, data):
        if 'assigned_object_type' in data and 'assigned_object_id' in data:
            try:
                data['assigned_object_type'].get_object_for_this_type(id=data['assigned_object_id'])
            except ObjectDoesNotExist:
                raise serializers.ValidationError(
                    f"Invalid assigned_object: {data['assigned_object_type']} ID {data['assigned_object_id']}"
                )
        return super().validate(data)


# Champ "parent" auto-référencé (déclaré après la classe pour pouvoir pointer sur elle-même)
FolderSerializer._declared_fields['parent'] = FolderSerializer(nested=True, required=False, allow_null=True)


class DocumentSerializer(NetBoxModelSerializer):
    """
    "folder" est facultatif : sans dossier, fournir assigned_object_type + assigned_object_id et le document est
    rangé dans "[<document_type> /] <année> / <mois>" (mois courant par défaut, ou filing_year / filing_month).
    """
    folder = FolderSerializer(nested=True, required=False)
    document_type = DocumentTypeSerializer(nested=True, required=False, allow_null=True)
    assigned_object_type = ContentTypeField(queryset=ObjectType.objects.all(), required=False, write_only=True)
    assigned_object_id = serializers.IntegerField(required=False, write_only=True)
    filing_year = serializers.IntegerField(required=False, write_only=True, min_value=1900, max_value=2999)
    filing_month = serializers.IntegerField(required=False, write_only=True, min_value=1, max_value=12)
    file = serializers.FileField(use_url=False)
    size = serializers.IntegerField(read_only=True)
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = (
            'id', 'url', 'display_url', 'display', 'folder', 'document_type', 'assigned_object_type',
            'assigned_object_id',
            'filing_year', 'filing_month', 'name', 'file', 'size', 'download_url', 'date',
            'description', 'comments', 'tags', 'custom_fields', 'created', 'last_updated',
        )
        brief_fields = ('id', 'url', 'display', 'name', 'document_type', 'date', 'description')

    def get_fields(self):
        fields = super().get_fields()
        # En multipart (envoi de fichier), accepter un simple ID pour "folder" et "document_type" :
        # curl -F folder=12 -F file=@cr.pdf
        for field_name in ('folder', 'document_type'):
            field = fields[field_name]
            field.get_value = self._multipart_get_value(field_name, field.get_value)
        return fields

    @staticmethod
    def _multipart_get_value(field_name, default_get_value):
        def get_value(dictionary):
            if html.is_html_input(dictionary) and field_name in dictionary:
                return dictionary.get(field_name)
            return default_get_value(dictionary)
        return get_value

    def validate(self, data):
        object_type = data.pop('assigned_object_type', None)
        object_id = data.pop('assigned_object_id', None)
        today = timezone.localdate()
        year = data.pop('filing_year', None) or today.year
        month = data.pop('filing_month', None) or today.month
        if not data.get('folder') and not (self.instance and self.partial):
            if not (object_type and object_id):
                raise serializers.ValidationError({
                    'folder': 'Provide a folder, or assigned_object_type and assigned_object_id for automatic filing.'
                })
            request = self.context.get('request')
            user = getattr(request, 'user', None)
            if get_assigned_object(object_type, object_id, user) is None:
                raise serializers.ValidationError({
                    'assigned_object_id': f'Invalid assigned_object: {object_type} ID {object_id}'
                })
            document_type = data.get('document_type')
            if user is not None and find_month_folder(object_type, object_id, year, month, document_type) is None \
                    and not user.has_perm('netbox_folders.add_folder'):
                raise serializers.ValidationError({
                    'folder': 'This month has no folder yet and you are not allowed to create folders.'
                })
            data['folder'] = get_or_create_month_folder(
                object_type, object_id, year, month, user, document_type=document_type,
            )
        return super().validate(data)

    def get_download_url(self, obj) -> str:
        from django.urls import reverse
        url = reverse('plugins:netbox_folders:document_download', args=[obj.pk])
        request = self.context.get('request')
        return request.build_absolute_uri(url) if request else url

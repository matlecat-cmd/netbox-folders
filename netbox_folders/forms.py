
from django import forms
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone
from django.utils.dates import MONTHS
from django.utils.translation import gettext_lazy as _

from netbox.forms import NetBoxModelBulkEditForm, NetBoxModelFilterSetForm, NetBoxModelForm
from utilities.forms.fields import (
    CommentField, DynamicModelChoiceField, DynamicModelMultipleChoiceField, SlugField, TagFilterField,
)
from utilities.forms.rendering import FieldSet
from utilities.forms.widgets import DatePicker

from netbox.context import current_request

from .filing import find_month_folder, get_assigned_object, get_or_create_month_folder
from .models import Document, DocumentType, Folder

__all__ = (
    'DocumentTypeFilterForm',
    'DocumentTypeForm',
    'DocumentBulkEditForm',
    'DocumentFilterForm',
    'DocumentForm',
    'FolderFilterForm',
    'FolderForm',
)


class FolderForm(NetBoxModelForm):
    """
    Le dossier est toujours créé depuis l'onglet "Dossiers" d'un objet : le type et l'ID de l'objet arrivent en
    champs cachés (même principe que les entrées de journal natives).
    """
    parent = DynamicModelChoiceField(
        label=_('Parent folder'),
        queryset=Folder.objects.all(),
        required=False,
        query_params={
            'assigned_object_type_id': '$assigned_object_type',
            'assigned_object_id': '$assigned_object_id',
        },
        help_text=_('Leave empty to create a top-level folder.'),
    )
    comments = CommentField()

    fieldsets = (
        # Les champs cachés (objet porteur) ne sont pas listés ici : NetBox les rend à part, sans libellé
        FieldSet('parent', 'name', 'description', 'tags'),
    )

    class Meta:
        model = Folder
        fields = (
            'assigned_object_type', 'assigned_object_id', 'parent', 'name', 'description', 'comments', 'tags',
        )
        widgets = {
            'assigned_object_type': forms.HiddenInput,
            'assigned_object_id': forms.HiddenInput,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assigned_object_type'].queryset = ContentType.objects.all()


class DocumentTypeForm(NetBoxModelForm):
    slug = SlugField()
    comments = CommentField()

    fieldsets = (
        FieldSet('name', 'slug', 'description', 'tags'),
    )

    class Meta:
        model = DocumentType
        fields = ('name', 'slug', 'description', 'comments', 'tags')


class DocumentTypeFilterForm(NetBoxModelFilterSetForm):
    model = DocumentType
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag'),
    )
    tag = TagFilterField(model)


class DocumentForm(NetBoxModelForm):
    """
    Deux façons de ranger un document :
    - choisir un dossier existant (choix manuel) ;
    - laisser "Dossier" vide : le document est rangé dans "<type> / <année> / <mois>" de l'objet (ou
      "<année> / <mois>" sans type), créé si besoin.
      Le mois proposé est celui du jour de l'envoi, modifiable (ex. des CR de janvier envoyés en décembre).
    """
    # Objet porteur, transmis par l'onglet "Dossiers" (nécessaire pour le rangement automatique)
    assigned_object_type = forms.ModelChoiceField(
        queryset=ContentType.objects.all(),
        required=False,
        widget=forms.HiddenInput,
    )
    assigned_object_id = forms.IntegerField(
        required=False,
        widget=forms.HiddenInput,
    )
    document_type = DynamicModelChoiceField(
        label=_('File into'),
        queryset=DocumentType.objects.all(),
        required=False,
        help_text=_('Folder template (CR, Quotes...). The document goes into "Folder / Year / Month".'),
    )
    folder = DynamicModelChoiceField(
        label=_('Or a specific folder'),
        queryset=Folder.objects.all(),
        required=False,
        query_params={
            'assigned_object_type_id': '$assigned_object_type',
            'assigned_object_id': '$assigned_object_id',
        },
        help_text=_('Manual choice: the document goes directly into this folder (year and month are ignored).'),
    )
    filing_year = forms.IntegerField(
        label=_('File under year'),
        required=False,
        min_value=1900,
        max_value=2999,
    )
    filing_month = forms.TypedChoiceField(
        label=_('File under month'),
        choices=sorted(MONTHS.items()),
        coerce=int,
        required=False,
        help_text=_('Defaults to the current month. Ignored when a folder is selected.'),
    )
    comments = CommentField()

    fieldsets = (
        # Seul le fichier est obligatoire ; les champs cachés (objet porteur) sont rendus à part par NetBox
        FieldSet('file', 'document_type', 'filing_year', 'filing_month', name=_('File and filing')),
        FieldSet('folder', 'name', 'description', 'date', 'tags', name=_('Optional')),
    )

    class Meta:
        model = Document
        fields = ('document_type', 'folder', 'file', 'name', 'date', 'description', 'comments', 'tags')
        widgets = {
            'date': DatePicker(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        today = timezone.localdate()
        self.fields['filing_year'].initial = today.year
        self.fields['filing_month'].initial = today.month
        # Document existant : l'objet porteur est celui de son dossier actuel
        if self.instance.pk and self.instance.folder_id:
            self.initial.setdefault('assigned_object_type', self.instance.folder.assigned_object_type_id)
            self.initial.setdefault('assigned_object_id', self.instance.folder.assigned_object_id)
        self._auto_filing = None

    def clean(self):
        super().clean()
        if self.cleaned_data.get('folder'):
            return self.cleaned_data
        object_type = self.cleaned_data.get('assigned_object_type')
        object_id = self.cleaned_data.get('assigned_object_id')
        if not (object_type and object_id):
            raise forms.ValidationError({
                'folder': _('Select a folder (automatic filing is only available from the "Folders" tab of an object).')
            })
        year = self.cleaned_data.get('filing_year')
        month = self.cleaned_data.get('filing_month')
        if not (year and month):
            raise forms.ValidationError({'filing_month': _('Year and month are required for automatic filing.')})
        request = current_request.get()
        user = getattr(request, 'user', None)
        if get_assigned_object(object_type, object_id, user) is None:
            raise forms.ValidationError({'folder': _('The object of this document does not exist.')})
        document_type = self.cleaned_data.get('document_type')
        if user is not None and find_month_folder(object_type, object_id, year, month, document_type) is None \
                and not user.has_perm('netbox_folders.add_folder'):
            raise forms.ValidationError({
                'folder': _('This month has no folder yet and you are not allowed to create folders.')
            })
        self._auto_filing = (object_type, object_id, year, month, user, document_type)
        return self.cleaned_data

    def save(self, *args, **kwargs):
        if self._auto_filing:
            object_type, object_id, year, month, user, document_type = self._auto_filing
            self.instance.folder = get_or_create_month_folder(
                object_type, object_id, year, month, user, document_type=document_type,
            )
        return super().save(*args, **kwargs)


class DocumentBulkEditForm(NetBoxModelBulkEditForm):
    model = Document
    document_type = DynamicModelChoiceField(
        label=_('Folder template'),
        queryset=DocumentType.objects.all(),
        required=False,
    )
    folder = DynamicModelChoiceField(
        label=_('Folder'),
        queryset=Folder.objects.all(),
        required=False,
    )
    date = forms.DateField(
        label=_('Date'),
        required=False,
        widget=DatePicker(),
    )
    description = forms.CharField(
        label=_('Description'),
        max_length=200,
        required=False,
    )
    comments = CommentField()

    fieldsets = (
        FieldSet('document_type', 'folder', 'date', 'description'),
    )
    nullable_fields = ('document_type', 'date', 'description', 'comments')


class FolderFilterForm(NetBoxModelFilterSetForm):
    model = Folder
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag'),
        FieldSet('parent_id', 'is_root', name=_('Attributes')),
    )
    parent_id = DynamicModelMultipleChoiceField(
        queryset=Folder.objects.all(),
        required=False,
        label=_('Parent folder'),
    )
    is_root = forms.NullBooleanField(
        required=False,
        label=_('Root folders only'),
        widget=forms.Select(choices=((None, '---------'), (True, _('Yes')), (False, _('No')))),
    )
    tag = TagFilterField(model)


class DocumentFilterForm(NetBoxModelFilterSetForm):
    model = Document
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag'),
        FieldSet('document_type_id', 'folder_id', 'date_after', 'date_before', 'year', name=_('Attributes')),
    )
    document_type_id = DynamicModelMultipleChoiceField(
        queryset=DocumentType.objects.all(),
        required=False,
        label=_('Folder template'),
    )
    folder_id = DynamicModelMultipleChoiceField(
        queryset=Folder.objects.all(),
        required=False,
        label=_('Folder'),
    )
    date_after = forms.DateField(
        required=False,
        label=_('From'),
        widget=DatePicker(),
    )
    date_before = forms.DateField(
        required=False,
        label=_('To'),
        widget=DatePicker(),
    )
    year = forms.IntegerField(
        required=False,
        label=_('Year'),
    )
    tag = TagFilterField(model)

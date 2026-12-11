from collections import defaultdict
from types import SimpleNamespace

from django.contrib.contenttypes.models import ContentType
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext_lazy as _
from django.views.generic import View

from netbox.object_actions import AddObject, BulkDelete, BulkEdit, BulkExport
from netbox.views import generic
from utilities.query import count_related
from utilities.views import ConditionalLoginRequiredMixin, ViewTab, get_default_template, register_model_view

from . import filtersets, forms, tables
from .filing import folder_sort_key
from .models import Document, DocumentType, Folder
from .utils import get_supported_models


#
# Types de document
#

@register_model_view(DocumentType, 'list', path='', detail=False)
class DocumentTypeListView(generic.ObjectListView):
    queryset = DocumentType.objects.annotate(
        document_count=count_related(Document, 'document_type'),
    )
    filterset = filtersets.DocumentTypeFilterSet
    filterset_form = forms.DocumentTypeFilterForm
    table = tables.DocumentTypeTable


@register_model_view(DocumentType)
class DocumentTypeView(generic.ObjectView):
    queryset = DocumentType.objects.all()

    def get_extra_context(self, request, instance):
        documents = Document.objects.restrict(request.user, 'view').filter(document_type=instance)
        return {
            'document_count': documents.count(),
        }


@register_model_view(DocumentType, 'add', detail=False)
@register_model_view(DocumentType, 'edit')
class DocumentTypeEditView(generic.ObjectEditView):
    queryset = DocumentType.objects.all()
    form = forms.DocumentTypeForm


@register_model_view(DocumentType, 'delete')
class DocumentTypeDeleteView(generic.ObjectDeleteView):
    queryset = DocumentType.objects.all()


@register_model_view(DocumentType, 'bulk_delete', path='delete', detail=False)
class DocumentTypeBulkDeleteView(generic.BulkDeleteView):
    queryset = DocumentType.objects.all()
    filterset = filtersets.DocumentTypeFilterSet
    table = tables.DocumentTypeTable


#
# Dossiers
#

@register_model_view(Folder, 'list', path='', detail=False)
class FolderListView(generic.ObjectListView):
    queryset = Folder.objects.prefetch_related('assigned_object', 'parent').annotate(
        document_count=count_related(Document, 'folder'),
    )
    filterset = filtersets.FolderFilterSet
    filterset_form = forms.FolderFilterForm
    table = tables.FolderTable
    # Pas de bouton "Ajouter" global : un dossier se crée depuis l'onglet "Dossiers" d'un objet
    actions = (BulkExport, BulkDelete)


@register_model_view(Folder)
class FolderView(generic.ObjectView):
    queryset = Folder.objects.prefetch_related('assigned_object')

    def get_extra_context(self, request, instance):
        subfolders = Folder.objects.restrict(request.user, 'view').filter(parent=instance).annotate(
            document_count=count_related(Document, 'folder'),
        )
        documents = Document.objects.restrict(request.user, 'view').filter(folder=instance)
        subfolder_table = tables.FolderTable(subfolders, exclude=('assigned_object', 'parent'))
        document_table = tables.DocumentTable(documents, exclude=('assigned_object', 'folder'))
        subfolder_table.configure(request)
        document_table.configure(request)
        return {
            'subfolder_table': subfolder_table,
            'document_table': document_table,
            'object_type': ContentType.objects.get_for_model(Folder),
        }


@register_model_view(Folder, 'add', detail=False)
@register_model_view(Folder, 'edit')
class FolderEditView(generic.ObjectEditView):
    queryset = Folder.objects.all()
    form = forms.FolderForm

    def alter_object(self, instance, request, args, kwargs):
        if not instance.pk:
            parent_id = request.GET.get('parent')
            if parent_id:
                parent = get_object_or_404(Folder.objects.restrict(request.user, 'view'), pk=parent_id)
                instance.parent = parent
                instance.assigned_object_type = parent.assigned_object_type
                instance.assigned_object_id = parent.assigned_object_id
        return instance

    def get_extra_addanother_params(self, request):
        return {
            key: request.GET.get(key)
            for key in ('assigned_object_type', 'assigned_object_id', 'parent')
            if request.GET.get(key)
        }


@register_model_view(Folder, 'delete')
class FolderDeleteView(generic.ObjectDeleteView):
    queryset = Folder.objects.all()


@register_model_view(Folder, 'bulk_delete', path='delete', detail=False)
class FolderBulkDeleteView(generic.BulkDeleteView):
    queryset = Folder.objects.all()
    filterset = filtersets.FolderFilterSet
    table = tables.FolderTable


#
# Documents
#

@register_model_view(Document, 'list', path='', detail=False)
class DocumentListView(generic.ObjectListView):
    queryset = Document.objects.prefetch_related('folder', 'folder__assigned_object', 'document_type')
    filterset = filtersets.DocumentFilterSet
    filterset_form = forms.DocumentFilterForm
    table = tables.DocumentTable
    actions = (AddObject, BulkExport, BulkEdit, BulkDelete)


@register_model_view(Document)
class DocumentView(generic.ObjectView):
    queryset = Document.objects.prefetch_related('folder', 'folder__assigned_object')


@register_model_view(Document, 'add', detail=False)
@register_model_view(Document, 'edit')
class DocumentEditView(generic.ObjectEditView):
    queryset = Document.objects.all()
    form = forms.DocumentForm

    def get_extra_addanother_params(self, request):
        return {
            key: request.GET.get(key)
            for key in ('folder', 'assigned_object_type', 'assigned_object_id')
            if request.GET.get(key)
        }


@register_model_view(Document, 'delete')
class DocumentDeleteView(generic.ObjectDeleteView):
    queryset = Document.objects.all()


@register_model_view(Document, 'bulk_edit', path='edit', detail=False)
class DocumentBulkEditView(generic.BulkEditView):
    queryset = Document.objects.all()
    filterset = filtersets.DocumentFilterSet
    table = tables.DocumentTable
    form = forms.DocumentBulkEditForm


@register_model_view(Document, 'bulk_delete', path='delete', detail=False)
class DocumentBulkDeleteView(generic.BulkDeleteView):
    queryset = Document.objects.all()
    filterset = filtersets.DocumentFilterSet
    table = tables.DocumentTable


@register_model_view(Document, 'download')
class DocumentDownloadView(ConditionalLoginRequiredMixin, View):
    """
    Téléchargement contrôlé : vérifie la permission "view" du document (y compris les contraintes de permission
    NetBox) avant de servir le fichier.
    """
    def get(self, request, pk):
        document = get_object_or_404(Document.objects.restrict(request.user, 'view'), pk=pk)
        try:
            fh = document.file.open('rb')
        except (FileNotFoundError, OSError):
            raise Http404(_('The file for this document is missing from storage.'))
        return FileResponse(fh, as_attachment=True, filename=document.filename)


@register_model_view(Document, 'preview', path='view')
class DocumentPreviewView(ConditionalLoginRequiredMixin, View):
    """
    Affiche le fichier dans le navigateur (nouvel onglet) sans le télécharger. Limité aux formats que les
    navigateurs savent afficher sans risque (PDF, images, texte) : un fichier HTML ou SVG affiché tel quel depuis
    le domaine de NetBox pourrait exécuter du JavaScript, il reste donc en téléchargement uniquement.
    """
    def get(self, request, pk):
        document = get_object_or_404(Document.objects.restrict(request.user, 'view'), pk=pk)
        content_type = document.preview_content_type
        if content_type is None:
            raise Http404(_('This file type cannot be previewed.'))
        try:
            fh = document.file.open('rb')
        except (FileNotFoundError, OSError):
            raise Http404(_('The file for this document is missing from storage.'))
        response = FileResponse(fh, as_attachment=False, filename=document.filename, content_type=content_type)
        response['X-Content-Type-Options'] = 'nosniff'
        if content_type != 'application/pdf':
            # Images et texte : aucune exécution de script possible. (Pas pour les PDF : Chrome refuse d'ouvrir
            # son lecteur PDF dans une page "sandbox" ; le lecteur PDF isole déjà le contenu du domaine NetBox.)
            response['Content-Security-Policy'] = (
                "sandbox; default-src 'none'; img-src 'self'; style-src 'unsafe-inline'"
            )
        return response


#
# Onglet "Dossiers" sur les objets NetBox
#

def _document_count(obj):
    return Document.objects.filter(
        folder__assigned_object_type=ContentType.objects.get_for_model(obj),
        folder__assigned_object_id=obj.pk,
    ).count()


class ObjectFoldersView(ConditionalLoginRequiredMixin, View):
    """
    Affiche l'arborescence des dossiers et documents d'un objet (équipement, baie...).
    """
    tab = ViewTab(
        label=_('Documents'),
        badge=_document_count,
        permission='netbox_folders.view_folder',
        weight=9100,
    )

    def get(self, request, model, **kwargs):
        if hasattr(model.objects, 'restrict'):
            obj = get_object_or_404(model.objects.restrict(request.user, 'view'), **kwargs)
        else:
            obj = get_object_or_404(model, **kwargs)
        object_type = ContentType.objects.get_for_model(model)

        folders = list(
            Folder.objects.restrict(request.user, 'view')
            .filter(assigned_object_type=object_type, assigned_object_id=obj.pk)
            .order_by('name')
        )
        documents = Document.objects.restrict(request.user, 'view').filter(folder__in=folders)
        # Documents les plus récents en premier dans chaque dossier
        documents = documents.order_by('-date', 'name')

        docs_by_folder = defaultdict(list)
        for document in documents:
            docs_by_folder[document.folder_id].append(document)

        children = defaultdict(list)
        visible_ids = {f.pk for f in folders}
        for folder in folders:
            folder.document_list = docs_by_folder.get(folder.pk, [])
            # Un sous-dossier dont le parent n'est pas visible (permissions) est affiché à la racine
            parent_key = folder.parent_id if folder.parent_id in visible_ids else None
            children[parent_key].append(folder)
        # Tri d'affichage : années, puis mois dans l'ordre du calendrier, puis autres dossiers par nom
        for key in children:
            children[key].sort(key=lambda f: folder_sort_key(f.name))
        for folder in folders:
            folder.child_list = children.get(folder.pk, [])
            folder.total_documents = len(folder.document_list)

        def _total(folder):
            return len(folder.document_list) + sum(_total(c) for c in folder.child_list)

        for folder in folders:
            folder.total_documents = _total(folder)
            folder.common_folder = None
            folder.is_virtual = False

        # Dossiers communs (CR, Devis...) : affichés sur chaque objet dès leur création, même vides. Un dossier racine
        # du même nom est le dossier commun "réel" de l'objet ; sinon une ligne vide est affichée (rien n'est créé en
        # base avant le premier document).
        roots = children.get(None, [])
        by_name = {f.name: f for f in roots}
        for folder in roots:
            folder.common_folder = None
        for common in DocumentType.objects.restrict(request.user, 'view'):
            if common.name in by_name:
                by_name[common.name].common_folder = common
            else:
                roots.append(SimpleNamespace(
                    name=common.name, description=common.description, common_folder=common, is_virtual=True,
                    total_documents=0, child_list=[], document_list=[],
                    assigned_object_type_id=object_type.pk, assigned_object_id=obj.pk,
                ))
        roots.sort(key=lambda f: (f.common_folder is None, folder_sort_key(f.name)))

        return render(request, 'netbox_folders/object_folders.html', {
            'object': obj,
            'object_type': object_type,
            'root_folders': roots,
            'base_template': get_default_template(model),
            'tab': self.tab,
        })


def register_object_tabs():
    """
    Ajoute l'onglet "Dossiers" sur chaque modèle listé dans PLUGINS_CONFIG['netbox_folders']['models'].
    Appelé depuis PluginConfig.ready(), donc avant la construction des URL de NetBox.
    """
    for model in get_supported_models():
        register_model_view(model, name='folders', path='folders', kwargs={'model': model})(ObjectFoldersView)

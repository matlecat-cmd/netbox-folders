import os
import uuid

from django.contrib.contenttypes.fields import GenericForeignKey
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils.text import get_valid_filename
from django.utils.translation import gettext_lazy as _

from netbox.models import NetBoxModel
from utilities.views import get_action_url

from .utils import get_plugin_setting, get_supported_labels

__all__ = (
    'Document',
    'DocumentType',
    'Folder',
)


class DocumentType(NetBoxModel):
    """
    Dossier commun (CR, Devis, Contrats...) : créé une fois dans le menu Dossiers, il apparaît sur chaque objet.
    Le rangement automatique classe un document sous "<dossier commun> / <année> / <mois>" de son objet.
    (Nom technique historique : DocumentType ; champ "document_type" sur Document et dans l'API.)
    """
    name = models.CharField(
        verbose_name=_('name'),
        max_length=100,
        unique=True,
        help_text=_('Shown as a top-level folder on every object.'),
    )
    slug = models.SlugField(
        verbose_name=_('slug'),
        max_length=100,
        unique=True,
    )
    description = models.CharField(
        verbose_name=_('description'),
        max_length=200,
        blank=True,
    )
    comments = models.TextField(
        verbose_name=_('comments'),
        blank=True,
    )

    class Meta:
        ordering = ('name',)
        verbose_name = _('folder template')
        verbose_name_plural = _('folder templates')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._orig_name = self.__dict__.get('name')

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('plugins:netbox_folders:documenttype', args=[self.pk])

    def save(self, *args, **kwargs):
        old_name = self._orig_name if self.pk else None
        super().save(*args, **kwargs)
        # Type renommé : renommer aussi ses dossiers de premier niveau, pour que le rangement automatique continue
        # d'utiliser les mêmes dossiers (sauf si un dossier portant déjà le nouveau nom existe sur l'objet).
        if old_name and old_name != self.name:
            for folder in Folder.objects.filter(parent__isnull=True, name=old_name):
                taken = Folder.objects.filter(
                    parent__isnull=True, name=self.name,
                    assigned_object_type=folder.assigned_object_type_id, assigned_object_id=folder.assigned_object_id,
                ).exists()
                if not taken:
                    folder.snapshot()
                    folder.name = self.name
                    folder.save()
        self._orig_name = self.name


class Folder(NetBoxModel):
    """
    Un dossier rattaché à un objet NetBox (équipement, baie, site...). Un dossier peut contenir des sous-dossiers
    (ex. "2026" > "03 - Mars") et des documents.
    """
    assigned_object_type = models.ForeignKey(
        to='contenttypes.ContentType',
        on_delete=models.PROTECT,
        related_name='+',
        verbose_name=_('object type'),
    )
    assigned_object_id = models.PositiveBigIntegerField(
        verbose_name=_('object ID'),
    )
    assigned_object = GenericForeignKey(
        ct_field='assigned_object_type',
        fk_field='assigned_object_id',
    )
    parent = models.ForeignKey(
        to='self',
        on_delete=models.PROTECT,
        related_name='children',
        blank=True,
        null=True,
        verbose_name=_('parent folder'),
    )
    name = models.CharField(
        verbose_name=_('name'),
        max_length=100,
    )
    description = models.CharField(
        verbose_name=_('description'),
        max_length=200,
        blank=True,
    )
    comments = models.TextField(
        verbose_name=_('comments'),
        blank=True,
    )

    clone_fields = ('assigned_object_type', 'assigned_object_id', 'parent')

    class Meta:
        ordering = ('assigned_object_type', 'assigned_object_id', 'parent__name', 'name', 'pk')
        indexes = (
            models.Index(fields=('assigned_object_type', 'assigned_object_id')),
        )
        constraints = (
            models.UniqueConstraint(
                fields=('assigned_object_type', 'assigned_object_id', 'parent', 'name'),
                nulls_distinct=False,
                name='netbox_folders_folder_unique_name',
                violation_error_message=_('A folder with this name already exists at this level for this object.'),
            ),
        )
        verbose_name = _('folder')
        verbose_name_plural = _('folders')

    def __str__(self):
        # Nom complet, non ambigu dans les listes déroulantes : "<objet> / 2026 / 03 - Mars"
        if self.assigned_object_type_id and self.assigned_object_id:
            return f'{self.assigned_object} / {self.path}'
        return self.name

    def get_absolute_url(self):
        return reverse('plugins:netbox_folders:folder', args=[self.pk])

    @property
    def assigned_object_folders_url(self):
        """URL de l'onglet "Dossiers" de l'objet porteur."""
        obj = self.assigned_object
        if obj is None:
            return None
        # get_action_url() ajoute l'espace de noms "plugins:" pour les objets d'un autre plugin (ex. netbox_contract)
        return get_action_url(obj, action='folders', kwargs={'pk': obj.pk})

    @property
    def path(self):
        """Chemin lisible, ex. "2026 / 03 - Mars"."""
        return ' / '.join(f.name for f in self.get_ancestors(include_self=True))

    def get_ancestors(self, include_self=False):
        ancestors = []
        node = self if include_self else self.parent
        seen = set()
        while node is not None and node.pk not in seen:
            seen.add(node.pk)
            ancestors.insert(0, node)
            node = node.parent
        return ancestors

    def get_descendant_ids(self):
        ids = []
        level = [self.pk]
        while level:
            level = list(Folder.objects.filter(parent_id__in=level).values_list('pk', flat=True))
            ids.extend(level)
        return ids

    def clean(self):
        super().clean()

        # Le type d'objet doit faire partie des modèles autorisés dans la configuration du plugin
        if self.assigned_object_type_id:
            label = f'{self.assigned_object_type.app_label}.{self.assigned_object_type.model}'
            if label not in get_supported_labels():
                raise ValidationError({
                    'assigned_object_type': _('Folders are not enabled for object type {label}.').format(label=label)
                })
            if self.assigned_object_id and self.assigned_object is None:
                raise ValidationError({
                    'assigned_object_id': _('Object {label} #{pk} does not exist.').format(
                        label=label, pk=self.assigned_object_id
                    )
                })

        if self.parent_id:
            # Le dossier parent doit appartenir au même objet
            if (self.parent.assigned_object_type_id, self.parent.assigned_object_id) != (
                self.assigned_object_type_id, self.assigned_object_id
            ):
                raise ValidationError({
                    'parent': _('The parent folder must belong to the same object.')
                })
            # Pas de boucle (un dossier ne peut pas être son propre ancêtre)
            if self.pk and (self.parent_id == self.pk or self.parent_id in self.get_descendant_ids()):
                raise ValidationError({
                    'parent': _('A folder cannot be moved inside itself or one of its subfolders.')
                })


# Formats affichables dans le navigateur sans risque (pas de HTML ni de SVG, qui peuvent contenir du script)
PREVIEW_CONTENT_TYPES = {
    '.pdf': 'application/pdf',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.gif': 'image/gif',
    '.webp': 'image/webp',
    '.txt': 'text/plain; charset=utf-8',
    '.log': 'text/plain; charset=utf-8',
    '.csv': 'text/plain; charset=utf-8',
}


def document_upload_to(instance, filename):
    """
    Les fichiers sont stockés sous MEDIA_ROOT/netbox-folders/<uuid>/<nom d'origine>. L'UUID évite les collisions
    et rend les URL non devinables.
    """
    return os.path.join('netbox-folders', uuid.uuid4().hex, get_valid_filename(os.path.basename(filename)))


class Document(NetBoxModel):
    """
    Un fichier (compte rendu d'intervention, rapport, photo...) rangé dans un dossier.
    """
    folder = models.ForeignKey(
        to=Folder,
        on_delete=models.PROTECT,
        related_name='documents',
        verbose_name=_('folder'),
    )
    document_type = models.ForeignKey(
        to=DocumentType,
        on_delete=models.PROTECT,
        related_name='documents',
        blank=True,
        null=True,
        verbose_name=_('folder template'),
    )
    name = models.CharField(
        verbose_name=_('name'),
        max_length=200,
        blank=True,
        help_text=_('Defaults to the file name.'),
    )
    file = models.FileField(
        verbose_name=_('file'),
        upload_to=document_upload_to,
        max_length=255,
    )
    size = models.PositiveBigIntegerField(
        verbose_name=_('size'),
        blank=True,
        null=True,
        editable=False,
    )
    date = models.DateField(
        verbose_name=_('date'),
        blank=True,
        null=True,
        help_text=_('Intervention or document date.'),
    )
    description = models.CharField(
        verbose_name=_('description'),
        max_length=200,
        blank=True,
    )
    comments = models.TextField(
        verbose_name=_('comments'),
        blank=True,
    )

    clone_fields = ('folder', 'document_type', 'date')

    class Meta:
        ordering = ('folder', '-date', 'name', 'pk')
        verbose_name = _('document')
        verbose_name_plural = _('documents')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._orig_file_name = str(self.__dict__.get('file') or '')

    def __str__(self):
        return self.name or self.filename

    def get_absolute_url(self):
        return reverse('plugins:netbox_folders:document', args=[self.pk])

    @property
    def filename(self):
        return os.path.basename(self.file.name) if self.file else ''

    @property
    def assigned_object(self):
        return self.folder.assigned_object if self.folder_id else None

    @property
    def preview_content_type(self):
        """Type MIME si le fichier peut être affiché dans le navigateur, sinon None."""
        return PREVIEW_CONTENT_TYPES.get(os.path.splitext(self.filename)[1].lower())

    @property
    def assigned_object_folders_url(self):
        return self.folder.assigned_object_folders_url if self.folder_id else None

    def clean(self):
        super().clean()
        max_size = get_plugin_setting('max_file_size')
        if max_size and self.file and not getattr(self.file, '_committed', True):
            if self.file.size > max_size:
                raise ValidationError({
                    'file': _('File is too large ({size} bytes, maximum {max} bytes).').format(
                        size=self.file.size, max=max_size
                    )
                })

    def save(self, *args, **kwargs):
        # Document déposé à la main dans un dossier : son type est déduit du dossier de premier niveau
        # (ex. "CR / 2026 / Mars" -> type "CR") s'il correspond à un type existant
        if self.document_type_id is None and self.folder_id:
            root = self.folder.get_ancestors(include_self=True)[0]
            self.document_type = DocumentType.objects.filter(name=root.name).first()
        if not self.name and self.file:
            self.name = os.path.basename(self.file.name)[:200]
        file_changed = str(self.__dict__.get('file') or '') != self._orig_file_name
        if self.file and (self.size is None or file_changed):
            try:
                self.size = self.file.size
            except (OSError, ValueError):
                self.size = None
        old_file_name = self._orig_file_name if (self.pk and file_changed) else None
        super().save(*args, **kwargs)
        # Fichier remplacé : supprimer l'ancien du stockage
        if old_file_name:
            self.file.storage.delete(old_file_name)
        self._orig_file_name = str(self.__dict__.get('file') or '')

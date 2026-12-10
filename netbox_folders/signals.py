import logging

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Document, Folder
from .utils import get_supported_labels

logger = logging.getLogger('netbox_folders')


@receiver(post_delete, sender=Document)
def delete_document_file(sender, instance, **kwargs):
    """
    Supprime le fichier du stockage quand le document est supprimé (après commit de la transaction, pour ne pas
    perdre le fichier si la suppression est annulée).
    """
    if not instance.file:
        return
    storage, name = instance.file.storage, instance.file.name

    def _delete():
        try:
            storage.delete(name)
        except OSError:
            logger.warning('Impossible de supprimer le fichier %s', name)

    transaction.on_commit(_delete)


@receiver(post_delete)
def delete_folders_of_deleted_object(sender, instance, **kwargs):
    """
    Quand un objet porteur (équipement, baie...) est supprimé, ses dossiers et documents sont supprimés aussi
    (même comportement que les journaux et pièces jointes images natifs de NetBox).
    """
    if sender in (Folder, Document):
        return
    label = f'{sender._meta.app_label}.{sender._meta.model_name}'
    if label not in get_supported_labels():
        return
    object_type = ContentType.objects.get_for_model(sender)
    folders = Folder.objects.filter(assigned_object_type=object_type, assigned_object_id=instance.pk)
    if not folders.exists():
        return
    # Les relations sont en PROTECT : on supprime d'abord les documents, puis les dossiers des feuilles vers la racine
    for document in Document.objects.filter(folder__in=folders):
        document.delete()
    while True:
        leaves = list(folders.filter(children__isnull=True))
        if not leaves:
            break
        for folder in leaves:
            folder.delete()

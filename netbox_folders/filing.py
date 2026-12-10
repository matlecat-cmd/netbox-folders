"""
Rangement automatique d'un document dans un dossier "année / mois" de l'objet porteur.
"""
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

from .models import Folder
from .utils import get_plugin_setting

DEFAULT_MONTH_NAMES = [
    'Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin',
    'Juillet', 'Août', 'Septembre', 'Octobre', 'Novembre', 'Décembre',
]


def month_folder_names(year, month):
    """
    Noms des dossiers pour un mois donné, ex. (2026, 3) -> ("2026", "03 - Mars").
    Les noms sont stockés en base : ils ne dépendent pas de la langue de l'utilisateur.
    """
    names = get_plugin_setting('month_names') or DEFAULT_MONTH_NAMES
    fmt = get_plugin_setting('month_folder_format') or '{month:02d} - {month_name}'
    return str(year), fmt.format(year=year, month=month, month_name=names[month - 1])


def get_assigned_object(object_type, object_id, user=None):
    """Retourne l'objet porteur, en respectant la permission "view" de l'utilisateur si possible."""
    model = object_type.model_class()
    if model is None:
        return None
    queryset = model.objects.all()
    if user is not None and hasattr(queryset, 'restrict'):
        queryset = queryset.restrict(user, 'view')
    return queryset.filter(pk=object_id).first()


def find_month_folder(object_type, object_id, year, month):
    """Retourne le dossier "<année> / <mois>" de l'objet s'il existe déjà, sinon None."""
    year_name, month_name = month_folder_names(int(year), int(month))
    return Folder.objects.filter(
        assigned_object_type=object_type, assigned_object_id=object_id,
        name=month_name, parent__name=year_name, parent__parent__isnull=True,
    ).first()


def get_or_create_month_folder(object_type, object_id, year, month, user=None):
    """
    Retourne le dossier "<année> / <mois>" de l'objet, en créant ce qui manque.
    Un dossier existant portant exactement le même nom est réutilisé (y compris s'il a été créé à la main).
    """
    if not 1 <= int(month) <= 12:
        raise ValidationError(_('Invalid month: {month}.').format(month=month))
    year_name, month_name = month_folder_names(int(year), int(month))
    lookup = {'assigned_object_type': object_type, 'assigned_object_id': object_id}

    def _get_or_create(parent, name):
        folder = Folder.objects.filter(parent=parent, name=name, **lookup).first()
        if folder is not None:
            return folder
        if user is not None and not user.has_perm('netbox_folders.add_folder'):
            raise ValidationError(
                _('Folder "{name}" does not exist and you are not allowed to create folders.').format(name=name)
            )
        folder = Folder(parent=parent, name=name, **lookup)
        folder.full_clean()
        folder.save()
        return folder

    year_folder = _get_or_create(None, year_name)
    return _get_or_create(year_folder, month_name)

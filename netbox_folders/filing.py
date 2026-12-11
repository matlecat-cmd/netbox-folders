"""
Rangement automatique d'un document dans un dossier "<type> / <année> / <mois>" de l'objet porteur
("<année> / <mois>" à la racine si aucun type n'est choisi).
"""
import re

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

from .models import Folder
from .utils import get_plugin_setting

DEFAULT_MONTH_NAMES = [
    'Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin',
    'Juillet', 'Août', 'Septembre', 'Octobre', 'Novembre', 'Décembre',
]


# Ancien format des dossiers de mois (jusqu'à 0.2.x) : "12 - Décembre"
LEGACY_MONTH_FOLDER_FORMAT = '{month:02d} - {month_name}'
_LEGACY_RE = re.compile(r'^(\d{1,2})\s*-\s*(.+)$')


def get_month_names():
    return get_plugin_setting('month_names') or DEFAULT_MONTH_NAMES


def month_folder_names(year, month):
    """
    Noms des dossiers pour un mois donné, ex. (2026, 3) -> ("2026", "Mars").
    Les noms sont stockés en base : ils ne dépendent pas de la langue de l'utilisateur.
    """
    fmt = get_plugin_setting('month_folder_format') or '{month_name}'
    return str(year), fmt.format(year=year, month=month, month_name=get_month_names()[month - 1])


def month_folder_candidates(year, month):
    """
    Noms acceptés pour retrouver un dossier de mois existant : le nom actuel, mais aussi l'ancien format
    "12 - Décembre", pour ne pas créer de doublon à côté d'un dossier créé par une version précédente.
    """
    _, current = month_folder_names(year, month)
    name = get_month_names()[month - 1]
    legacy = LEGACY_MONTH_FOLDER_FORMAT.format(month=month, month_name=name)
    return list(dict.fromkeys([current, name, legacy]))


def month_index(folder_name):
    """
    Numéro du mois (1-12) représenté par un nom de dossier ("Mars", "mars" ou "03 - Mars"), sinon None.
    Sert à trier les dossiers de mois dans l'ordre chronologique plutôt qu'alphabétique.
    """
    name = folder_name.strip()
    match = _LEGACY_RE.match(name)
    if match:
        index = _month_name_index(match.group(2))
        return index if index == int(match.group(1)) else None
    return _month_name_index(name)


def _month_name_index(name):
    lowered = name.strip().casefold()
    for names in (get_month_names(), DEFAULT_MONTH_NAMES):
        for i, month_name in enumerate(names):
            if month_name.casefold() == lowered:
                return i + 1
    return None


def folder_sort_key(folder_name):
    """
    Ordre d'affichage : années (nombres) dans l'ordre croissant, puis mois dans l'ordre du calendrier,
    puis les autres dossiers par ordre alphabétique.
    """
    name = folder_name.strip()
    if name.isdigit():
        return (0, int(name), '')
    index = month_index(name)
    if index is not None:
        return (1, index, '')
    return (2, 0, name.casefold())


def get_assigned_object(object_type, object_id, user=None):
    """Retourne l'objet porteur, en respectant la permission "view" de l'utilisateur si possible."""
    model = object_type.model_class()
    if model is None:
        return None
    queryset = model.objects.all()
    if user is not None and hasattr(queryset, 'restrict'):
        queryset = queryset.restrict(user, 'view')
    return queryset.filter(pk=object_id).first()


def _type_root_name(document_type):
    return document_type.name if document_type is not None else None


def find_month_folder(object_type, object_id, year, month, document_type=None):
    """Retourne le dossier "[<type> /] <année> / <mois>" de l'objet s'il existe déjà, sinon None."""
    year_name, _month_name = month_folder_names(int(year), int(month))
    lookup = {
        'assigned_object_type': object_type, 'assigned_object_id': object_id,
        'name__in': month_folder_candidates(int(year), int(month)), 'parent__name': year_name,
    }
    root_name = _type_root_name(document_type)
    if root_name is None:
        lookup['parent__parent__isnull'] = True
    else:
        lookup.update({'parent__parent__name': root_name, 'parent__parent__parent__isnull': True})
    return Folder.objects.filter(**lookup).first()


def get_or_create_month_folder(object_type, object_id, year, month, user=None, document_type=None):
    """
    Retourne le dossier "[<type> /] <année> / <mois>" de l'objet, en créant ce qui manque.
    Un dossier existant portant exactement le même nom est réutilisé (y compris s'il a été créé à la main).
    """
    if not 1 <= int(month) <= 12:
        raise ValidationError(_('Invalid month: {month}.').format(month=month))
    year_name, month_name = month_folder_names(int(year), int(month))
    lookup = {'assigned_object_type': object_type, 'assigned_object_id': object_id}

    def _get_or_create(parent, name, candidates=None):
        folder = Folder.objects.filter(parent=parent, name__in=candidates or [name], **lookup).first()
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

    root_name = _type_root_name(document_type)
    root = _get_or_create(None, root_name) if root_name else None
    year_folder = _get_or_create(root, year_name)
    return _get_or_create(year_folder, month_name, month_folder_candidates(int(year), int(month)))

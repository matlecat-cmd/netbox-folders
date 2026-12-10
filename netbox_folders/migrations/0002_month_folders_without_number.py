"""
0.3.0 : les dossiers de mois créés automatiquement s'appellent "Décembre" au lieu de "12 - Décembre".
Renomme les dossiers existants à l'ancien format, uniquement directement sous un dossier d'année ("2026") et
seulement si aucun dossier du nouveau nom n'existe déjà à côté. Réversible.
"""
import re

from django.conf import settings
from django.db import migrations

DEFAULT_MONTH_NAMES = [
    'Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin',
    'Juillet', 'Août', 'Septembre', 'Octobre', 'Novembre', 'Décembre',
]
LEGACY_RE = re.compile(r'^(\d{2}) - (.+)$')


def _month_names():
    return settings.PLUGINS_CONFIG.get('netbox_folders', {}).get('month_names') or DEFAULT_MONTH_NAMES


def _month_folders(Folder):
    return Folder.objects.filter(parent__isnull=False, parent__parent__isnull=True, parent__name__regex=r'^\d{4}$')


def forwards(apps, schema_editor):
    Folder = apps.get_model('netbox_folders', 'Folder')
    names = _month_names()
    for folder in _month_folders(Folder):
        match = LEGACY_RE.match(folder.name)
        if not match:
            continue
        month = int(match.group(1))
        if not 1 <= month <= 12 or match.group(2) != names[month - 1]:
            continue
        new_name = names[month - 1]
        if Folder.objects.filter(parent_id=folder.parent_id, name=new_name).exists():
            continue
        folder.name = new_name
        folder.save(update_fields=['name'])


def backwards(apps, schema_editor):
    Folder = apps.get_model('netbox_folders', 'Folder')
    names = _month_names()
    for folder in _month_folders(Folder):
        if folder.name not in names:
            continue
        month = names.index(folder.name) + 1
        old_name = f'{month:02d} - {folder.name}'
        if Folder.objects.filter(parent_id=folder.parent_id, name=old_name).exists():
            continue
        folder.name = old_name
        folder.save(update_fields=['name'])


class Migration(migrations.Migration):

    dependencies = [
        ('netbox_folders', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]

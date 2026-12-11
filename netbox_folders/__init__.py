from netbox.plugins import PluginConfig

__version__ = '0.4.0.dev7'


class NetBoxFoldersConfig(PluginConfig):
    name = 'netbox_folders'
    verbose_name = 'Dossiers'
    description = "Dossiers et documents rattachés aux objets NetBox (comptes rendus d'intervention)"
    version = __version__
    base_url = 'folders'
    min_version = '4.7.6'
    max_version = '4.7.99'
    default_settings = {
        # Types d'objets NetBox qui reçoivent l'onglet "Dossiers" (format app_label.model)
        'models': [
            'dcim.device',
            'dcim.rack',
            'dcim.site',
            'dcim.location',
            'dcim.powerpanel',
            'dcim.powerfeed',
        ],
        # Taille max d'un fichier envoyé, en octets (None = pas de limite côté plugin)
        'max_file_size': 25 * 1024 * 1024,
        # Rangement automatique : nom du dossier de mois (sous le dossier de l'année) et noms des mois.
        # Ex. '{month:02d} - {month_name}' pour l'ancien format "12 - Décembre".
        'month_folder_format': '{month_name}',
        'month_names': [
            'Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin',
            'Juillet', 'Août', 'Septembre', 'Octobre', 'Novembre', 'Décembre',
        ],
    }

    def ready(self):
        super().ready()
        from . import signals  # noqa: F401
        from .views import register_object_tabs
        register_object_tabs()


config = NetBoxFoldersConfig

from django.apps import apps
from django.conf import settings


def get_plugin_setting(name):
    return settings.PLUGINS_CONFIG.get('netbox_folders', {}).get(name)


def get_supported_models():
    """
    Retourne les classes de modèles configurées dans PLUGINS_CONFIG['netbox_folders']['models'].
    """
    models = []
    for label in get_plugin_setting('models') or []:
        app_label, model_name = label.lower().split('.')
        models.append(apps.get_model(app_label, model_name))
    return models


def get_supported_labels():
    return {label.lower() for label in (get_plugin_setting('models') or [])}

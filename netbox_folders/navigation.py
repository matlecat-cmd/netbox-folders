from django.utils.translation import gettext_lazy as _

from netbox.plugins import PluginMenu, PluginMenuButton, PluginMenuItem

menu = PluginMenu(
    label=_('Folders'),
    icon_class='mdi mdi-folder-multiple-outline',
    groups=(
        (_('Folders'), (
            PluginMenuItem(
                link='plugins:netbox_folders:documenttype_list',
                link_text=_('Folder templates'),
                permissions=['netbox_folders.view_documenttype'],
                buttons=(
                    PluginMenuButton(
                        link='plugins:netbox_folders:documenttype_add',
                        title=_('Add'),
                        icon_class='mdi mdi-plus-thick',
                        permissions=['netbox_folders.add_documenttype'],
                    ),
                ),
            ),
            PluginMenuItem(
                link='plugins:netbox_folders:document_list',
                link_text=_('Documents'),
                permissions=['netbox_folders.view_document'],
                buttons=(
                    PluginMenuButton(
                        link='plugins:netbox_folders:document_add',
                        title=_('Add'),
                        icon_class='mdi mdi-plus-thick',
                        permissions=['netbox_folders.add_document'],
                    ),
                ),
            ),
        )),
    ),
)

# netbox-folders

[Français](#français) · [English](#english)

![Démo](docs/images/demo-fr.gif)

---

## Français

Plugin NetBox qui ajoute un onglet **Documents** sur les objets NetBox (équipements, baies, sites...) pour ranger des
documents (comptes rendus d'intervention, rapports, photos) dans une arborescence, au lieu de tout empiler sur l'objet :

```
CRAC-01
├── 2025
│   ├── Novembre
│   │   └── CR_202511_1.pdf
│   └── Décembre
├── 2026
│   ├── Janvier
│   └── Mars
└── Contrats
```

Un document envoyé sans dossier est rangé automatiquement dans `<année> / <mois>` (mois de l'envoi par défaut,
modifiable). On peut aussi choisir un dossier à la main ou créer ses propres dossiers.

![Onglet Dossiers](docs/images/onglet-dossiers.png)

### Compatibilité

| Plugin | NetBox          | Python |
|--------|-----------------|--------|
| 0.3.1  | 4.7.6 à 4.7.x   | 3.12+  |
| 0.2.1  | 4.7.6 à 4.7.x   | 3.12+  |
| 0.2.0  | 4.7.6 à 4.7.x   | 3.12+  |
| 0.1.0  | 4.7.6 à 4.7.x   | 3.12+  |

Testé sur NetBox 4.7.6 et 4.7.7 (installation neuve, puis montée de version 4.7.6 → 4.7.7 avec le plugin déjà installé).

### Installation

Prérequis : `git` installé sur le serveur (`sudo apt install git`), NetBox installé dans `/opt/netbox` (installation
standard).

```bash
sudo /opt/netbox/venv/bin/pip install "git+https://github.com/matlecat-cmd/netbox-folders.git@v0.3.1"
# pour que /opt/netbox/upgrade.sh le réinstalle à chaque mise à jour de NetBox :
echo "git+https://github.com/matlecat-cmd/netbox-folders.git@v0.3.1" | sudo tee -a /opt/netbox/local_requirements.txt
```

Dans `/opt/netbox/netbox/netbox/configuration.py`, seule la ligne `PLUGINS` est obligatoire ; `PLUGINS_CONFIG` sert
uniquement à changer les valeurs par défaut ci-dessous :

```python
PLUGINS = ['netbox_folders']

PLUGINS_CONFIG = {
    'netbox_folders': {
        # Objets qui reçoivent l'onglet "Dossiers" (app_label.model)
        'models': ['dcim.device', 'dcim.rack', 'dcim.site', 'dcim.location', 'dcim.powerpanel', 'dcim.powerfeed'],
        # Taille max d'un fichier envoyé, en octets
        'max_file_size': 25 * 1024 * 1024,
        # Rangement automatique : format du dossier de mois et noms des mois (stockés tels quels en base).
        # Ex. '{month:02d} - {month_name}' pour obtenir "12 - Décembre".
        'month_folder_format': '{month_name}',
        'month_names': ['Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin',
                        'Juillet', 'Août', 'Septembre', 'Octobre', 'Novembre', 'Décembre'],
    },
}
```

Puis :

```bash
cd /opt/netbox/netbox
sudo /opt/netbox/venv/bin/python3 manage.py migrate netbox_folders
sudo /opt/netbox/venv/bin/python3 manage.py collectstatic --no-input
sudo systemctl restart netbox netbox-rq
```

Les fichiers sont écrits dans `MEDIA_ROOT/netbox-folders/` : l'utilisateur système qui fait tourner NetBox doit pouvoir y
écrire (`sudo chown -R netbox /opt/netbox/netbox/media/`). Pensez à inclure ce dossier dans vos sauvegardes : la base
PostgreSQL ne contient que les métadonnées, pas les fichiers.

Si un serveur web est devant NetBox, sa limite de taille d'envoi s'applique avant celle du plugin : le fichier
`contrib/nginx.conf` fourni par NetBox fixe `client_max_body_size 25m` (nginx sans cette directive : 1 Mo). La valeur
par défaut du plugin (25 Mo) est alignée dessus ; si vous l'augmentez, augmentez aussi celle du serveur web.

### Utilisation

0. Une fois : menu **Dossiers › Modèles de dossiers** → **Ajouter**, créer les modèles de dossiers, communs à tous les équipements
   (ex. `CR`, `Devis`, `Contrats`).
1. Ouvrir un équipement (ou une baie...) → onglet **Documents** → **Ajouter un document**.
2. Choisir **Ranger dans** (`CR`, `Devis`...) : le document est rangé automatiquement dans
   `<dossier> / <année> / <mois>` (ex. `CR / 2026 / Décembre`), créés si besoin. Un modèle de dossier n'apparaît sur un
   équipement qu'à son premier document ; ensuite, son menu **⋯ › Ajouter un document** range directement dedans.
   Sans modèle de dossier : `<année> / <mois>`. Le mois proposé est celui de l'envoi ; on peut en choisir un autre (ex. des comptes rendus de
   janvier envoyés en décembre → `2026 / Janvier`).
3. Pour ranger dans un dossier précis (hors modèle), passer par le menu « ⋯ › Ajouter un document » de ce dossier : le formulaire n'affiche alors qu'un seul champ « Ranger dans », prérempli. Pour classer finement, utiliser les étiquettes (tags) NetBox. On peut aussi créer ses propres dossiers
   (**Nouveau dossier**, sous-dossiers), par exemple `Contrats`.

![Formulaire d'envoi](docs/images/formulaire-document.png)

Un document déjà rangé ne bouge pas si on modifie ensuite sa date ou ses informations. Le rangement automatique
réutilise un dossier qui porte déjà exactement le bon nom. Créer les dossiers année/mois demande la permission
`add_folder` ; sans elle, on ne peut ranger que dans un mois qui existe déjà.

Les dossiers de mois s'affichent dans l'ordre du calendrier. Un clic sur le nom d'un document l'ouvre dans un nouvel
onglet sans le télécharger (PDF, images, texte ; les autres formats ouvrent la fiche du document). À droite, quatre
icônes : **télécharger**, **détails**, **modifier** et **supprimer** (en bout de ligne). Chaque dossier a aussi son menu **⋯** (ajouter un
document, ajouter un sous-dossier, modifier, supprimer).

Renommer un modèle de dossier renomme aussi ses dossiers sur les équipements ; un modèle de dossier qui contient des
documents ne peut pas être supprimé.

Menu **Dossiers** : les modèles de dossiers et la liste de tous les documents, filtrables (modèle de dossier, objet, dossier, année, période, recherche).
Les documents apparaissent dans la recherche globale de NetBox (nom, description, commentaires ; pas le contenu des PDF).

### API REST

- `/api/plugins/folders/document-types/`
- `/api/plugins/folders/folders/`
- `/api/plugins/folders/documents/` (envoi en multipart)

Avec un jeton v2 de NetBox 4.7, `$TOKEN` vaut `nbt_<clé>.<jeton>` (en-tête `Bearer`). Un ancien jeton v1 s'utilise
avec `Authorization: Token <jeton>`.

```bash
# Envoyer un compte rendu rangé dans <modèle de dossier> / <année> / <mois> (document_type = ID du modèle de dossier)
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -F document_type=1 -F assigned_object_type=dcim.device -F assigned_object_id=42 -F filing_year=2026 -F filing_month=1 \
  -F file=@CR.pdf https://netbox.example.com/api/plugins/folders/documents/

# Envoyer un document dans le dossier 12
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -F folder=12 -F "description=Remplacement batteries" -F file=@CR.pdf \
  https://netbox.example.com/api/plugins/folders/documents/

# Créer un dossier sur l'équipement 42
curl -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  https://netbox.example.com/api/plugins/folders/folders/ \
  -d '{"assigned_object_type": "dcim.device", "assigned_object_id": 42, "name": "Contrats"}'
```

### Permissions

Permissions NetBox classiques : `netbox_folders.{view,add,change,delete}_{documenttype,folder,document}`, contraintes incluses.
Les modèles de dossiers correspondent à `documenttype` : pour en réserver la gestion à un responsable, ne donner
`add/change/delete_documenttype` qu'à lui.
Le téléchargement passe par `/plugins/folders/documents/<id>/download/`, qui vérifie la permission `view_document`.

Limite connue : comme les pièces jointes images natives de NetBox, le fichier reste aussi accessible par son URL
`/media/netbox-folders/<uuid>/<nom>` à **tout utilisateur connecté** qui connaît cette URL (l'UUID la rend non
devinable, mais ce n'est pas un contrôle d'accès). Le plugin n'affiche jamais cette URL.

### Comportements à connaître

- Un dossier non vide (sous-dossiers ou documents) ne peut pas être supprimé : il faut le vider d'abord.
- **Supprimer l'objet porteur (équipement, baie...) supprime ses dossiers, documents et fichiers**, comme pour les
  journaux et images natifs de NetBox.
- Remplacer le fichier d'un document supprime l'ancien fichier du disque.
- Un dossier ne peut avoir comme parent qu'un dossier du même objet.

### Licence

[Apache 2.0](LICENSE), comme NetBox.

---

## English

NetBox plugin that adds a **Documents** tab to NetBox objects (devices, racks, sites...) to file documents (service
reports, maintenance reports, photos) in a folder tree instead of piling them all on the object.

A document uploaded without a folder is filed automatically under `<year> / <month>` (upload month by default, can be
changed). You can also pick a folder manually or create your own folders.

![Demo](docs/images/demo-en.gif)

### Compatibility

| Plugin | NetBox          | Python |
|--------|-----------------|--------|
| 0.3.1  | 4.7.6 to 4.7.x  | 3.12+  |
| 0.2.1  | 4.7.6 to 4.7.x  | 3.12+  |
| 0.2.0  | 4.7.6 to 4.7.x  | 3.12+  |
| 0.1.0  | 4.7.6 to 4.7.x  | 3.12+  |

Tested on NetBox 4.7.6 and 4.7.7 (fresh install, then upgrade from 4.7.6 to 4.7.7 with the plugin installed).

### Installation

Requirements: `git` installed on the server (`sudo apt install git`), NetBox installed in `/opt/netbox` (standard
install).

```bash
sudo /opt/netbox/venv/bin/pip install "git+https://github.com/matlecat-cmd/netbox-folders.git@v0.3.1"
# so that /opt/netbox/upgrade.sh reinstalls it on every NetBox upgrade:
echo "git+https://github.com/matlecat-cmd/netbox-folders.git@v0.3.1" | sudo tee -a /opt/netbox/local_requirements.txt
```

In `/opt/netbox/netbox/netbox/configuration.py`, only the `PLUGINS` line is required; `PLUGINS_CONFIG` is only needed to
change the defaults below:

```python
PLUGINS = ['netbox_folders']

PLUGINS_CONFIG = {
    'netbox_folders': {
        # Object types that get the "Folders" tab (app_label.model)
        'models': ['dcim.device', 'dcim.rack', 'dcim.site', 'dcim.location', 'dcim.powerpanel', 'dcim.powerfeed'],
        # Maximum upload size, in bytes
        'max_file_size': 25 * 1024 * 1024,
        # Automatic filing: month folder format and month names (stored as-is in the database).
        # Defaults are in French; for English folder names:
        'month_folder_format': '{month_name}',
        'month_names': ['January', 'February', 'March', 'April', 'May', 'June',
                        'July', 'August', 'September', 'October', 'November', 'December'],
    },
}
```

Then:

```bash
cd /opt/netbox/netbox
sudo /opt/netbox/venv/bin/python3 manage.py migrate netbox_folders
sudo /opt/netbox/venv/bin/python3 manage.py collectstatic --no-input
sudo systemctl restart netbox netbox-rq
```

Files are stored under `MEDIA_ROOT/netbox-folders/`: the system user running NetBox must be able to write there
(`sudo chown -R netbox /opt/netbox/netbox/media/`). Include this directory in your backups: the PostgreSQL database only holds
the metadata, not the files.

If a web server sits in front of NetBox, its upload limit applies first: NetBox's `contrib/nginx.conf` sets
`client_max_body_size 25m` (nginx without this directive: 1 MB). The plugin default (25 MB) matches it; if you raise
it, raise the web server limit too.

### Usage

0. Once: **Folders › Folder templates** menu → **Add**, create the folders shared by all devices (e.g. `CR`, `Quotes`,
   `Contracts`).
1. Open a device (or rack...) → **Documents** tab → **Add document**.
2. Pick **File into** (`CR`, `Quotes`...): the document is filed under `<folder> / <year> / <month>`, created if
   needed. A folder template shows up on a device with its first document; after that,
   its **⋯ › Add document** menu files straight into it. Without a folder template: `<year> / <month>`. The suggested month is
   the upload month; you can pick another one (e.g. January reports uploaded in December).
3. To file into a specific (non-template) folder, use that folder's "⋯ › Add document" menu: the form then shows a single, prefilled "File into" field. Use NetBox tags for finer classification. You can also create your own folders and subfolders.

![Upload form](docs/images/document-form.png)

A document that has been filed does not move if its date or details are edited later. Automatic filing reuses a folder
that already has exactly the right name. Creating year/month folders requires the `add_folder` permission; without it,
documents can only be filed into a month folder that already exists.

Month folders are displayed in calendar order. Clicking a document name opens it in a new tab without downloading it
(PDF, images, text; other formats open the document page). On the right, four icons: **download**, **details**,
**edit** and **delete** (last). Each folder also has a **⋯** menu (add document, add subfolder, edit, delete).

Renaming a folder template also renames it on every device; a folder template that holds documents cannot be deleted.

The **Folders** menu holds the folder templates and the list of all documents, with filters (folder template, object, folder, year, date range, search). Documents
show up in NetBox global search (name, description, comments; not the PDF contents). The UI is available in English and
French.

### REST API

- `/api/plugins/folders/document-types/`
- `/api/plugins/folders/folders/`
- `/api/plugins/folders/documents/` (multipart upload)

With a NetBox 4.7 v2 token, `$TOKEN` is `nbt_<key>.<token>` (`Bearer` header). A legacy v1 token uses
`Authorization: Token <token>`.

```bash
# Upload a report filed under <folder template> / <year> / <month> (document_type = folder template ID)
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -F document_type=1 -F assigned_object_type=dcim.device -F assigned_object_id=42 -F filing_year=2026 -F filing_month=1 \
  -F file=@report.pdf https://netbox.example.com/api/plugins/folders/documents/

# Upload a document into folder 12
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -F folder=12 -F "description=Battery replacement" -F file=@report.pdf \
  https://netbox.example.com/api/plugins/folders/documents/

# Create a folder on device 42
curl -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  https://netbox.example.com/api/plugins/folders/folders/ \
  -d '{"assigned_object_type": "dcim.device", "assigned_object_id": 42, "name": "Contracts"}'
```

### Permissions

Standard NetBox permissions: `netbox_folders.{view,add,change,delete}_{documenttype,folder,document}`, constraints included.
Folder templates are the `documenttype` model: to keep them in one person's hands, grant
`add/change/delete_documenttype` to that person only.
Downloads go through `/plugins/folders/documents/<id>/download/`, which checks the `view_document` permission.

Known limitation: like NetBox's native image attachments, the file is also reachable at
`/media/netbox-folders/<uuid>/<name>` by **any logged-in user** who knows that URL (the UUID makes it unguessable, but
it is not an access control). The plugin never displays this URL.

### Good to know

- A folder that is not empty (subfolders or documents) cannot be deleted: empty it first.
- **Deleting the parent object (device, rack...) deletes its folders, documents and files**, like NetBox's native
  journal entries and image attachments.
- Replacing a document's file deletes the old file from disk.
- A folder's parent must belong to the same object.

### License

[Apache 2.0](LICENSE), like NetBox.

# netbox-folders

Plugin NetBox qui ajoute un onglet **Dossiers** sur les objets NetBox (équipements, baies, sites...) pour ranger des
documents (comptes rendus d'intervention, rapports, photos) dans une arborescence, par exemple :

```
CLIM-01
├── 2025
│   ├── 11 - Novembre
│   │   ├── CR_202511_1.pdf
│   │   └── CR_202511_2.pdf
│   └── 12 - Décembre
└── 2026
    └── 03 - Mars
```

## Compatibilité

| Plugin | NetBox          | Python |
|--------|-----------------|--------|
| 0.2.0  | 4.7.6 à 4.7.x   | 3.12+  |
| 0.1.0  | 4.7.6 à 4.7.x   | 3.12+  |

Testé sur NetBox 4.7.6 et 4.7.7 (installation neuve, puis montée de version 4.7.6 → 4.7.7 avec le plugin déjà installé).

## Installation

Depuis le venv de NetBox (`/opt/netbox/venv` dans une installation standard), à partir du dépôt Git :

```bash
source /opt/netbox/venv/bin/activate
pip install "git+https://github.com/matlecat-cmd/netbox-folders.git@v0.2.0"
# pour que /opt/netbox/upgrade.sh le réinstalle à chaque mise à jour de NetBox :
echo "git+https://github.com/matlecat-cmd/netbox-folders.git@v0.2.0" >> /opt/netbox/local_requirements.txt
```

Le dépôt étant privé, le serveur NetBox doit pouvoir s'y authentifier : soit une clé de déploiement SSH en lecture
seule (`git+ssh://git@github.com/matlecat-cmd/netbox-folders.git@v0.2.0`), soit un jeton GitHub à portée minimale.
Ne mettez pas de jeton en clair dans `local_requirements.txt` si d'autres personnes ont accès au serveur.

Dans `configuration.py` :

```python
PLUGINS = ['netbox_folders']

PLUGINS_CONFIG = {
    'netbox_folders': {
        # Objets qui reçoivent l'onglet "Dossiers" (app_label.model)
        'models': ['dcim.device', 'dcim.rack', 'dcim.site', 'dcim.location', 'dcim.powerpanel', 'dcim.powerfeed'],
        # Taille max d'un fichier envoyé par l'interface, en octets
        'max_file_size': 25 * 1024 * 1024,
    },
}
```

Puis :

```bash
cd /opt/netbox/netbox
python3 manage.py migrate netbox_folders
python3 manage.py collectstatic --no-input
sudo systemctl restart netbox netbox-rq
```

Les fichiers sont écrits dans `MEDIA_ROOT/netbox-folders/` : l'utilisateur système qui fait tourner NetBox doit pouvoir y
écrire (`chown -R netbox /opt/netbox/netbox/media/`). Pensez à inclure ce dossier dans vos sauvegardes : la base
PostgreSQL ne contient que les métadonnées, pas les fichiers.

Si un serveur web est devant NetBox, sa limite de taille d'envoi s'applique avant celle du plugin : le fichier
`contrib/nginx.conf` fourni par NetBox fixe `client_max_body_size 25m` (nginx sans cette directive : 1 Mo). La valeur
par défaut du plugin (25 Mo) est alignée dessus ; si vous l'augmentez, augmentez aussi celle du serveur web.

## Utilisation

1. Ouvrir un équipement (ou une baie...) → onglet **Dossiers** → **Ajouter un document**.
2. Laisser **Dossier** vide : le document est rangé automatiquement dans `<année> / <mois>` (ex. `2026 / 12 - Décembre`),
   créés si besoin. Le mois proposé est celui de l'envoi ; on peut en choisir un autre (ex. des CR de janvier envoyés
   en décembre → `2026 / 01 - Janvier`).
3. Ou choisir un dossier existant : le choix manuel est prioritaire. On peut aussi créer ses propres dossiers
   (**Nouveau dossier**, sous-dossiers), par exemple `Contrats`.

Un document déjà rangé ne bouge pas si on modifie ensuite sa date ou ses informations. Le rangement automatique
réutilise un dossier qui porte déjà exactement le bon nom. Créer les dossiers année/mois demande la permission
`add_folder` ; sans elle, on ne peut ranger que dans un mois qui existe déjà.

Les noms des mois et le format du dossier de mois se règlent dans `PLUGINS_CONFIG` (`month_names`,
`month_folder_format`, défaut `'{month:02d} - {month_name}'`).

Menu **Dossiers** : liste de tous les dossiers et documents, filtrables (objet, dossier, année, période, recherche).
Les documents apparaissent dans la recherche globale de NetBox (nom, description, commentaires ; pas le contenu des PDF).

### API REST

Avec un jeton v2 de NetBox 4.7, `$TOKEN` vaut `nbt_<clé>.<jeton>` (en-tête `Bearer`). Un ancien jeton v1 s'utilise
avec `Authorization: Token <jeton>`.

- `/api/plugins/folders/folders/`
- `/api/plugins/folders/documents/` (envoi en multipart)

```bash
# Créer un dossier sur l'équipement 42
curl -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  https://netbox/api/plugins/folders/folders/ \
  -d '{"assigned_object_type": "dcim.device", "assigned_object_id": 42, "name": "2026"}'

# Envoyer un CR rangé automatiquement (mois courant, ou filing_year / filing_month)
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -F assigned_object_type=dcim.device -F assigned_object_id=42 -F filing_year=2026 -F filing_month=1 \
  -F file=@CR.pdf https://netbox/api/plugins/folders/documents/

# Envoyer un compte rendu dans le dossier 12
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -F folder=12 -F date=2026-03-12 -F "description=Remplacement batteries" -F file=@CR.pdf \
  https://netbox/api/plugins/folders/documents/
```

## Permissions

Permissions NetBox classiques : `netbox_folders.{view,add,change,delete}_{folder,document}`, contraintes incluses.
Le téléchargement passe par `/plugins/folders/documents/<id>/download/`, qui vérifie la permission `view_document`.

Limite connue : comme les pièces jointes images natives de NetBox, le fichier reste aussi accessible par son URL
`/media/netbox-folders/<uuid>/<nom>` à **tout utilisateur connecté** qui connaît cette URL (l'UUID la rend non
devinable, mais ce n'est pas un contrôle d'accès). Le plugin n'affiche jamais cette URL.

## Comportements à connaître

- Un dossier non vide (sous-dossiers ou documents) ne peut pas être supprimé : il faut le vider d'abord.
- **Supprimer l'objet porteur (équipement, baie...) supprime ses dossiers, documents et fichiers**, comme pour les
  journaux et images natifs de NetBox.
- Remplacer le fichier d'un document supprime l'ancien fichier du disque.
- Un dossier ne peut avoir comme parent qu'un dossier du même objet.

## Développement

Les migrations ont été générées avec NetBox 4.7.7 et dépendent de `extras.0145` (présente dès 4.7.6).

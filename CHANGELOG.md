# Changelog

## 0.4.0 (en cours, branche `test`)
- Modèles de dossiers (CR, Devis, Contrats…) : créés une fois dans le menu **Dossiers › Modèles de dossiers** (bouton Ajouter),
  utilisables sur tous les équipements. Migration `0003` (modèle technique `DocumentType`, API
  `/api/plugins/folders/document-types/`).
- Formulaire d'envoi : **Ranger dans** un modèle de dossier → rangement automatique « Dossier / Année / Mois ». Un modèle
  de dossier n'apparaît sur un équipement qu'à son premier document ; son menu ⋯ › Ajouter un document range ensuite
  dedans.
- Renommer un modèle de dossier le renomme sur tous les équipements. Un modèle de dossier qui contient des documents ne peut
  pas être supprimé.
- Le menu ne liste plus les dossiers par équipement (ils restent dans l'onglet de chaque objet).
- L'onglet « Dossiers » des équipements devient « Documents ». Le formulaire n'a plus qu'un seul champ « Ranger dans » : modèles de dossiers (+ année/mois) depuis l'onglet, ou dossier existant depuis le menu « ⋯ » d'un dossier et en modification.
- Dans l'onglet, les documents d'un dossier sont triés du plus récemment ajouté au plus ancien. Nouvelle colonne « Étiquettes » (badges NetBox, clic = liste filtrée) ; sans date renseignée, la colonne Date affiche la date d'ajout en gris.
- Correction : la page d'un dossier ou d'un document rattaché à un objet d'un autre plugin (ex. `netbox_contract.contract`) ne plante plus.

## 0.3.1
- Dossiers de mois nommés sans numéro (« Décembre » au lieu de « 12 - Décembre ») et affichés dans l'ordre du calendrier.
  La migration `0002` renomme les dossiers existants à l'ancien format (réversible) ; un dossier à l'ancien format est
  réutilisé par le rangement automatique, sans doublon.
- Visualisation : un clic sur le nom d'un document ouvre les PDF, images et fichiers texte dans le navigateur sans les
  télécharger.
- Arborescence allégée : chevron de dépliage, un menu « ⋯ » par dossier, et sur chaque document quatre icônes
  (télécharger, détails, modifier, supprimer).

## 0.2.1
- Arborescence dépliable avec +/−, boutons modifier et supprimer sur chaque document.
- Formulaires : champs cachés de l'objet porteur masqués, fichier seul champ obligatoire mis en avant.
- Licence Apache 2.0, README français/anglais avec captures et GIF de démo.

## 0.2.0
- Rangement automatique des documents dans `<année> / <mois>` de l'objet (mois de l'envoi par défaut, modifiable).
- Bouton « Ajouter un document » en haut de l'onglet Dossiers ; le choix manuel d'un dossier reste prioritaire.
- API : `folder` facultatif si `assigned_object_type` / `assigned_object_id` sont fournis (+ `filing_year`, `filing_month`).

## 0.1.0
- Dossiers et sous-dossiers sur les objets NetBox, documents avec téléchargement contrôlé, API REST, interface en français.

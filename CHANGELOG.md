# Changelog

## 0.4.0 (en cours, branche `test`)
- Types de document (CR, Devis, Contrats…) : liste éditable dans NetBox (menu Dossiers › Types de document, API
  `/api/plugins/folders/document-types/`). Migration `0003`.
- Rangement automatique sous « Type / Année / Mois » quand un type est choisi à l'envoi (sans type : « Année / Mois »
  comme avant). Un document déposé à la main dans un dossier prend le type de son dossier de premier niveau.
- Renommer un type renomme aussi ses dossiers de premier niveau. Un type utilisé ne peut pas être supprimé.
- Filtre et colonne « Type » dans la liste des documents.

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

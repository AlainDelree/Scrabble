# Changelog — Projet Scrabble (issue #512)

## Issue #512 — Supprimer le mode serveur (prototype téléphone) abandonné

- **Suppression complète** du paquet `src/scrabble/serveur/` (7 fichiers :
  `__init__`, `__main__`, `cli`, `donnees`, `httpd`, `pont`, `securite`),
  de `tests/test_serveur.py` (44 fonctions de test, 52 cas une fois les
  deux `@pytest.mark.parametrize` dépliés) et de
  `docs/contexte/serveur_local.md`. Rien dans le programme principal
  (desktop pywebview) n'important ce paquet, sa suppression ne change
  aucun comportement du jeu.
- `CONTEXTE.md` mis à jour : retrait de la règle décrivant le serveur
  local, de la ligne `serveur/` dans l'architecture et de la ligne
  d'index vers `serveur_local.md`. La note de révision de la règle
  `.audit.json` (qui ne citait plus que l'exception serveur devenue
  caduque) est reformulée sans mentionner le serveur, en gardant la seule
  consigne qui compte : ce fichier reste tenu à la main par Alain, jamais
  modifié depuis une issue. Fichier final : 2739 caractères (sous la
  limite de 3700).
- `docs/contexte/tests.md` : nombre de fichiers de tests corrigé de 45 à
  44 (recompté après suppression de `test_serveur.py`) ; aucune autre
  mention du serveur dans ce fichier.
- `jeu.html` et `jeu.css` : les deux commentaires qui justifiaient le
  masquage du bouton « ↻ Resynchroniser » en portrait (≤480px) par le
  rattrapage automatique du serveur (`scrabble.serveur.pont.
  script_rattrapage`, désormais supprimé) sont reformulés. La règle CSS
  elle-même (`display: none` sur `#btn-rafraichir` dans ce palier) est
  **conservée** : vérifié au harnais Playwright (fenêtre de bureau
  redimensionnable, `resizable=True`) que la rendre visible à 360px de
  large replie la barre système sur 2 lignes (80px au lieu de 36px),
  cassant la hauteur fixe `--barre-portrait-haut` — ce n'était donc pas
  une règle isolée au seul mode serveur. Les autres styles « portrait /
  téléphone » de `jeu.css`/`accueil.css` sont des ajustements responsives
  génériques (fenêtre de bureau redimensionnable), non liés au serveur :
  laissés inchangés.
- Recherche finale des mots-clés (serveur, `scrabblegsm`, 8765,
  `--reseau`, téléphone, hotspot) dans tout le dépôt : plus aucune
  mention du paquet supprimé ; les occurrences restantes sont toutes
  sans rapport (« serveur X » = XWayland dans `backend_graphique.py`,
  « contrôle côté serveur » = validation côté backend Python par
  opposition au JS, dans `accueil.py`/`personnages.py`/`jeu.js`/
  `test_chevalet_rangement.py`/`test_accueil.py`, et commentaires
  responsives génériques « téléphone/portrait » dans `jeu.css`/
  `accueil.css`). `.audit.json` non modifié (tenu à la main par Alain) ;
  son exception SEC-015 pour le serveur local y reste, désormais obsolète
  — à signaler à Alain pour nettoyage manuel. `requirements.txt`,
  `scrabble.spec`, `TACHES.md`, `TODO.md`, `SMOKE_TEST.md` ne
  mentionnaient déjà pas le serveur : rien à y changer.
- `pytest -m "not lent"` : 1468 passés avant → 1416 passés après (−52,
  exactement les tests du serveur retirés), 6 ignorés et 5 désélectionnés
  inchangés dans les deux cas. Aucune assertion assouplie.

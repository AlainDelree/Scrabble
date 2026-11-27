# Changelog — Projet Scrabble (issue #511)

## Issue #511 — Sortir JoueurConfig et ConfigPartie de ui/accueil.py dans un petit module (ARC-004)

- **Nouveau module** `src/scrabble/ui/config_partie.py` (127 lignes) :
  déplacement intégral des dataclasses `JoueurConfig` et `ConfigPartie`
  (~95 lignes), avec les constantes qu'elles utilisent (`MAX_HUMAINS`,
  `MAX_ORDINATEURS`, `PERSONNAGE_DEFAUT`), hors de `src/scrabble/ui/accueil.py`
  (1503 → 1403 lignes). Code, docstrings et commentaires inchangés à
  l'identique (seules les références croisées Sphinx vers `ApiAccueil` et
  `creer_partie` ont été absolutisées en `~scrabble.ui.accueil.ApiAccueil`
  et `~scrabble.moteur.partie.creer_partie`).
- `accueil.py` ré-importe les cinq noms déplacés depuis `config_partie.py` ;
  `MAX_HUMAINS` et `JoueurConfig`, non réutilisés directement dans
  `accueil.py`, sont déclarés dans un `__all__` partiel pour rester
  ré-exportés sans déclencher de faux positif « import inutilisé » (comme
  pour l'issue #510) : `tests/test_accueil.py` continue de les importer
  depuis `scrabble.ui.accueil` sans changement.
- Référence Sphinx mise à jour dans `src/scrabble/moteur/personnages.py`
  (`:class:` de `JoueurConfig`) vers son nouvel emplacement
  `scrabble.ui.config_partie`.
- Aucun test adapté : tous les tests existants (dont
  `tests/test_accueil.py`) continuent de passer sans modification.
- `pytest -m "not lent"` : 1468 passés, 6 ignorés, 5 désélectionnés
  (inchangé). `ruff check --no-cache .` : 0 violation. Nombre total de
  directives noqa/nosec inchangé (62).

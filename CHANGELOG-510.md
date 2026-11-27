# Changelog — Projet Scrabble (issue #510)

## Issue #510 — Extraire la sérialisation de l'état de partie de ui/jeu.py dans un module dédié (ARC-004)

- **Nouveau module** `src/scrabble/ui/serialisation_jeu.py` (671 lignes) :
  déplacement intégral du bloc « Sérialisation de l'état de partie », de
  `serialiser_case` à `serialiser_detail_score` inclus (~650 lignes, 19
  fonctions/constantes), hors de `src/scrabble/ui/jeu.py` (2042 → 1428
  lignes). Code et docstrings inchangés à l'identique, sauf la référence
  du fichier de tests dans le commentaire d'en-tête (`tests/test_jeu.py` →
  `tests/test_jeu_serialisation.py`, exacte depuis l'issue #255).
- `jeu.py` ré-importe les 19 noms déplacés (plus `AVATARS`) depuis
  `serialisation_jeu.py` et les déclare dans `__all__` (comme pour
  l'issue #494) : `jeu.py` n'appelle plus lui-même directement
  `serialiser_case`, `serialiser_plateau`, `calculer_positions`,
  `index_humain_reference`, `calculer_avatars`, `serialiser_joueur_public`,
  `serialiser_chevalet`, `compter_humains`, `classer_score_total`,
  `evaluer_score_total`, `index_panneau_interactif`,
  `revelations_personnages`, `serialiser_dernier_coup` ni
  `serialiser_entree_historique`, mais ces noms restent importables depuis
  `scrabble.ui.jeu` (imports locaux inchangés dans `api_pose.py`,
  `api_diffusion.py`, `api_tirage_ordre.py`, `api_echange.py` et les
  tests). `etat_public`, `obtenir_detail_coup`, `serialiser_historique` et
  `serialiser_detail_score` restent, eux, appelés directement dans le
  reste de `jeu.py` (classe `ApiJeu`).
- Imports de `jeu.py` nettoyés des noms devenus inutiles sur place
  (`hashlib`, `AVATARS_DISPONIBLES`, `obtenir_personnage`,
  `libelle_personnage_partie`, `valeur_lettre`, `TAILLE`, `type_case`),
  repris dans `serialisation_jeu.py` ; `charger_config`, `PlateauPartie`,
  `DetailScore`, `EntreeHistorique`, `Joueur`, `Partie` restent importés
  dans les deux fichiers, chacun les utilisant encore directement.
- **Deux tests adaptés** dans `tests/test_jeu_serialisation.py`
  (`test_avatar_expose_dans_etat_public`,
  `test_avatar_principal_applique_dans_etat_public`) : le monkeypatch
  portait sur `scrabble.ui.jeu.charger_config`, alors que `etat_public`
  (désormais dans `serialisation_jeu.py`) résout `charger_config` comme
  nom global de ce nouveau module et n'était donc plus affecté par ce
  correctif — cible changée vers `scrabble.ui.serialisation_jeu`. Même
  nombre de tests et d'assertions avant/après.
- Aucun changement de comportement, aucune directive `noqa`/`nosec`
  ajoutée ou retirée (9 inchangées), `.audit.json` et aucun fichier de
  configuration ruff/bandit non touchés.
- `ruff check --no-cache .` (racine du worktree) : 0 erreur.
  `pytest -m "not lent"` : 1468 passed, 6 skipped, 5 deselected — résultat
  identique à avant la modification.

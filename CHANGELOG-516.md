# Changelog — Projet Scrabble (issue #516)

## Issue #516 — Personnages (3/3) : harnais, .gitignore, docs et dernières mentions

- **Harnais `scripts/_harness_jeu/`** : suppression de
  `verif_443_personnages.mjs`, `verif_462_accueil_personnages.mjs` et de
  leurs deux captures suivies par git
  (`i443_accueil_personnages_1280x800.png`,
  `i443_jeu_personnages_1280x800.png`). `mock.js` perd le mock
  `obtenir_personnages` (fenêtre « Les personnages », issues #442/#443) —
  aucun autre script du harnais ne l'appelait. Les autres scripts du
  harnais ont été contrôlés (aucun appel à une méthode d'API supprimée) ;
  `shot.mjs` et `verif_confirmation_139.mjs` ont été rejoués sans erreur
  pour confirmer que `mock.js` reste fonctionnel. `verif_issue86.mjs` et
  `verif_largeurs.mjs` échouent toujours (sélecteurs `#verif-dico-popover`/
  `.verif-dico-ancre` obsolètes depuis une refonte antérieure de l'écran de
  jeu, issue #86/#87) — préexistant, sans rapport avec les personnages, non
  traité par cette issue.
- **`.gitignore`** : retrait du bloc personnages (`data/personnages/
  lettre_mots_meral.txt`, `data/personnages/titeuf_mots_favoris.txt`) et
  des deux exceptions `!scripts/_harness_jeu/i443_*personnages*.png`
  devenues sans objet (captures supprimées ci-dessus). Tout le reste
  inchangé, y compris `.rederive_sauvegarde_*` et `A_FAIRE.md`.
- **Documentation** : `data/dictionnaire/README.md` et
  `installeur/scrabble.iss` ne mentionnent plus `data/personnages/` (dossier
  disparu) ni le filtrage par « personnage » (règle d'accès humain au
  dictionnaire complet reformulée en termes de niveau seul).
  `TACHES.md` : retrait de la tâche « Générer
  `tests/empreintes_niveaux_reference.json` » (issue #513), accomplie — le
  fichier existe et est committé (`a1581e1`).
  `docs/contexte/tests.md` : recompté, 43 fichiers `test_*.py` (au lieu de
  44), ~1 000 tests (au lieu de ~1 400, chiffre resté périmé après de
  précédentes évolutions de la suite).
- **Dernières mentions de code** : docstring de
  `src/scrabble/moteur/generateur.py` (`generer_coups`,
  `dictionnaire_validation`) reformulée sans citer un personnage comme
  exemple. `tests/test_accueil_niveaux_visuels.py` (classe
  `TestMasquageHiddenNonEcraseParLeStyle`) : docstring et nom de test
  neutralisés (`.zone-personnage` → exemple générique de sélecteur de
  classe), le test lui-même (règle CSS `[hidden]`) est inchangé.
  La lecture tolérante des anciennes sauvegardes/anciens journaux (clés
  `personnage`/`personnage_aleatoire` ignorées, `stockage.py`,
  `relire_journal_ia.py`, `tests/test_persistance.py`,
  `tests/test_jeu_tour_fin_partie.py`) n'a pas été touchée, comme demandé.
  `scripts/empreinte_niveaux.py` et son test `tests/test_empreintes_niveaux.py`
  n'ont pas été touchés (hors périmètre, servent à toute évolution future de
  l'IA).
- **Suite de tests** : `pytest -m "not lent"` → 977 passed, 5 skipped, 11
  deselected (993 tests collectés au total), aucune assertion assouplie.
- **Mentions restantes de « personnage »** (hors CHANGELOG, toutes
  volontaires) : `scripts/empreinte_niveaux.py` et
  `tests/test_empreintes_niveaux.py` (hors périmètre, outil de référence
  IA) ; `scripts/relire_journal_ia.py`, `src/scrabble/persistance/
  stockage.py`, `tests/test_persistance.py`,
  `tests/test_jeu_tour_fin_partie.py` (lecture tolérante des anciennes
  sauvegardes/journaux, à garder).

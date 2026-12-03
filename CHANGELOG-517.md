# Changelog — Issue #517

## Issue #517 — Nettoyage avant le build 16 : violations ruff et résidus de mesure

- **Ruff (4 violations corrigées)** :
  - `tests/test_moteur_ia.py` : retrait de l'import inutilisé
    `evaluer_coups` (`scrabble.moteur.ia`).
  - `tests/test_moteur_partie.py` : retrait de l'import `random` en tête de
    fichier (ligne 13), inutilisé — le seul usage du module se trouve dans
    `test_creer_partie_tirage_ordre_reordonne_selon_le_tirage`, qui importe
    déjà `random` localement. Pas de fonction de test redéfinie : la
    violation F811 portait uniquement sur l'import, pas sur un test ;
    nombre de tests inchangé.
  - `scripts/empreinte_niveaux.py` : retrait du shebang (ligne 1), le script
    n'étant exécutable que via `python scripts/empreinte_niveaux.py`
    (docstring et `tests/test_empreintes_niveaux.py`), jamais lancé
    directement.
- **5 fichiers `resultats_*.csv` (racine)** retirés du suivi git (résidus
  de mesure, non lus ni référencés par aucun code, test ou script) :
  `resultats_avance_vs_cdm0_ods8.csv`, `resultats_avance_vs_cdm_ancien.csv`,
  `resultats_expert_vs_cdm_ancien.csv`,
  `resultats_intermediaire_vs_cdm0_ods8.csv`,
  `resultats_intermediaire_vs_cdm_ancien.csv`. Conservés sur disque.
- **`.gitignore`** : nouvelle règle `resultats_*.csv`, ajoutée au bloc des
  sorties de script de mesure, pour qu'ils ne reviennent pas sous suivi
  s'ils sont régénérés.

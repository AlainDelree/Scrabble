# Changelog — Projet Scrabble (issue #513)

## Issue #513 — Personnages : cartographie et empreinte de référence des six niveaux

- **Cartographie (rapport, aucun code personnage touché)** : recensement
  complet de ce qui relève des personnages de l'IA (`ia.py`,
  `personnages.py`, `partie.py`, `stockage.py`, `serialisation_jeu.py`,
  `ui/accueil.py`, `ui/jeu.py`, `config_partie.py`, front web
  (`personnages.css`, blocs de `commun.js`/`accueil.js`/`jeu.js`/HTML),
  `scripts/mesurer_force_niveaux.py`, `scripts/_harness_jeu/` (deux
  scripts `.mjs` et leurs captures), 11 fichiers de tests, `.gitignore`)
  vs. ce qui relève des six niveaux et doit rester. Confirmé,
  preuves à l'appui : `ProfilPersonnage`/`profil_pour_niveau` sont
  strictement réservés aux personnages (aucun appelant côté niveau
  seul) ; le personnage « Classique » (profil vide) est bit-à-bit
  identique à l'absence de personnage, y compris sur la consommation du
  générateur aléatoire — la suppression ne devrait donc rien changer aux
  coups joués par les niveaux. `personnage`/`personnage_aleatoire` ne
  sont que deux clés optionnelles dans le JSON de la colonne `joueurs`
  de `stockage.py`, déjà lues avec valeur par défaut (tolérance déjà en
  place, aucune version de cache/schéma concernée).
- **Nouvel outil** `scripts/empreinte_niveaux.py` : joue, pour chacun des
  six niveaux et plusieurs graines fixes, une partie ordinateur contre
  ordinateur (2 joueurs IA du même niveau) via le même chemin que le jeu
  réel sans personnage (`ia.choisir_coup` sans `profil`), et produit une
  empreinte SHA-256 de la suite de coups (position, sens, lettres
  posées, score, passes, échanges) — jamais un mot ni un tirage en
  clair. Aucune dépendance au code des personnages.
- **Nouveau test** `tests/test_empreintes_niveaux.py` : un test rapide
  (hors marqueur `lent`) prouve le déterminisme du mécanisme sur un petit
  Trie synthétique (sans rapport avec le dictionnaire de jeu) ; un test
  `lent`, paramétré par niveau, compare l'empreinte réelle à
  `tests/empreintes_niveaux_reference.json` — ignoré proprement, message
  explicite, si le dictionnaire de jeu ou ce fichier de référence est
  absent.
- **Le dictionnaire de jeu (`data/dictionnaire/`) est absent de ce
  worktree isolé** (comportement attendu, voir `docs/contexte/tests.md`) :
  impossible de générer ici les empreintes réelles de référence.
  `tests/empreintes_niveaux_reference.json` n'a donc **pas** pu être
  produit ni committé par cette issue — tâche ajoutée à `TACHES.md` pour
  qu'il soit généré sur un poste possédant le dictionnaire, avant toute
  suppression des personnages.
- `docs/contexte/tests.md` : ajout de `test_empreintes_niveaux.py` à la
  liste des tests `lent`.

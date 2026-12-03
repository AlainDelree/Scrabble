# Changelog — Projet Scrabble (issue #514)

## Issue #514 — Personnages (1/3) : retrait de l'interface (accueil, jeu, front web)

- **Front web** : suppression du sélecteur de personnage et de la fenêtre
  « Les personnages » (accueil et jeu), des révélations de personnage en fin
  de partie, et de l'affichage du personnage entre parenthèses après le
  prénom de l'ordinateur — qui s'affiche désormais seul. Suppression de
  `personnages.css` et de ses `<link>` dans `accueil.html`/`jeu.html` ; dans
  `accueil.css`/`jeu.css`, seuls les sélecteurs propres aux personnages ont
  été retirés (les avatars du joueur humain sont intacts). L'ajout d'un
  ordinateur depuis l'accueil n'envoie plus que le niveau
  (`api.ajouter_ordinateur(niveau)`).
- **Interface Python** : retrait des méthodes d'API dédiées aux personnages
  côté accueil (`obtenir_personnages`, `interface_personnages_visible`,
  `obtenir_disponibilite_niveaux_personnage`,
  `obtenir_disponibilite_personnage_table`) et côté jeu (`obtenir_personnages`,
  `interface_personnages_visible`), de la logique de personnage dans
  `ApiAccueil.ajouter_ordinateur`/`lancer_partie` et dans
  `ConfigPartie`/`JoueurConfig` (`config_partie.py`), du choix de profil IA
  dans `ui/jeu.py` (le tour d'un ordinateur est désormais appelé sans
  profil, comme le chemin « niveau seul » déjà existant) et des libellés et
  révélations de personnage de `serialisation_jeu.py`. Confirmé : plus
  aucun fichier de `src/scrabble/ui/` n'importe `moteur/personnages.py` ni
  `ProfilPersonnage`.
- **Compatibilité ascendante** : une partie sauvegardée avant ce retrait
  (champs `personnage`/`personnage_aleatoire` toujours lus par la
  persistance, non modifiée ici) continue de se charger et de se jouer,
  l'ordinateur s'affichant avec son seul prénom — nouveau test
  `tests/test_jeu_tour_fin_partie.py::TestJouerToursIaUi::
  test_reprise_ancienne_sauvegarde_avec_personnage_se_joue_normalement`.
- **Tests** : suppression de `tests/test_jeu_personnages.py` et des
  classes/tests dédiés à l'interface des personnages dans `tests/test_accueil.py`
  (`TestApiAccueilPersonnages`, `TestApiAccueilPersonnagesInactifs`,
  `TestApiAccueilDisponibiliteNiveauxPersonnage`,
  `TestApiAccueilDisponibiliteNbJoueursPersonnage`,
  `TestObtenirEtatPersonnageLibelle`, et quelques tests mixtes devenus sans
  objet), dans `tests/test_accueil_niveaux_visuels.py` (un test sur la
  classe CSS `.zone-personnage`, supprimée) et dans
  `tests/test_moteur_personnages.py` (trois tests qui appelaient l'API UI
  disparue — le reste du fichier, qui teste le moteur pur, est intact et
  sera traité à l'issue suivante). Quelques tests mixtes
  (`tests/test_journal_integration.py`, `tests/test_accueil.py`) ont été
  corrigés en place (retrait de la clé `personnage_libelle` d'un dict
  attendu) sans toucher au reste de leur assertion. Le test qui garantit
  que le joueur humain a accès à tout le dictionnaire
  (`tests/test_garde_dictionnaire_humain.py`) n'a pas été touché.
  `pytest -m "not lent"` : 1374 tests sélectionnés avant (45 en échec faute
  de mise à jour des tests après un retrait de code déjà fait), 1331 après,
  tous verts (1325 passés — dont le nouveau test de compatibilité —, 6
  ignorés).
- **Vérification visuelle** (Playwright, script jetable non conservé) :
  accueil et écran de jeu à 1280×800 et en portrait étroit (390×844),
  rendus à partir des fichiers front réels (`accueil.js`/`jeu.js`) et, côté
  jeu, de données produites par le vrai `ApiJeu` Python. Aucune trace de
  personnage sur aucune capture : à l'accueil, six boutons de niveau
  directement sous la liste des joueurs, aucun sélecteur ni lien « Les
  personnages » ; un ordinateur ajouté (« Robot7 ») s'affiche avec
  « Ordinateur (Expert) », sans parenthèse de personnage. En jeu, le
  plateau et les fiches joueurs (« Alain », « Robot7 Expert ») sont
  identiques à l'avant, sans aucun élément personnage.
- **Hors périmètre, non touché** : le moteur (`src/scrabble/moteur/`,
  dont `personnages.py`), la persistance (`stockage.py`), `data/personnages`,
  les scripts de mesure et le harnais Playwright suivi par git
  (`scripts/_harness_jeu/*.mjs` et leurs captures, dont les scripts et
  captures d'issues précédentes qui référencent encore `personnages.css`)
  ainsi que `.gitignore` — traités à la dernière issue de la série.
  `.audit.json` non modifié.

# Changelog — Projet Scrabble (issue #515)

## Issue #515 — Personnages (2/3) : retrait du moteur, la persistance et les scripts de mesure

- **Moteur** : suppression de `src/scrabble/moteur/personnages.py`. Dans
  `ia.py`, retrait de `ProfilPersonnage` et du paramètre `profil` (ainsi que
  `dictionnaire_complet`) de `choisir_coup`/`evaluer_coups`/
  `_score_strategique`/`_trier_par_score_strategique`/`_choisir_top5`/
  `_choisir_intermediaire`/`_choisir_facile`/`_choisir_debutant`, et des
  fonctions devenues sans appelant (`_generer_coups_candidats`,
  `_tirer_dans_tranche`, `_mot_connu_vocabulaire_long`/`_court`,
  `_mot_principal`). Comportement du chemin « sans profil » strictement
  inchangé, y compris l'ordre et le nombre des appels au générateur
  aléatoire (`rng.choice(...)`/`rng.choices(...)` identiques avant/après).
  Dans `partie.py`, retrait de `Joueur.personnage`/`personnage_aleatoire`,
  du paramètre `personnages_ia`/`generateur_aleatoire` de `creer_partie`,
  du tirage de personnage, et du paramètre `profil` de `jouer_tour_ia`
  (et du calcul de `dictionnaire_complet` associé). Aucun réglage de
  niveau (malus de longueur, bonus de cases premium, poids de reste,
  résolution de palier de vocabulaire) n'a été touché : ces tables restent
  partagées avec les niveaux.
- **Données** : suppression de `data/personnages/lettre_mots_favoris.txt`
  (seul fichier de `data/personnages/` suivi par git — les autres fichiers
  du dossier, gitignorés, n'existaient pas dans ce worktree).
- **Persistance** : `stockage.py` n'écrit plus les champs `personnage`/
  `personnage_aleatoire` dans le JSON des joueurs, mais continue de lire
  sans erreur une partie enregistrée avec ces clés (simplement ignorées,
  lecture par clé explicite). Aucun changement de schéma ni de version de
  cache. Nouveau test
  `tests/test_persistance.py::test_reprise_ancienne_sauvegarde_avec_cles_personnage`
  qui injecte ces clés directement en base puis recharge la partie.
  `journal.py` n'écrivait déjà aucun champ personnage — rien à changer.
- **Scripts de mesure** : `scripts/mesurer_force_niveaux.py` perd
  `--personnage-a`/`--personnage-b`, `ConfigJoueur.personnage`/`profil()`,
  et la colonne de style « mot favori » (`coups_mot_favori`,
  `part_mot_favori`, uniquement alimentée par un personnage) — le
  comportement « niveau seul » (vocabulaire, malus/bonus/poids-leave
  surchargés, indicateurs de style restants) est inchangé.
  `scripts/relire_journal_ia.py` n'affiche plus le prénom de personnage
  dans le libellé d'un joueur IA (le registre a disparu) mais continue de
  lire d'anciens journaux portant la clé `personnage` (simplement
  ignorée). `scripts/empreinte_niveaux.py` (outil de référence de l'issue
  #513) n'a pas été modifié : il appelait déjà `ia.choisir_coup` sans
  `profil`, donc rien n'y était cassé.
- **Tests** : suppression de `tests/test_moteur_personnages.py` et des
  tests/classes dédiés aux personnages dans `tests/test_moteur_ia.py`
  (`TestProfilPersonnageNeutre`, `TestProfilPersonnageSurcharge`,
  `TestVocabulaireLong`, `TestMotsFavoris`, `TestNeutraliteTirage`,
  `TestTirageSPondereDansLaTranche`, `TestNeutraliteTirageFavori`,
  `TestTirageSPondereFavoriDansLaTranche`, `TestMotConnuVocabulaireLong`,
  `TestPartVocabulaireLong`, `TestMotConnuVocabulaireCourt`,
  `TestPartVocabulaireCourt`), dans `tests/test_moteur_partie.py` (choix
  de personnage explicite/aléatoire, restriction par taille de table,
  conservation du personnage au « Recommencer », transmission de `profil`
  à `jouer_tour_ia`, câblage du vocabulaire long), dans
  `tests/test_persistance.py` (sérialisation de `personnage`/
  `personnage_aleatoire`, remplacé par le nouveau test de compatibilité
  ci-dessus), dans `tests/test_mesurer_force_niveaux_style.py` (indicateur
  « mot favori ») et dans `tests/test_garde_dictionnaire_humain.py`
  (`TestCoherenceMotsJouesParOrdinateur`, qui ne testait que
  `mots_favoris`/`vocabulaire_long` — mécanisme disparu). Le test qui
  garantit que l'humain a accès à tout le dictionnaire reste intact :
  `TestValidationHumaineIdentiqueQuelleQueSoitLaConfiguration`,
  `TestIdentiteDictionnaireValidation` et `TestGardeOptionBelgicisme`
  couvrent désormais tous les niveaux (la dimension personnage de leur
  paramétrage a disparu avec le registre, aucune assertion assouplie).
  Un test mixte supplémentaire, hors liste de l'issue mais cassé par le
  retrait des champs `Joueur.personnage`/`personnage_aleatoire`, a été
  adapté : `tests/test_jeu_tour_fin_partie.py::TestJouerToursIaUi::
  test_reprise_ancienne_sauvegarde_avec_personnage_se_joue_normalement`
  simule maintenant l'ancien format par injection SQLite plutôt que par
  des kwargs `Joueur` disparus. `pytest -m "not lent"` : 1331 tests
  sélectionnés avant cette issue, 982 après (349 tests de personnages
  retirés), tous verts (977 passés, 5 ignorés), aucune assertion
  assouplie.
- **Empreintes de référence (point 6 de l'issue)** : le dictionnaire de
  jeu réel est absent de ce worktree isolé (`data/dictionnaire/` vide,
  comme attendu) — `pytest -m lent tests/test_empreintes_niveaux.py` n'a
  donc pas pu être lancé ; Alain le lancera lui-même. Justification par le
  code à la place : toutes les branches retirées de `ia.py` et `partie.py`
  n'étaient actives QUE si `profil`/`personnages_ia` était renseigné
  (`if profil is not None:` dans `_score_strategique`, `if dictionnaire_complet
  is not None and (...)`  dans l'ex-`_generer_coups_candidats`, `if
  poids_tirage_scrabble is None and not favori_actif: return rng.choice(...)`
  dans l'ex-`_tirer_dans_tranche`, `if personnages_ia is not None and ...`
  dans `creer_partie`) — jamais exercées par un appel sans ce paramètre.
  Le diff de `ia.py` confirme qu'aucun appel à `rng.choice`/`rng.choices`
  n'a été ajouté, retiré ou déplacé sur le chemin sans profil : les cinq
  fonctions `_choisir_*` appellent désormais directement
  `rng.choice(coups[:taille]).coup`, exactement ce que l'ex-
  `_tirer_dans_tranche(tranche, rng, None)` renvoyait déjà (`if
  poids_tirage_scrabble is None and not favori_actif: return
  rng.choice(tranche).coup`) — seul l'appel intermédiaire disparaît, pas son
  comportement ni sa consommation d'aléa.
- **Recherche de mentions résiduelles** : les occurrences restantes de
  « personnage »/`ProfilPersonnage`/`profil_pour_niveau`/`personnages_ia`
  dans `src/`, `scripts/`, `tests/` sont toutes volontaires :
  `src/scrabble/persistance/stockage.py` (commentaire sur la lecture
  tolérante des anciennes clés) ; `scripts/relire_journal_ia.py` (idem,
  lecture tolérante d'anciens journaux) ; `scripts/empreinte_niveaux.py`
  (docstring historique de l'issue #513, outil non modifié) ;
  `src/scrabble/moteur/generateur.py` (exemple générique dans la
  docstring de `dictionnaire_validation`, mécanisme indépendant des
  personnages, hors périmètre) ; `tests/test_jeu_tour_fin_partie.py` et
  `tests/test_persistance.py` (nouveaux tests de compatibilité ascendante
  nommés ci-dessus) ; `tests/test_empreintes_niveaux.py` (contexte de
  l'outil de référence de l'issue #513, non touché) ;
  `tests/test_accueil_niveaux_visuels.py` (sélecteur CSS `.zone-personnage`,
  sans rapport avec le moteur). Le harnais `scripts/_harness_jeu/` (`.mjs`,
  `mock.js`, captures PNG) et `.gitignore` sont hors périmètre de cette
  issue (traités à l'issue suivante). `.audit.json` non modifié, aucun mot
  du dictionnaire dans ce rapport.

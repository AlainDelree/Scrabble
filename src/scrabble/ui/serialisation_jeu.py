"""Sérialisation de l'état de partie vers des structures JSON (ui ↔ moteur).

Extrait de ``ui/jeu.py`` (issue #510, ARC-004) : ``jeu.py`` dépassait le seuil
de taille recommandé, et ce bloc en était la partie la plus facilement
isolable — volontairement pur et sans aucune dépendance à pywebview, déjà
couvert par ``tests/test_jeu_serialisation.py`` (issue #255). Le type de
chaque case provient de :func:`scrabble.regles.plateau.type_case` — il n'est
PAS redéfini côté JS.

Toutes les fonctions et constantes de ce module restent importables depuis
:mod:`scrabble.ui.jeu`, qui les ré-exporte (voir son ``__all__``) : plusieurs
mixins ``api_*.py`` continuent de les importer localement depuis ce module
historique.
"""

from __future__ import annotations

import hashlib
from typing import Any

from scrabble.config import AVATARS_DISPONIBLES, charger_config
from scrabble.moteur.partie import EntreeHistorique, Joueur, Partie
from scrabble.moteur.personnages import libelle_personnage_partie, obtenir_personnage
from scrabble.moteur.plateau_partie import PlateauPartie
from scrabble.moteur.score import DetailScore
from scrabble.regles.lettres import JOKER, valeur_lettre
from scrabble.regles.plateau import TAILLE, type_case


def serialiser_case(plateau: PlateauPartie, ligne: int, colonne: int) -> dict[str, Any]:
    """Sérialise une case : son type de bonus et la tuile éventuellement posée.

    Le champ ``type`` est la valeur du :class:`~scrabble.regles.plateau.TypeCase`
    (``"MT"``, ``"MD"``, ``"LT"``, ``"LD"``, ``"centre"`` ou ``"normale"``). Si
    la case porte une tuile, ``lettre`` est la lettre affichée, ``joker`` dit si
    c'est un joker (valeur nulle) et ``valeur`` est le nombre de points de la
    tuile (0 pour un joker, cohérent avec le chevalet — voir
    :func:`serialiser_chevalet`) ; sinon ``lettre`` vaut ``None`` et ``valeur``
    vaut 0. Le JS affiche cette ``valeur`` en indice sur la tuile posée
    (classe CSS ``.tuile-valeur``), comme sur les lettres du chevalet/brouillon.
    """
    tuile = plateau.tuile(ligne, colonne)
    if tuile is None or tuile.joker:
        valeur = 0
    else:
        valeur = valeur_lettre(tuile.lettre)
    return {
        "type": type_case(ligne, colonne).value,
        "lettre": tuile.lettre if tuile is not None else None,
        "joker": bool(tuile.joker) if tuile is not None else False,
        "valeur": valeur,
    }


def serialiser_plateau(plateau: PlateauPartie) -> list[list[dict[str, Any]]]:
    """Sérialise les ``TAILLE`` × ``TAILLE`` cases du plateau en lignes de cases."""
    return [
        [serialiser_case(plateau, ligne, colonne) for colonne in range(TAILLE)]
        for ligne in range(TAILLE)
    ]


# Slots attribués aux autres joueurs, indexés par leur rang *relatif* au joueur
# humain de référence dans l'ordre de jeu (issues #122 puis #195). La clé est
# l'effectif total ; la valeur donne, pour le 1er, 2e, 3e joueur *après* la
# référence dans l'ordre de jeu, le slot à occuper dans la zone B de la marge
# gauche.
#
# Depuis la refonte en 4 zones (#186), les fiches ne sont plus disposées
# spatialement autour du plateau : elles sont EMPILÉES verticalement dans la
# marge gauche, dans l'ordre DOM des slots — de haut en bas : ``haut`` →
# ``gauche`` → ``droite`` → ``bas`` (voir ``jeu.html``/``jeu.css``, ``.slot`` et
# ``.slot:empty { display: none }`` qui replie les slots inutilisés). Les noms de
# slots sont donc devenus de simples repères de RANG vertical (« 1er, 2e, 3e slot
# à partir du haut »), l'ancienne sémantique spatiale « côté du plateau » étant
# obsolète.
#
# On veut que la lecture de haut en bas suive l'ORDRE DE JEU : le joueur qui joue
# juste après l'humain de référence en haut, puis les suivants dans l'ordre, la
# référence restant toujours en bas (slot ``bas``, comportement acquis #33/#99).
# On mappe donc le rang relatif k directement sur les slots du haut vers le bas :
# k=1 → ``haut``, k=2 → ``gauche``, k=3 → ``droite`` ; la référence occupe
# ``bas``.
SEQUENCES_POSITIONS = {
    2: ("haut",),
    3: ("haut", "gauche"),
    4: ("haut", "gauche", "droite"),
}


def index_humain_reference(joueurs: list[Joueur]) -> int:
    """Index du **joueur humain de référence** : le premier joueur ``humain``.

    Source de vérité unique du « joueur humain de référence » (issue #99) — celui
    dont le panneau du bas (chevalet) est toujours visible et réarrangeable, y
    compris hors de son tour, et dont on expose les lettres au panneau chevalet.
    Reprend exactement la règle déjà utilisée pour la position ``"bas"`` : le
    premier joueur ``humain`` de la liste, ou l'index ``0`` s'il n'y a aucun
    humain (cas théorique / test). Réutilisée par :func:`calculer_positions`
    (placement au bas du plateau), par :meth:`ApiJeu._etat_chevalet` et par la
    garde de tour des mutations de pose (:meth:`ApiJeu._refuser_hors_tour`) — plus
    aucune duplication de ce ``next(...)`` ailleurs dans le module.
    """
    return next(
        (index for index, joueur in enumerate(joueurs) if joueur.humain), 0
    )


def calculer_positions(joueurs: list[Joueur]) -> list[str]:
    """Slot vertical de chaque joueur dans la marge gauche (index → slot).

    Renvoie une liste parallèle à ``joueurs`` où l'élément ``i`` est le slot
    (``"bas"``, ``"haut"``, ``"gauche"`` ou ``"droite"``) assigné au joueur
    d'index ``i``. Depuis la refonte en 4 zones (#186) ces noms ne désignent plus
    un côté du plateau mais un RANG dans l'empilement vertical de la zone B (de
    haut en bas : ``haut`` → ``gauche`` → ``droite`` → ``bas`` ; voir
    :data:`SEQUENCES_POSITIONS`). Règle (issues #33, #122 puis #195), avec une
    seule source de vérité côté Python :

    * Le **joueur humain de référence** — le premier joueur ``humain`` de la
      liste ``joueurs`` — est toujours en ``"bas"`` (dernière fiche, en bas de la
      pile, face à l'écran). S'il n'y a aucun humain (cas théorique / test), le
      premier joueur tient ce rôle.
    * Tous les autres joueurs (humains et ordinateurs confondus) s'empilent
      **dans l'ordre de jeu**, du haut vers le bas, selon leur rang *relatif* à
      la référence : le joueur qui joue juste après la référence occupe la fiche
      du haut, le suivant celle d'en dessous, et ainsi de suite jusqu'à revenir
      à la référence en bas. L'ordre de jeu étant déjà encodé dans l'ordre de la
      liste ``joueurs`` (le tirage d'ordre l'a réordonnée), la lecture de haut en
      bas suit l'ordre de jeu réel — y compris quand l'humain n'est pas le
      premier à jouer.

    Cas particuliers : liste vide → ``[]`` ; un seul joueur → ``["bas"]`` (aucune
    autre fiche).
    """
    if not joueurs:
        return []
    n = len(joueurs)
    positions = [""] * n
    reference = index_humain_reference(joueurs)
    positions[reference] = "bas"
    sequence = SEQUENCES_POSITIONS.get(n, ())
    for k in range(1, n):
        positions[(reference + k) % n] = sequence[k - 1]
    return positions


# Bibliothèque d'avatars SVG (issue #34). Chaque identifiant correspond à un
# fichier ``web/avatars/<id>.svg`` (portraits stylisés originaux, un jeu de
# traits distinctifs par avatar). Une quinzaine suffit largement à garantir
# l'absence de doublon avec au plus 4 joueurs par partie. L'ordre de cette liste
# fait partie du contrat déterministe : ne pas la réordonner sans raison. La
# définition (source de vérité unique) vit désormais dans ``scrabble.config``
# (issue #143), partagée avec les réglages ; on la ré-exporte ici sous son nom
# historique ``AVATARS`` pour ne pas casser les usages existants.
AVATARS: tuple[str, ...] = AVATARS_DISPONIBLES


def _graine_avatar(joueur: Joueur, index: int) -> int:
    """Graine stable (indépendante de l'exécution) pour le choix d'avatar.

    Dérivée du nom du joueur **et** de son index dans la partie : deux joueurs
    homonymes reçoivent ainsi des graines différentes. On passe par ``hashlib``
    plutôt que par ``hash()`` intégré, dont la valeur varie d'un processus à
    l'autre (``PYTHONHASHSEED``) — la reproductibilité inter-exécutions n'est pas
    exigée ici mais elle rend les tests et le débogage plus simples.
    """
    cle = f"{index}\x00{joueur.nom}".encode()
    return int.from_bytes(
        hashlib.md5(cle, usedforsecurity=False).digest()[:8], "big"
    )


def calculer_avatars(
    joueurs: list[Joueur], avatar_principal: str = ""
) -> list[str]:
    """Avatar attribué à chaque joueur autour du plateau (index → identifiant).

    Renvoie une liste parallèle à ``joueurs`` où l'élément ``i`` est l'identifiant
    d'avatar (voir :data:`AVATARS`) assigné au joueur d'index ``i``. Comme
    :func:`calculer_positions`, c'est **une seule source de vérité** côté Python,
    consommée telle quelle par l'UI (aucune logique d'attribution dupliquée en
    JS). Propriétés garanties (issue #34) :

    * **Déterminisme** : l'attribution ne dépend que de la liste ``joueurs`` (nom
      + rang) et de ``avatar_principal``, donc un même appel sur une même partie
      rend toujours le même résultat — pas de ré-tirage à chaque rafraîchissement
      d'écran.
    * **Absence de doublon** tant qu'il reste des avatars libres : chaque joueur
      vise l'avatar de sa graine puis, s'il est déjà pris, un sondage linéaire
      lui trouve le prochain avatar libre. Avec ≤ 4 joueurs et 15 avatars, aucun
      doublon n'est possible.
    * **Dégradation propre** si le nombre de joueurs dépassait celui des avatars
      (cas théorique, impossible avec ``MAX_JOUEURS`` = 4) : le sondage échoue,
      on retombe sur l'avatar préféré et un doublon est toléré plutôt que de
      planter.

    Choix d'avatar du joueur humain (issue #143) : si ``avatar_principal`` est un
    identifiant connu **et** que la partie compte au moins un joueur humain, cet
    avatar est attribué d'office au **joueur humain de référence** (voir
    :func:`index_humain_reference`) et retiré du pool avant le tirage des autres
    joueurs. Aucun ordinateur ne peut donc recevoir l'avatar choisi par
    l'humaine. Un ``avatar_principal`` vide ou inconnu (ou une partie sans humain)
    laisse l'attribution historique inchangée.
    """
    nb = len(AVATARS)
    assignes: list[str] = [""] * len(joueurs)
    pris: set[int] = set()

    # Réservation éventuelle de l'avatar choisi au joueur humain de référence.
    reference = index_humain_reference(joueurs) if joueurs else -1
    reserver = (
        avatar_principal in AVATARS
        and any(joueur.humain for joueur in joueurs)
    )
    if reserver:
        indice_reserve = AVATARS.index(avatar_principal)
        pris.add(indice_reserve)
        assignes[reference] = AVATARS[indice_reserve]

    for index, joueur in enumerate(joueurs):
        if reserver and index == reference:
            continue  # avatar déjà attribué d'office à l'humain de référence
        prefere = _graine_avatar(joueur, index) % nb
        choix = prefere
        for pas in range(nb):
            candidat = (prefere + pas) % nb
            if candidat not in pris:
                choix = candidat
                break
        pris.add(choix)
        assignes[index] = AVATARS[choix]
    return assignes


def serialiser_joueur_public(
    joueur: Joueur,
    index: int,
    courant: bool,
    position: str | None = None,
    avatar: str | None = None,
    reveler_personnage: bool = False,
) -> dict[str, Any]:
    """Sérialise les infos **publiques** d'un joueur (sans révéler ses lettres).

    Contient le nombre de lettres du chevalet (``nb_lettres``) mais **jamais**
    leur identité : l'affichage masqué peut ainsi montrer le bon nombre de
    rectangles grisés sans rien dévoiler. ``position`` est le slot d'empilement
    vertical assigné au joueur (voir :func:`calculer_positions`) : l'UI place la
    fiche du joueur dans ce slot (une seule source de vérité, calculée côté
    Python), la lecture de haut en bas suivant l'ordre de jeu (issue #195).
    ``avatar`` est l'identifiant du portrait SVG attribué (voir
    :func:`calculer_avatars`), également calculé côté Python.

    ``personnage_libelle`` (issue #441) est le texte à afficher entre
    parenthèses après ``nom`` — vide pour Classique (ou l'absence de
    personnage) — voir :func:`~scrabble.moteur.personnages.
    libelle_personnage_partie`. ``nom`` lui-même reste **toujours** le
    prénom seul : seul l'affichage ajoute le personnage, ni l'historique des
    coups ni les sauvegardes n'en sont affectés. ``reveler_personnage``
    (``partie.terminee``, voir :func:`etat_public`) ne change le libellé que
    pour un personnage tiré au hasard, révélé en fin de partie.
    """
    return {
        "index": index,
        "nom": joueur.nom,
        "personnage_libelle": libelle_personnage_partie(
            joueur.personnage, joueur.personnage_aleatoire, reveler_personnage
        ),
        "humain": joueur.humain,
        "niveau": joueur.niveau.name if joueur.niveau is not None else None,
        "score": joueur.score,
        "nb_lettres": len(joueur.chevalet),
        "courant": courant,
        "position": position,
        "avatar": avatar,
    }


def serialiser_chevalet(joueur: Joueur) -> list[dict[str, Any]]:
    """Sérialise le chevalet d'un joueur : lettre, valeur et drapeau joker.

    Un joker (jeton :data:`~scrabble.regles.lettres.JOKER`) n'a pas encore de
    lettre attribuée sur le chevalet : il est renvoyé avec ``lettre`` = ``"*"``,
    ``valeur`` = 0 et ``joker`` = ``True``.
    """
    return [
        {
            "lettre": jeton,
            "valeur": valeur_lettre(jeton),
            "joker": jeton == JOKER,
        }
        for jeton in joueur.chevalet
    ]


def compter_humains(partie: Partie) -> int:
    """Nombre de joueurs **humains** dans la partie (champ ``Joueur.humain``).

    Sert à décider si le bouton « voir mes lettres » a un sens : avec un seul
    humain, il n'y a personne à qui cacher son chevalet, donc l'UI l'affiche
    directement sans bouton bascule ni état masqué. Avec deux humains ou plus,
    le chevalet reste masqué par défaut (confidentialité entre adversaires).
    """
    return sum(1 for joueur in partie.joueurs if joueur.humain)


# Seuils officiels d'évaluation du score total combiné en fin de partie
# (livret de règles Jeux Spear, page 10, issue #137). Un total combiné
# (somme des scores finaux de tous les joueurs) est jugé :
#   >= 700         → « Excellent score »
#   600 .. 699     → « Très bon score »
#   500 .. 599     → « Bon score »
#   < 500          → aucun qualificatif (la règle n'en définit pas)
# Les seuils portent sur le total combiné : ils sont volontairement
# indépendants du nombre de joueurs. La règle cite des seuils individuels
# (125-150 à 4 joueurs, 250-300 à 2 joueurs) qui sont exactement 500-600
# divisés par le nombre de joueurs ; comparer le total combiné aux seuils
# fixes est donc strictement équivalent à comparer la moyenne individuelle
# aux mêmes seuils divisés par le nombre de joueurs — d'où une seule
# classification, présentée à titre indicatif aussi en moyenne par joueur.
SEUIL_BON_SCORE = 500
SEUIL_TRES_BON_SCORE = 600
SEUIL_EXCELLENT_SCORE = 700


def classer_score_total(total_combine: int) -> str | None:
    """Qualificatif officiel du total combiné, ou ``None`` en dessous de 500.

    Applique les seuils :data:`SEUIL_BON_SCORE` / :data:`SEUIL_TRES_BON_SCORE`
    / :data:`SEUIL_EXCELLENT_SCORE` (issue #137). Ne dépend **que** du total
    combiné, jamais du nombre de joueurs (voir la note sur les seuils).
    """
    if total_combine >= SEUIL_EXCELLENT_SCORE:
        return "Excellent score"
    if total_combine >= SEUIL_TRES_BON_SCORE:
        return "Très bon score"
    if total_combine >= SEUIL_BON_SCORE:
        return "Bon score"
    return None


def evaluer_score_total(joueurs: list[Joueur]) -> dict[str, Any]:
    """Évalue le total combiné des scores finaux de tous les joueurs (issue #137).

    Renvoie un dictionnaire sérialisable pour l'UI :

    * ``total`` : somme des scores finaux (déductions/bonus de fin de partie
      déjà appliqués, issue #130) ;
    * ``nb_joueurs`` : nombre de joueurs pris en compte ;
    * ``moyenne`` : score individuel de référence (``total / nb_joueurs``),
      arrondi à l'entier le plus proche, à afficher à titre indicatif ;
    * ``qualificatif`` : « Bon score » / « Très bon score » / « Excellent
      score » selon les seuils officiels, ou ``None`` en dessous de 500.

    La moyenne ne donne **pas** lieu à une classification distincte : elle est
    mathématiquement équivalente au total combiné rapporté au même nombre de
    joueurs (voir la note sur les seuils).
    """
    total = sum(joueur.score for joueur in joueurs)
    nb_joueurs = len(joueurs)
    moyenne = round(total / nb_joueurs) if nb_joueurs else 0
    return {
        "total": total,
        "nb_joueurs": nb_joueurs,
        "moyenne": moyenne,
        "qualificatif": classer_score_total(total),
    }


def index_panneau_interactif(partie: Partie) -> int | None:
    """Index du joueur dont le panneau du bas expose le chevalet **interactif**.

    Correction du défaut d'exposition du tour IA (issue #35). Le panneau du bas
    (chevalet, brouillon, pose clic-clic, valider/annuler, échanger) ne doit
    jamais donner accès au chevalet d'un ordinateur :

    * Si le joueur **courant** est humain — que ce soit l'unique humain ou, en
      multi-humains, celui à qui c'est le tour — le panneau du bas le suit et
      renvoie son index : le panneau est interactif pour cet humain.
    * Si le joueur courant est un **ordinateur**, la fonction renvoie ``None`` :
      aucun chevalet n'est alors exposé ni manipulable ; l'UI passe en mode
      « attente » (message d'attente + bouton « ▶ Jouer » dans la fiche de
      l'ordinateur courant, issue #149).

    Garantie structurelle : la valeur renvoyée ne désigne **jamais** un
    ordinateur. C'est la seule source de vérité (côté Python) du choix « panneau
    interactif ou attente », consommée telle quelle par l'UI.
    """
    joueur = partie.joueur_courant()
    return partie.index_courant if joueur.humain else None


def revelations_personnages(partie: Partie) -> list[dict[str, Any]]:
    """Identité des ordinateurs dont le personnage a été tiré au hasard (issue #440, lot D).

    Renvoie une liste vide tant que la partie n'est pas terminée : l'identité
    d'un choix « Aléatoire » (:attr:`~scrabble.moteur.partie.Joueur.
    personnage_aleatoire`) ne doit jamais fuiter pendant la partie via
    :func:`etat_public`, diffusé en continu. Une fois la partie terminée,
    chaque entrée est ``{"nom", "personnage_prenom", "personnage_description"}``
    — ``nom`` est le prénom affiché pendant toute la partie (celui tiré par
    :func:`~scrabble.ui.noms_ordinateur.tirer_prenoms`, pas celui du
    personnage, voir ``ApiAccueil.ajouter_ordinateur``), les deux autres
    champs viennent du personnage réellement tiré
    (:func:`~scrabble.moteur.personnages.obtenir_personnage`). Un personnage
    choisi explicitement (``personnage_aleatoire`` faux) n'a rien à révéler :
    son nom l'annonçait déjà pendant toute la partie.
    """
    if not partie.terminee:
        return []
    resultat = []
    for joueur in partie.joueurs:
        if joueur.humain or not joueur.personnage_aleatoire:
            continue
        try:
            personnage = obtenir_personnage(joueur.personnage)
        except KeyError:  # pragma: no cover - défense en profondeur
            continue
        resultat.append(
            {
                "nom": joueur.nom,
                "personnage_prenom": personnage.prenom,
                "personnage_description": personnage.description,
            }
        )
    return resultat


def etat_public(partie: Partie, id_partie: int | None) -> dict[str, Any]:
    """État complet de la partie **sans aucune identité de lettre de chevalet**.

    C'est la vue partagée affichable par tous : plateau, scores, joueur courant,
    jetons restants dans le sac et état de fin. Les chevalets n'y figurent que
    par leur taille (``nb_lettres``) ; leur contenu ne s'obtient que via
    :meth:`ApiJeu.obtenir_chevalet`, un joueur à la fois.

    ``nb_humains`` (nombre de joueurs humains) permet à l'UI de n'afficher le
    bouton « voir mes lettres » que lorsqu'il y a au moins deux humains.
    ``tour_humain`` dit si le joueur courant est humain (panneau interactif) ou
    un ordinateur (panneau en attente) ; ``index_panneau`` est l'index du joueur
    dont le chevalet est exposé, ou ``None`` pendant un tour d'ordinateur (voir
    :func:`index_panneau_interactif`, issue #35).

    ``evaluation_score`` (issue #137) n'est renseigné qu'en fin de partie : il
    porte le total combiné des scores, son qualificatif officiel éventuel et le
    score individuel de référence (voir :func:`evaluer_score_total`) ; ``None``
    tant que la partie n'est pas terminée.

    ``historique`` a été retiré de cette charge (issue #364, suite de #363) :
    l'**intégralité** de l'historique (mots, scores, détail complet de chaque
    coup) était retransmise à **chaque** diffusion continue, une charge non
    bornée qui croît avec la longueur de la partie — suspectée de contribuer à
    un ``SyntaxError`` en fin de partie (payload trop volumineux). Ne subsistent
    ici que :

    * ``nb_historique`` : le seul **compteur** de coups joués, suffisant pour le
      panneau « Derniers coups » replié (badge du nombre) ;
    * ``dernier_coup`` (:func:`serialiser_dernier_coup`) : un résumé minimal du
      DERNIER coup seul (positions posées, score, drapeau scrabble), de taille
      bornée, nécessaire à l'animation de pose et à la surbrillance persistante
      du dernier coup joué — sans le détail complet du score.

    La liste complète des coups (sans détail) et le détail d'un coup donné se
    chargent désormais à la demande, respectivement via
    :meth:`ApiJeu.obtenir_historique` (dépliage du panneau) et
    :meth:`ApiJeu.obtenir_detail_coup` (clic sur une ligne).
    """
    positions = calculer_positions(partie.joueurs)
    avatar_principal = charger_config().get("avatar_principal", "")
    avatars = calculer_avatars(partie.joueurs, avatar_principal)
    return {
        "id_partie": id_partie,
        "taille": TAILLE,
        "plateau": serialiser_plateau(partie.plateau),
        "joueurs": [
            serialiser_joueur_public(
                joueur,
                index,
                index == partie.index_courant,
                positions[index],
                avatars[index],
                reveler_personnage=partie.terminee,
            )
            for index, joueur in enumerate(partie.joueurs)
        ],
        "index_courant": partie.index_courant,
        "jetons_sac": partie.sac.jetons_restants(),
        "nb_humains": compter_humains(partie),
        "tour_humain": partie.joueur_courant().humain,
        "index_panneau": index_panneau_interactif(partie),
        "terminee": partie.terminee,
        "gagnants": [j.nom for j in partie.gagnants] if partie.terminee else [],
        "evaluation_score": (
            evaluer_score_total(partie.joueurs) if partie.terminee else None
        ),
        "revelations_personnages": revelations_personnages(partie),
        "nb_historique": len(partie.historique),
        "dernier_coup": serialiser_dernier_coup(partie),
    }


def serialiser_dernier_coup(partie: Partie) -> dict[str, Any] | None:
    """Résumé minimal du **dernier** coup, pour l'animation côté plateau.

    Contrairement à :func:`serialiser_historique` (retiré de la diffusion
    continue, issue #364), ce résumé ne porte que les quelques champs dont le
    JS a besoin pour animer la dernière action (surbrillance persistante des
    cases posées, toast « +N points », célébration scrabble) : sa taille est
    bornée, indépendante de la longueur de la partie — contrairement à
    l'historique complet qu'il remplace dans :func:`etat_public`. ``None`` si
    aucune action n'a encore été jouée.

    ``bonus_scrabble`` est un simple booléen (contrairement au détail complet
    de :func:`serialiser_detail_score`) : seule sa présence pilote la
    célébration côté JS, jamais le détail des mots formés.
    """
    if not partie.historique:
        return None
    index = len(partie.historique) - 1
    entree = partie.historique[index]
    return {
        "index": index,
        "index_joueur": entree.index_joueur,
        "positions": [
            {"ligne": ligne, "colonne": colonne}
            for (ligne, colonne) in entree.positions_posees
        ],
        "score_action": entree.detail.total if entree.detail is not None else 0,
        "bonus_scrabble": bool(
            entree.detail is not None and entree.detail.bonus_scrabble
        ),
    }


def serialiser_entree_historique(
    partie: Partie, entree: EntreeHistorique, index: int
) -> dict[str, Any]:
    """Sérialise une :class:`~scrabble.moteur.partie.EntreeHistorique` pour l'UI.

    Expose de quoi afficher une ligne de l'historique glissant (issue #37) : le
    joueur (``nom_joueur``, ``index_joueur`` et ``humain`` — ce dernier permet la
    distinction visuelle bleu/violet cohérente avec le reste de l'écran), le
    ``type`` d'action (``"coup"``/``"passe"``/``"echange"``), le
    ``score_action`` gagné à cette action (le total du coup, ``0`` pour une passe
    ou un échange) et, pour un coup, le mot principal (``mot``).

    ``index`` est la position de l'entrée dans ``partie.historique`` : c'est
    l'identifiant stable de l'action. Depuis l'issue #364 (suite de #363), le
    détail complet du score n'est **plus** inclus ici — c'était, de très loin,
    le champ le plus volumineux de l'historique, retransmis pour chaque coup à
    chaque diffusion alors qu'il n'est consulté que ponctuellement, sur une
    seule entrée à la fois. Seul le booléen ``a_detail`` indique si l'action a
    un détail à afficher (un coup en a un, une passe ou un échange non) : le
    clic sur une ligne récupère le détail à la demande via
    :func:`obtenir_detail_coup`, en repassant cet ``index``.

    ``positions`` (issue #58) liste les cases ``{ligne, colonne}`` nouvellement
    posées par le coup, reprises telles quelles de
    :attr:`~scrabble.moteur.partie.EntreeHistorique.positions_posees` (calculées
    par le moteur, sans recalcul ici). L'UI s'en sert pour mettre brièvement en
    surbrillance le dernier coup d'un ordinateur sur le plateau. Liste vide pour
    une passe ou un échange.
    """
    joueur = partie.joueurs[entree.index_joueur]
    score_action = entree.detail.total if entree.detail is not None else 0
    mot = (
        entree.detail.mots[0].texte
        if entree.detail is not None and entree.detail.mots
        else None
    )
    return {
        "index": index,
        "index_joueur": entree.index_joueur,
        "nom_joueur": entree.nom_joueur,
        "humain": joueur.humain,
        "action": entree.action,
        "score_action": score_action,
        "mot": mot,
        "positions": [
            {"ligne": ligne, "colonne": colonne}
            for (ligne, colonne) in entree.positions_posees
        ],
        "a_detail": entree.detail is not None,
    }


def obtenir_detail_coup(partie: Partie, index: int) -> dict[str, Any]:
    """Détail du score d'**une seule** entrée d'historique, chargé à la demande.

    Cœur non-UI de :meth:`ApiJeu.obtenir_detail_coup` (issue #364) : c'est le
    troisième et dernier palier de chargement de l'historique, le plus
    volumineux (mots formés, cases bonus, bonus scrabble) mais consulté
    ponctuellement, sur une seule entrée à la fois — au clic sur une ligne du
    panneau « Derniers coups » déplié.

    ``index`` est l'identifiant stable renvoyé par
    :func:`serialiser_entree_historique` (position dans ``partie.historique`` —
    l'historique ne croît que par la fin, cet index reste donc valide tant que
    la partie n'a pas été remplacée par une nouvelle).

    Renvoie ``{"succes": True, "detail": <detail sérialisé>}`` si l'entrée
    existe et porte un détail, sinon ``{"succes": False, "erreur": ...}``
    (index hors bornes, ou action sans détail — passe/échange).
    """
    historique = partie.historique
    if not (0 <= index < len(historique)):
        return {"succes": False, "erreur": "Index de coup invalide."}
    detail = historique[index].detail
    if detail is None:
        return {"succes": False, "erreur": "Aucun détail pour cette action."}
    return {"succes": True, "detail": serialiser_detail_score(detail)}


def serialiser_historique(partie: Partie) -> list[dict[str, Any]]:
    """Sérialise l'**intégralité** de l'historique pour l'encart « Derniers coups ».

    Renvoie **toutes** les actions de la partie (issue #144), **la plus récente
    en premier** (ordre décroissant d'ancienneté — choix documenté de l'issue #37 :
    le dernier coup apparaît en tête de l'encart). En début de partie, l'historique
    ne compte que ce qui a été joué (p. ex. 2 lignes seulement à 1 humain +
    1 ordinateur après un tour chacun).

    Le fenêtrage d'affichage historique (``min(nb_joueurs * 2, 8)`` lignes, issue
    #37) a été retiré (issue #144) : l'encart est désormais scrollable côté UI et
    montre toute la partie, la plus récente en haut. Aucune borne n'est donc plus
    appliquée ici.

    Chaque entrée est sérialisée par :func:`serialiser_entree_historique`, en
    conservant son index d'origine dans ``partie.historique`` (identifiant stable
    du coup) — **sans** le détail du score de chaque entrée depuis l'issue #364
    (voir :func:`obtenir_detail_coup`). Depuis cette même issue, cette fonction
    n'est plus appelée en diffusion continue (:func:`etat_public` n'expose plus
    qu'un compteur, voir :func:`serialiser_dernier_coup`) : elle alimente
    désormais uniquement :meth:`ApiJeu.obtenir_historique`, appelée à la demande
    quand l'utilisateur déplie le panneau.
    """
    entrees = [
        serialiser_entree_historique(partie, entree, index)
        for index, entree in enumerate(partie.historique)
    ]
    entrees.reverse()  # plus récent en premier
    return entrees


def serialiser_detail_score(detail: DetailScore) -> dict[str, Any]:
    """Sérialise un :class:`~scrabble.moteur.score.DetailScore` pour la modale.

    Expose le détail déjà calculé par
    :func:`~scrabble.moteur.score.detailler_score` (issue #21) sans le
    recalculer côté JS (issue #35) : pour chaque mot formé son texte, son score
    individuel et les cases bonus **effectivement utilisées** (``ligne``,
    ``colonne`` et ``type`` de case, p. ex. ``"MD"``) ; puis le bonus
    « scrabble » et le total du coup. La liste ``mots`` commence par le mot
    principal, suivie des mots transversaux.
    """
    return {
        "mots": [
            {
                "texte": mot.texte,
                "score": mot.score,
                "cases_bonus": [
                    {"ligne": ligne, "colonne": colonne, "type": case.value}
                    for (ligne, colonne, case) in mot.cases_bonus
                ],
            }
            for mot in detail.mots
        ],
        "bonus_scrabble": detail.bonus_scrabble,
        "total": detail.total,
    }

#!/usr/bin/env python3
"""Empreintes de référence des six niveaux IA, avant suppression des personnages (issue #513).

Contexte
--------
Alain va supprimer les personnages de l'ordinateur (Classique, Opportuniste,
Aléatoire, Titeuf, etc.) en gardant les six niveaux de force (DEBUTANT,
FACILE, INTERMEDIAIRE, AVANCE, EXPERT, CHAMPION_DU_MONDE). Le critère
d'acceptation de toute cette suite de suppressions est : à graines fixes, les
six niveaux jouent EXACTEMENT les mêmes coups avant et après. Ce script
prend, pour chaque niveau et plusieurs graines fixes, une **empreinte**
(hash) de la suite de coups d'une partie ordinateur contre ordinateur (2
joueurs IA, tous deux au même niveau) — à rejouer après chaque étape de la
suppression pour vérifier qu'aucun coup n'a changé.

Aucune dépendance aux personnages
----------------------------------
Ce script appelle directement :func:`scrabble.moteur.ia.choisir_coup` avec
``niveau`` seul, sans jamais construire ni importer de
``ProfilPersonnage``/``scrabble.moteur.personnages`` : c'est le **même**
comportement par défaut qu'emploie le jeu réel pour un joueur IA sans
personnage (``profil=None``, voir ``Partie.jouer_tour_ia`` et le rapport de
cartographie de l'issue #513 — un profil de personnage vide, comme Classique,
est bit-à-bit identique à l'absence de profil). Il continuera donc de
fonctionner sans aucune modification une fois les personnages supprimés.

Déterminisme
------------
Comme :mod:`scripts.mesurer_force_niveaux` (même technique, voir
:func:`_deriver_graines`), toutes les sources d'aléa d'une partie (ordre de
jeu, tirage du sac, choix de coup de chaque joueur) sont dérivées d'une
unique graine « maîtresse ». Même graine → mêmes quatre graines dérivées →
partie strictement identique d'une exécution à l'autre. ``choisir_coup`` est
toujours appelé avec un ``random.Random`` explicite (jamais ``None``) : à la
différence de ``Partie.jouer_tour_ia`` en jeu réel (qui n'expose pas de
graine — une vraie partie n'a pas à être reproductible), c'est ce qui rend ce
script reproductible.

Vocabulaire par niveau
-----------------------
Chaque niveau génère ses coups sur le Trie de **son propre palier** de
fréquence (:func:`scrabble.moteur.ia.resoudre_palier`), comme en jeu réel —
sauf EXPERT et CHAMPION_DU_MONDE, qui utilisent l'ODS8 complet. Le Trie
complet sert toujours à la validation des coups (comme pour toute
:class:`~scrabble.moteur.partie.Partie`).

Confidentialité du dictionnaire
---------------------------------
Aucun mot ni aucun tirage n'est jamais écrit : seule l'empreinte (SHA-256 de
la suite canonique des coups — position, sens, lettres posées, score, passes
et échanges) est produite et enregistrée. Impossible de retrouver un mot ou
un tirage depuis une empreinte.

Nécessite le dictionnaire réellement installé dans ``data/dictionnaire/``
(gitignoré, déposé manuellement — voir ``data/dictionnaire/README.md`` et
``docs/contexte/donnees_dictionnaire.md``) : le script s'arrête avec un
message clair s'il est absent, plutôt que de produire des empreintes sur un
dictionnaire vide (qui ne vaudraient rien).

Usage
-----
::

    python scripts/empreinte_niveaux.py
    python scripts/empreinte_niveaux.py --sortie tests/empreintes_niveaux_reference.json
    python scripts/empreinte_niveaux.py --graines 0 1 2 --niveaux DEBUTANT FACILE

Sans argument, calcule les empreintes des six niveaux sur les graines
0, 1, 2 et les affiche (n'écrit rien). ``--sortie`` écrit le résultat en JSON
(format consommé par ``tests/test_empreintes_niveaux.py``).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path

# Exécuté en tant que script : on ajoute ``src/`` au chemin d'import pour
# retrouver le paquet ``scrabble`` quel que soit le répertoire courant.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from scrabble.dictionnaire.dictionnaire import (
    CHEMIN_ODS,
    FICHIERS_CACHE_IA_PALIER,
    FICHIERS_VOCABULAIRE_PALIER,
    obtenir_trie,
    obtenir_trie_ia,
)
from scrabble.moteur import ia
from scrabble.moteur.ia import Niveau, resoudre_palier
from scrabble.moteur.ordre import determiner_ordre_jeu
from scrabble.moteur.partie import ACTION_COUP, ACTION_ECHANGE, Joueur, Partie

#: Source du dictionnaire (ODS8, comme le jeu réel).
SOURCE_DICO = "ods"

#: Graines fixes par défaut : trois par niveau suffisent pour une empreinte
#: de référence (reproductibilité, pas une mesure statistique) tout en
#: gardant l'ensemble des six niveaux à quelques minutes.
GRAINES_DEFAUT: tuple[int, ...] = (0, 1, 2)

#: Garde-fou : nombre de tours maximum avant d'abandonner une partie comme
#: anormale (une partie normale dure au plus quelques dizaines de tours par
#: joueur).
MAX_TOURS = 400


def _verifier_dictionnaire_installe() -> None:
    """Arrête le script avec un message clair si le dictionnaire est absent.

    Sans ce garde-fou, le script produirait silencieusement des empreintes
    sur un dictionnaire vide (0 coup généré, parties immédiatement passées) —
    des empreintes qui ne vaudraient rien comme référence.
    """
    if not CHEMIN_ODS.exists():
        raise SystemExit(
            "Dictionnaire introuvable : "
            f"{CHEMIN_ODS} n'existe pas.\n"
            "Dépose manuellement le dictionnaire ODS8 dans "
            "data/dictionnaire/French-Scrabble-ODS8-main/ avant de lancer ce "
            "script (voir data/dictionnaire/README.md et "
            "docs/contexte/donnees_dictionnaire.md — le dictionnaire est "
            "gitignoré, jamais commité)."
        )


def _trie_du_niveau(niveau: Niveau, trie_complet):
    """Résout le Trie de génération du niveau, comme le jeu réel.

    Miroir de la résolution utilisée par ``scripts/mesurer_force_niveaux.py``
    en mode ``--vocab palier`` (lui-même miroir d'``ApiAccueil._construire_trie_ia``,
    ``ui/accueil.py``) : palier restreint pour les quatre premiers niveaux,
    Trie complet pour EXPERT et CHAMPION_DU_MONDE (issue #401).
    """
    cle_palier = resoudre_palier(niveau)
    if cle_palier is None:
        return trie_complet
    chemin_vocab = FICHIERS_VOCABULAIRE_PALIER[cle_palier]
    if not chemin_vocab.exists():
        raise SystemExit(
            f"Vocabulaire du palier « {cle_palier} » introuvable : "
            f"{chemin_vocab} n'existe pas.\n"
            "Génère les vocabulaires par palier avec "
            "scripts/generer_mots_courants.py --tous avant de lancer ce "
            "script (voir docs/contexte/donnees_dictionnaire.md)."
        )
    return obtenir_trie_ia(
        SOURCE_DICO,
        chemin_mots_courants=chemin_vocab,
        chemin_cache=FICHIERS_CACHE_IA_PALIER[cle_palier],
        palier=cle_palier,
    )


def _deriver_graines(graine_partie: int) -> tuple[int, int, int, int]:
    """Dérive (graine_ordre, graine_sac, graine_ia_a, graine_ia_b) depuis ``graine_partie``.

    Même technique que ``scripts/mesurer_force_niveaux._deriver_graines`` :
    toutes les sources d'aléa d'une partie découlent d'une unique graine
    « maîtresse », pour qu'une même ``graine_partie`` produise toujours
    exactement la même partie.
    """
    # Hasard de jeu (dérivation de graines), jamais un secret.
    maitre = random.Random(graine_partie)  # nosec B311
    return (
        maitre.randrange(2**31),
        maitre.randrange(2**31),
        maitre.randrange(2**31),
        maitre.randrange(2**31),
    )


def _canonicaliser_entree(entree) -> dict:
    """Représentation canonique (sérialisable, déterministe) d'une entrée d'historique.

    Reprend exactement les champs demandés par l'issue #513 : position, sens,
    lettres posées, score, passes et échanges — jamais écrite telle quelle
    dans un fichier suivi par git, seulement incluse dans le hash final de la
    partie (voir :func:`empreinte_partie`).
    """
    base: dict = {
        "joueur": entree.index_joueur,
        "action": entree.action,
        "score_cumule": entree.score_cumule,
    }
    if entree.action == ACTION_COUP:
        coup = entree.coup
        base["ligne"] = coup.ligne
        base["colonne"] = coup.colonne
        base["direction"] = coup.direction.value
        base["tuiles"] = [[tuile.lettre, tuile.joker] for tuile in coup.tuiles]
        base["score"] = entree.detail.total if entree.detail is not None else None
    elif entree.action == ACTION_ECHANGE:
        base["lettres_echangees"] = entree.lettres_echangees
        base["jetons_echanges"] = list(entree.jetons_echanges)
    return base


def jouer_partie_empreinte(
    niveau: Niveau,
    graine_partie: int,
    dictionnaire_complet,
    trie_niveau,
) -> tuple[str, int, int, int]:
    """Joue une partie complète (2 IA au même niveau) et renvoie son empreinte.

    Renvoie ``(empreinte_hex, tours, score_a, score_b)``. Construit la
    :class:`~scrabble.moteur.partie.Partie` directement (comme
    ``scripts/mesurer_force_niveaux.jouer_une_partie``), avec deux joueurs IA
    du même niveau et aucun personnage (``ia.choisir_coup`` appelé sans
    ``profil``, comportement par défaut du jeu).
    """
    graine_ordre, graine_sac, graine_ia_a, graine_ia_b = _deriver_graines(graine_partie)

    joueur_a = Joueur(nom="A", humain=False, niveau=niveau)
    joueur_b = Joueur(nom="B", humain=False, niveau=niveau)
    joueurs = [joueur_a, joueur_b]

    # Hasard de jeu (ordre de tour), jamais un secret.
    resultat_ordre = determiner_ordre_jeu(joueurs, random.Random(graine_ordre))  # nosec B311
    joueurs = [joueurs[indice] for indice in resultat_ordre.ordre]

    partie = Partie(
        joueurs,
        dictionnaire_complet,
        graine=graine_sac,
        dictionnaires_ia={niveau: trie_niveau},
    )

    rng_par_joueur = {
        # Hasard de jeu (choix de l'IA), jamais un secret.
        id(joueur_a): random.Random(graine_ia_a),  # nosec B311
        id(joueur_b): random.Random(graine_ia_b),  # nosec B311
    }

    tours = 0
    while not partie.terminee:
        if tours >= MAX_TOURS:
            raise RuntimeError(
                f"Partie niveau={niveau.name} graine={graine_partie} : "
                f"{MAX_TOURS} tours atteints sans fin de partie — "
                "comportement anormal, abandon."
            )
        joueur = partie.joueur_courant()
        rng_joueur = rng_par_joueur[id(joueur)]
        coup = ia.choisir_coup(partie.plateau, joueur.chevalet, trie_niveau, niveau, rng_joueur)
        if coup is None:
            partie.passer()
        else:
            partie.jouer_coup(coup)
        tours += 1

    canon = [_canonicaliser_entree(entree) for entree in partie.historique]
    empreinte = hashlib.sha256(
        json.dumps(canon, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    return empreinte, tours, joueur_a.score, joueur_b.score


def calculer_empreintes(
    niveaux: list[Niveau],
    graines: list[int],
    *,
    silencieux: bool = False,
) -> dict[str, dict[str, dict]]:
    """Calcule les empreintes de tous les (niveau, graine) demandés.

    Renvoie ``{niveau.name: {str(graine): {"empreinte": ..., "tours": ...,
    "score_a": ..., "score_b": ...}}}``. Charge chaque Trie par niveau une
    seule fois (réutilisé pour toutes ses graines).
    """
    _verifier_dictionnaire_installe()
    debut = time.monotonic()
    dictionnaire_complet = obtenir_trie(SOURCE_DICO)

    resultats: dict[str, dict[str, dict]] = {}
    for niveau in niveaux:
        trie_niveau = _trie_du_niveau(niveau, dictionnaire_complet)
        resultats[niveau.name] = {}
        for graine in graines:
            empreinte, tours, score_a, score_b = jouer_partie_empreinte(
                niveau, graine, dictionnaire_complet, trie_niveau
            )
            resultats[niveau.name][str(graine)] = {
                "empreinte": empreinte,
                "tours": tours,
                "score_a": score_a,
                "score_b": score_b,
            }
            if not silencieux:
                print(
                    f"{niveau.name:<16} graine={graine:<3} tours={tours:<4} "
                    f"scores={score_a}-{score_b}  empreinte={empreinte[:16]}…"
                )
    if not silencieux:
        print(f"Durée totale : {time.monotonic() - debut:.1f} s")
    return resultats


def _parse_niveau(valeur: str) -> Niveau:
    try:
        return Niveau[valeur.upper()]
    except KeyError:
        raise argparse.ArgumentTypeError(
            f"Niveau invalide : {valeur!r} (attendu : {', '.join(n.name for n in Niveau)})"
        ) from None


def _construire_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Calcule les empreintes de référence des niveaux IA (parties "
            "ordinateur contre ordinateur, 2 joueurs au même niveau, "
            "graines fixes) — voir le docstring du module pour le détail."
        )
    )
    parser.add_argument(
        "--niveaux",
        nargs="+",
        type=_parse_niveau,
        default=list(Niveau),
        help="Niveaux à traiter (défaut : les six niveaux).",
    )
    parser.add_argument(
        "--graines",
        nargs="+",
        type=int,
        default=list(GRAINES_DEFAUT),
        help=f"Graines fixes à jouer par niveau (défaut : {list(GRAINES_DEFAUT)}).",
    )
    parser.add_argument(
        "--sortie",
        type=Path,
        default=None,
        help="Chemin du fichier JSON à écrire (sinon, affiche seulement).",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    args = _construire_parser().parse_args(argv)
    resultats = calculer_empreintes(args.niveaux, args.graines)
    if args.sortie is not None:
        args.sortie.parent.mkdir(parents=True, exist_ok=True)
        args.sortie.write_text(
            json.dumps(resultats, indent=2, sort_keys=True, ensure_ascii=True) + "\n",
            encoding="utf-8",
        )
        print(f"Écrit : {args.sortie}")


if __name__ == "__main__":
    main()

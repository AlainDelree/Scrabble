"""Tests de garde (issue #457) : le joueur humain a accès à TOUT le
dictionnaire de la partie, quel que soit le niveau de l'ordinateur adverse.

Contexte (voir le rapport de l'issue #457 et les docstrings de
``scrabble.moteur.partie.Partie``/``creer_partie``) : ``Partie.dictionnaire``
(le Trie complet transmis à :func:`~scrabble.moteur.partie.creer_partie`)
valide **toujours** un coup, qu'il soit joué par un humain ou par une IA —
``dictionnaires_ia`` (vocabulaire par palier) ne pilote QUE la
**génération** des coups candidats de l'IA
(:func:`scrabble.moteur.ia.choisir_coup`), jamais la validation. Ces tests
fabriquent de petits dictionnaires (le dictionnaire réel n'est pas disponible
dans ce worktree isolé, voir la contrainte de l'issue) pour démontrer :

1. :class:`TestValidationHumaineIdentiqueQuelleQueSoitLaConfiguration` — sur
   tous les niveaux, la validation d'un coup humain accepte exactement
   l'échantillon attendu du dictionnaire complet de la partie, identique à
   une partie sans ordinateur ;
2. :class:`TestIdentiteDictionnaireValidation` — l'objet dictionnaire de
   validation de la partie est le MÊME objet, quelle que soit la
   configuration de l'ordinateur, sans qu'aucun filtre de vocabulaire de
   l'IA ne lui soit appliqué ;
3. :class:`TestGardeOptionBelgicisme` — l'option belgicismes (séparée, choisie
   par le joueur) n'est ni activée ni désactivée par cette règle : dans
   chaque état, la validation humaine suit exactement le dictionnaire complet
   de cet état, quelle que soit la configuration de l'ordinateur.
"""

from __future__ import annotations

import pytest

from scrabble.dictionnaire.dictionnaire import Trie
from scrabble.moteur.ia import Niveau, resoudre_palier
from scrabble.moteur.partie import creer_partie
from scrabble.moteur.plateau_partie import (
    CENTRE,
    Coup,
    Direction,
    PlateauPartie,
    tuiles_depuis_chaine,
)
from scrabble.moteur.validation import coup_valide

# --------------------------------------------------------------------------- #
# Petit dictionnaire fabriqué (le dictionnaire réel n'est pas disponible dans
# ce worktree isolé — voir la contrainte de l'issue #457).
# --------------------------------------------------------------------------- #

#: Mot du vocabulaire courant : connu à tous les paliers restreints.
MOT_COURANT = "SOLEIL"
#: Absent du vocabulaire restreint simulé d'un niveau, présent au complet.
MOT_RARE_HORS_NIVEAU = "ANTILOPE"
#: Mot fabriqué quelconque, hors vocabulaire restreint simulé d'un niveau.
MOT_FAVORI = "ZINZIN"
#: Mot court, hors vocabulaire restreint simulé d'un niveau.
MOT_COURT_HORS_NIVEAU = "AS"
#: Mot de 7 lettres ou plus, hors vocabulaire restreint simulé d'un niveau.
MOT_LONG_HORS_NIVEAU = "GIRAFON"
#: Totalement absent du dictionnaire complet lui-même.
MOT_ABSENT = "QUIBLOX"

#: Échantillon fabriqué (point 2 de l'issue #457) : chaque mot avec le
#: résultat attendu de la validation humaine, le même dans toute
#: configuration d'ordinateur.
ECHANTILLON: tuple[tuple[str, bool], ...] = (
    (MOT_COURANT, True),
    (MOT_RARE_HORS_NIVEAU, True),
    (MOT_FAVORI, True),
    (MOT_COURT_HORS_NIVEAU, True),
    (MOT_LONG_HORS_NIVEAU, True),
    (MOT_ABSENT, False),
)

#: Mot fabriqué représentant un belgicisme sans équivalent standard (issue
#: #274) : absent du dictionnaire complet « sans belgicisme », présent dans
#: celui « avec belgicisme » — voir :class:`TestGardeOptionBelgicisme`.
MOT_BELGICISME = "WALOU"


def _trie_complet(avec_belgicisme: bool = False) -> Trie:
    """Dictionnaire complet fabriqué de la partie (tous les mots « vrais » de
    :data:`ECHANTILLON`, plus :data:`MOT_BELGICISME` si ``avec_belgicisme``)."""
    mots = [mot for mot, attendu in ECHANTILLON if attendu]
    if avec_belgicisme:
        mots.append(MOT_BELGICISME)
    return Trie.depuis_iterable(mots)


def _trie_restreint() -> Trie:
    """Vocabulaire restreint fabriqué d'un palier (simule un niveau filtré) :
    ne connaît que le mot courant — tous les autres mots de l'échantillon
    (rare, quelconque, court, long) lui sont étrangers, pour vérifier qu'ils
    restent néanmoins jouables par l'humain."""
    return Trie.depuis_iterable({MOT_COURANT})


def _coup_au_centre(mot: str) -> Coup:
    """Coup fabriqué posant ``mot`` horizontalement à partir de la case
    centrale : couvre toujours la case centrale, donc légal en premier coup
    sur un plateau vide, quel que soit le mot (longueur ≤ 8 lettres, tient
    dans la grille 15×15 depuis la colonne centrale)."""
    ligne, colonne = CENTRE
    return Coup(ligne, colonne, Direction.HORIZONTALE, tuiles_depuis_chaine(mot))


def _dictionnaires_ia_pour_niveau(
    niveau: Niveau, trie_restreint: Trie
) -> dict[Niveau, Trie]:
    """Mapping ``dictionnaires_ia`` fabriqué, sur le modèle exact
    d':meth:`~scrabble.ui.accueil.ApiAccueil._construire_trie_ia` : un palier
    restreint pour les niveaux qui en ont un en production (DEBUTANT, FACILE,
    INTERMEDIAIRE, AVANCE), rien (repli sur le dictionnaire complet) pour
    EXPERT/CHAMPION_DU_MONDE."""
    if resoudre_palier(niveau) is None:
        return {}
    return {niveau: trie_restreint}


def _partie_avec_ordinateur(niveau: Niveau, trie_complet: Trie, trie_restreint: Trie):
    return creer_partie(
        noms_humains=["Alice"],
        dictionnaire=trie_complet,
        nb_ia=1,
        noms_ia=["Robot"],
        niveaux_ia=[niveau],
        dictionnaires_ia=_dictionnaires_ia_pour_niveau(niveau, trie_restreint),
    )


_NIVEAUX = list(Niveau)
_IDS_NIVEAUX = [niveau.name for niveau in _NIVEAUX]


# --------------------------------------------------------------------------- #
# Point 2 de l'issue #457 : validation humaine = dictionnaire complet, quelle
# que soit la configuration de l'ordinateur.
# --------------------------------------------------------------------------- #


class TestValidationHumaineIdentiqueQuelleQueSoitLaConfiguration:
    """La validation d'un coup humain accepte exactement l'échantillon
    attendu du dictionnaire complet, pour tout niveau d'ordinateur."""

    @pytest.mark.parametrize("niveau", _NIVEAUX, ids=_IDS_NIVEAUX)
    def test_echantillon_complet_accepte_quelle_que_soit_la_config(self, niveau):
        trie_complet = _trie_complet()
        partie = _partie_avec_ordinateur(niveau, trie_complet, _trie_restreint())
        for mot, attendu in ECHANTILLON:
            resultat = coup_valide(
                PlateauPartie(), _coup_au_centre(mot), partie.dictionnaire
            )
            assert resultat is attendu, (
                f"{mot!r} : attendu {attendu}, obtenu {resultat} (niveau={niveau})"
            )

    def test_identique_a_une_partie_sans_ordinateur(self):
        """Même résultat, mot pour mot, qu'une partie purement humaine —
        aucune configuration d'ordinateur ne doit faire dévier la
        validation."""
        trie_complet = _trie_complet()
        partie_solo = creer_partie(noms_humains=["Alice"], dictionnaire=trie_complet)
        resultats_solo = {
            mot: coup_valide(
                PlateauPartie(), _coup_au_centre(mot), partie_solo.dictionnaire
            )
            for mot, _ in ECHANTILLON
        }
        trie_restreint = _trie_restreint()
        for niveau in _NIVEAUX:
            partie = _partie_avec_ordinateur(niveau, trie_complet, trie_restreint)
            for mot, _ in ECHANTILLON:
                resultat = coup_valide(
                    PlateauPartie(), _coup_au_centre(mot), partie.dictionnaire
                )
                assert resultat == resultats_solo[mot], (
                    f"{mot!r} diverge de la partie solo pour niveau={niveau}"
                )


# --------------------------------------------------------------------------- #
# Point 4 de l'issue #457 : identité de l'objet dictionnaire de validation.
# --------------------------------------------------------------------------- #


class TestIdentiteDictionnaireValidation:
    """L'objet dictionnaire de validation (``Partie.dictionnaire``) est
    rigoureusement le même objet, quelle que soit la configuration de
    l'ordinateur — aucun filtre de vocabulaire de l'IA ne lui est jamais
    appliqué."""

    @pytest.mark.parametrize("niveau", _NIVEAUX, ids=_IDS_NIVEAUX)
    def test_dictionnaire_de_la_partie_est_exactement_le_trie_fourni(self, niveau):
        trie_complet = _trie_complet()
        trie_restreint = _trie_restreint()
        partie = _partie_avec_ordinateur(niveau, trie_complet, trie_restreint)
        assert partie.dictionnaire is trie_complet
        # Quand un palier restreint existe pour ce niveau, il reste un objet
        # séparé — jamais substitué au dictionnaire de validation.
        if niveau in partie.dictionnaires_ia:
            assert partie.dictionnaires_ia[niveau] is trie_restreint
            assert partie.dictionnaires_ia[niveau] is not partie.dictionnaire

    def test_dictionnaire_partage_entre_partie_solo_et_partie_avec_ordinateurs(self):
        """Deux parties construites avec le même Trie complet partagent le
        même objet de validation, peu importe le nombre ou le niveau des
        ordinateurs."""
        trie_complet = _trie_complet()
        partie_solo = creer_partie(noms_humains=["Alice"], dictionnaire=trie_complet)
        partie_avec_ia = creer_partie(
            noms_humains=["Alice"],
            dictionnaire=trie_complet,
            nb_ia=1,
            noms_ia=["Robot"],
            niveaux_ia=[Niveau.EXPERT],
        )
        assert partie_solo.dictionnaire is partie_avec_ia.dictionnaire is trie_complet


# --------------------------------------------------------------------------- #
# Contrainte de l'issue #457 : l'option belgicismes reste séparée.
# --------------------------------------------------------------------------- #


class TestGardeOptionBelgicisme:
    """Les belgicismes restent une option séparée, choisie par le joueur au
    lancement (issue #274) : cette règle de garde ne les active ni ne les
    désactive. Dans CHAQUE état, la validation humaine accepte exactement le
    dictionnaire complet de cet état, quelle que soit la configuration de
    l'ordinateur."""

    @pytest.mark.parametrize("avec_belgicisme", [False, True])
    @pytest.mark.parametrize("niveau", _NIVEAUX, ids=_IDS_NIVEAUX)
    def test_mot_belgicisme_suit_exactement_letat_actif(self, niveau, avec_belgicisme):
        trie_complet = _trie_complet(avec_belgicisme)
        partie = _partie_avec_ordinateur(niveau, trie_complet, _trie_restreint())
        resultat = coup_valide(
            PlateauPartie(), _coup_au_centre(MOT_BELGICISME), partie.dictionnaire
        )
        assert resultat is avec_belgicisme

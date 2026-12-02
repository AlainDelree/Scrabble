"""Empreintes de référence des six niveaux IA, avant suppression des personnages (issue #513).

``scripts/empreinte_niveaux.py`` vit hors du paquet ``scrabble`` (hors
``pythonpath``) : on le charge par son chemin, comme ``test_mesurer_force_niveaux_style.py``
le fait déjà pour ``scripts/mesurer_force_niveaux.py``, plutôt que de
l'importer comme un module normal.

Deux familles de tests :

* :func:`test_jouer_partie_empreinte_est_deterministe` — rapide, sans le
  marqueur ``lent``, tourne dans ``pytest -m "not lent"`` même sans le
  dictionnaire de jeu réel : vérifie le MÉCANISME de l'outil (même graine →
  même empreinte, graine ou niveau différent → empreinte différente) sur un
  petit Trie synthétique construit en mémoire (aucun rapport avec le
  dictionnaire de jeu).
* :func:`test_empreinte_niveau_inchangee` — marqué ``lent`` (simule une
  partie complète par graine et par niveau, CHAMPION_DU_MONDE étant le plus
  lent), compare l'empreinte RÉELLE (dictionnaire ODS8 installé) de chaque
  niveau à la référence figée ``tests/empreintes_niveaux_reference.json``,
  prise AVANT toute suppression des personnages. Toute divergence signale
  qu'un niveau ne joue plus les mêmes coups — jamais assoupli. Ignoré
  proprement, avec un message clair, si le dictionnaire de jeu est absent
  (dossier de travail isolé, voir ``docs/contexte/tests.md``) ou si la
  référence n'a pas encore été générée sur un poste qui le possède.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from scrabble.dictionnaire.dictionnaire import CHEMIN_ODS, Trie
from scrabble.moteur.ia import Niveau

_CHEMIN_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "empreinte_niveaux.py"
_spec = importlib.util.spec_from_file_location("empreinte_niveaux", _CHEMIN_SCRIPT)
emp = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = emp
_spec.loader.exec_module(emp)

_CHEMIN_REFERENCE = Path(__file__).resolve().parent / "empreintes_niveaux_reference.json"

#: Trie synthétique minuscule, SANS rapport avec le dictionnaire de jeu réel
#: (jamais lu depuis ``data/dictionnaire/``) : sert uniquement à exercer le
#: mécanisme de génération/sérialisation de coups de l'outil, pas à mesurer
#: quoi que ce soit sur le vrai vocabulaire.
_MOTS_SYNTHETIQUES = (
    "ZE", "ZA", "ZOA", "ZOO", "QI", "OY", "OYEZ", "XI", "XU", "JO", "JOE",
    "JUS", "VU", "VUE", "BA", "BAT", "BATE", "BATEL", "RE", "RET", "RETS",
    "FE", "FA", "FAE", "WOK", "WOKS", "KA", "KAS", "YO", "YOS", "PI", "PIE",
    "PIES", "TU", "TUE", "TUEE", "NU", "NUE", "NUEE",
)


def test_jouer_partie_empreinte_est_deterministe():
    """Même graine → même empreinte ; graine ou niveau différent → empreinte différente.

    Preuve du mécanisme de reproductibilité (dérivation de graines, rng
    explicite transmis à ``ia.choisir_coup``) sans dépendre du dictionnaire
    de jeu réel ni d'aucun personnage.
    """
    trie = Trie.depuis_iterable(_MOTS_SYNTHETIQUES)

    empreinte_1, tours_1, score_a_1, score_b_1 = emp.jouer_partie_empreinte(
        Niveau.DEBUTANT, 0, trie, trie
    )
    empreinte_2, tours_2, score_a_2, score_b_2 = emp.jouer_partie_empreinte(
        Niveau.DEBUTANT, 0, trie, trie
    )
    assert (empreinte_1, tours_1, score_a_1, score_b_1) == (
        empreinte_2,
        tours_2,
        score_a_2,
        score_b_2,
    )

    empreinte_autre_graine, *_ = emp.jouer_partie_empreinte(Niveau.DEBUTANT, 1, trie, trie)
    assert empreinte_autre_graine != empreinte_1

    empreinte_autre_niveau, *_ = emp.jouer_partie_empreinte(
        Niveau.CHAMPION_DU_MONDE, 0, trie, trie
    )
    assert empreinte_autre_niveau != empreinte_1


def _charger_reference() -> dict:
    if not CHEMIN_ODS.exists():
        pytest.skip(
            "Dictionnaire de jeu absent (data/dictionnaire/) : les empreintes "
            "ne peuvent pas être recalculées dans ce dossier de travail. "
            "Voir docs/contexte/donnees_dictionnaire.md."
        )
    if not _CHEMIN_REFERENCE.exists():
        pytest.skip(
            f"{_CHEMIN_REFERENCE} absent : génère-le avec "
            "'python scripts/empreinte_niveaux.py --sortie "
            f"{_CHEMIN_REFERENCE}' sur un poste qui possède le dictionnaire, "
            "puis committe-le, AVANT toute suppression des personnages "
            "(issue #513)."
        )
    return json.loads(_CHEMIN_REFERENCE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def reference() -> dict:
    return _charger_reference()


@pytest.mark.lent
@pytest.mark.parametrize("niveau", list(Niveau), ids=lambda n: n.name)
def test_empreinte_niveau_inchangee(niveau, reference):
    graines_ref = reference.get(niveau.name)
    if not graines_ref:
        pytest.skip(f"Aucune empreinte de référence pour {niveau.name}.")
    dictionnaire_complet = emp.obtenir_trie(emp.SOURCE_DICO)
    trie_niveau = emp._trie_du_niveau(niveau, dictionnaire_complet)
    for graine_str, attendu in sorted(graines_ref.items()):
        graine = int(graine_str)
        empreinte, tours, score_a, score_b = emp.jouer_partie_empreinte(
            niveau, graine, dictionnaire_complet, trie_niveau
        )
        assert empreinte == attendu["empreinte"], (
            f"{niveau.name} graine={graine} : empreinte différente de la "
            "référence prise avant suppression des personnages — le niveau "
            f"ne joue plus les mêmes coups (tours={tours} vs "
            f"{attendu['tours']}, scores={score_a}-{score_b} vs "
            f"{attendu['score_a']}-{attendu['score_b']})."
        )

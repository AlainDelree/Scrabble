"""Configuration d'une partie avant création : ``JoueurConfig``/``ConfigPartie``.

Extrait de ``scrabble.ui.accueil`` (issue #511, ARC-004) : ces deux classes
sont de simples structures de données, sans lien avec pywebview ni avec
l'API de l'accueil (:class:`~scrabble.ui.accueil.ApiAccueil`), qui restait
juste au-dessus du seuil de 1500 lignes retenu par l'audit du 27 novembre.
Les deux noms restent importables depuis ``scrabble.ui.accueil``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from scrabble.moteur.ia import Niveau
from scrabble.moteur.partie import MAX_JOUEURS

# Un seul joueur humain est autorisé par partie (issue #175). Le support
# historique de plusieurs humains simultanés a été abandonné : le jeu n'est
# utilisé qu'avec UN humain face à des ordinateurs. Cette limite est appliquée
# côté configuration/création uniquement — la reprise d'une partie sauvegardée
# reste possible même si elle comportait plusieurs humains (voir stockage.py).
MAX_HUMAINS = 1
MAX_ORDINATEURS = 3


#: Personnage par défaut d'un ordinateur (issue #440, lot D) : Classique,
#: pour que le comportement d'un joueur qui ne touche pas au sélecteur de
#: personnage reste celui d'avant l'introduction de ce sélecteur (profil
#: vide, bit à bit identique à l'absence de personnage).
PERSONNAGE_DEFAUT = "classique"


@dataclass
class JoueurConfig:
    """Configuration d'un joueur avant création de la partie.

    ``personnage`` (issue #440, lot D) ne concerne que les ordinateurs : une
    clé de :data:`~scrabble.moteur.personnages.PERSONNAGES`, ou
    :data:`~scrabble.moteur.personnages.CLE_ALEATOIRE` tant que la partie n'a
    pas encore été lancée (le tirage réel n'a lieu qu'à
    :meth:`~scrabble.ui.accueil.ApiAccueil.lancer_partie`, voir
    :func:`~scrabble.moteur.partie.creer_partie`). Ignoré pour un joueur
    humain.
    """

    nom: str
    humain: bool = True
    niveau: Niveau | None = None
    personnage: str = PERSONNAGE_DEFAUT


@dataclass
class ConfigPartie:
    """Configuration complète de la partie à créer."""

    joueurs: list[JoueurConfig] = field(default_factory=list)
    # Mode dictionnaire régional (issue #269) : bascule facultative entre le
    # dictionnaire standard (France, choix par défaut) et le dictionnaire
    # étendu aux belgicismes sans équivalent standard (issue #274, lu par
    # ``ApiAccueil.lancer_partie``). L'affichage de définitions belges
    # additionnelles pour les mots existant déjà en français standard reste un
    # chantier séparé (la loupe), à venir.
    mode_belgicisme: bool = False

    @property
    def nb_humains(self) -> int:
        """Nombre de joueurs humains configurés."""
        return sum(1 for j in self.joueurs if j.humain)

    @property
    def nb_ordinateurs(self) -> int:
        """Nombre d'ordinateurs configurés."""
        return sum(1 for j in self.joueurs if not j.humain)

    @property
    def nb_total(self) -> int:
        """Nombre total de joueurs."""
        return len(self.joueurs)

    def noms_utilises(self) -> set[str]:
        """Ensemble des prénoms déjà attribués (humains et ordinateurs)."""
        return {j.nom for j in self.joueurs}

    def peut_ajouter_humain(self) -> bool:
        """Vrai si on peut encore ajouter un joueur humain."""
        return self.nb_humains < MAX_HUMAINS and self.nb_total < MAX_JOUEURS

    def peut_ajouter_ordinateur(self) -> bool:
        """Vrai si on peut encore ajouter un ordinateur."""
        return self.nb_ordinateurs < MAX_ORDINATEURS and self.nb_total < MAX_JOUEURS

    def peut_lancer(self) -> bool:
        """Vrai si la configuration permet de lancer une partie.

        Il faut **exactement un** joueur humain (issue #175) : au moins un
        (contrat historique du moteur) et au plus un (le multi-humains n'est
        plus supporté). ``ajouter_humain``/``peut_ajouter_humain`` empêchent
        déjà d'en configurer plusieurs via l'UI ; cette égalité stricte est le
        garde-fou backend non contournable, doublé du message explicite de
        :meth:`~scrabble.ui.accueil.ApiAccueil.lancer_partie`.
        """
        return self.nb_humains == 1

    def ajouter_humain(self, nom: str) -> bool:
        """Ajoute un joueur humain si possible. Retourne le succès."""
        if not self.peut_ajouter_humain():
            return False
        self.joueurs.append(JoueurConfig(nom=nom, humain=True))
        return True

    def ajouter_ordinateur(
        self, nom: str, niveau: Niveau, personnage: str = PERSONNAGE_DEFAUT
    ) -> bool:
        """Ajoute un ordinateur si possible. Retourne le succès."""
        if not self.peut_ajouter_ordinateur():
            return False
        self.joueurs.append(
            JoueurConfig(nom=nom, humain=False, niveau=niveau, personnage=personnage)
        )
        return True

    def retirer(self, index: int) -> bool:
        """Retire le joueur à l'index donné. Retourne le succès."""
        if 0 <= index < len(self.joueurs):
            del self.joueurs[index]
            return True
        return False

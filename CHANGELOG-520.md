# Changelog — Issue #520

## Issue #520 — Installeur : retrait de `topic_ntfy` de `config_scrabble.json`

- `installeur/scrabble.iss` (`CreerConfigScrabble`) : retrait du champ
  `topic_ntfy` (dernier champ du JSON généré) et de la virgule finale
  devenue superflue sur la ligne `"icone"` qui le précède. Le JSON produit
  reste valide, les autres champs (`nom`, `depot_github`,
  `build_installe`, `repertoire_installation`, `executable`, `icone`)
  sont inchangés. Ce champ n'avait plus d'utilité depuis l'abandon de
  ntfy par Bridge_Agent (retrait terminé le 06/12/2026). Le build 20 déjà
  publié garde ce champ : la correction part avec le prochain build.

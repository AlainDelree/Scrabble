# Changelog — Issue #521

## Issue #521 — Build 21 de Scrabble, publication

- Build publié : `build\rebuild_scrabble.bat --publier --build 21` (numéro
  imposé à 21, +1 par rapport au précédent build publié, 20). PyInstaller
  + Inno Setup, sans `data\dictionnaire` (règle du projet, cf.
  `docs/contexte/build_distribution.md`). Premier build à inclure la
  correction de l'issue #520 (l'installeur n'écrit plus `topic_ntfy` dans
  `config_scrabble.json`) ; vérifié avant build : aucune mention de
  `ntfy` dans `installeur/scrabble.iss`.
- `version.json` : build 20 → 21, nouvelle empreinte SHA-256 de
  `scrabble-v21.zip` (recalculée et vérifiée identique). Commit local
  `8c4bfb6`, non poussé.
- Artefacts copiés dans `installeur\output\` et dans
  `C:\CCW_Share\_derniers_builds\scrabble\` : `Scrabble-Setup-v21.exe`
  (12 868 290 octets) et `scrabble-v21.zip` (13 317 938 octets, 76
  fichiers).
- Contrôles post-build : `manifest.json` à la racine de l'archive
  commence bien par les octets `7B 22 62` (pas de BOM) et porte le
  numéro de build 21 ; aucun fichier de dictionnaire dans l'archive ;
  seuls avertissements du build, déjà connus et sans effet (imports
  cachés `pycparser.lextab`/`pycparser.yacctab` non trouvés). Détail
  dans le rapport de l'issue.

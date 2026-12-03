# Changelog — Issue #518

## Issue #518 — Build 20 de Scrabble (sans dictionnaires), publication

- Build publié : `build\rebuild_scrabble.bat --publier --build 20`
  (numéro imposé à 20, volontairement hors suite 16-19, précédent build
  publié 15). PyInstaller + Inno Setup, sans `data\dictionnaire` (règle du
  projet, cf. `docs/contexte/build_distribution.md`).
- `version.json` : build 15 → 20, nouvelle empreinte SHA-256 de
  `scrabble-v20.zip`. Commit local `b63d8bd`, non poussé.
- Artefacts copiés dans `installeur\output\` et dans
  `C:\CCW_Share\_derniers_builds\scrabble\` : `Scrabble-Setup-v20.exe`
  (12 861 945 octets) et `scrabble-v20.zip` (13 317 788 octets).
- Contrôles post-build : aucune erreur d'import/module manquant dans le
  journal, aucune trace du serveur ni des personnages supprimés, aucun
  dictionnaire ni dossier `data\personnages` dans l'archive, aucun fichier
  de test. Détail dans le rapport de l'issue.

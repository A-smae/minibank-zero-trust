# Preuves d'exécution (sorties réelles)

Sorties console capturées lors de la génération du projet, en **exécution locale sans Docker**
(`python scripts/run_local.py <mode> --fresh`, Python 3.12.3, Linux). Ce ne sont PAS des captures d'écran
de conteneurs Docker : refaites l'expérience avec Docker et ajoutez vos captures dans `docs/screenshots/`.

- `demo_vulnerable_local.txt` : santé, virement normal, `attack.py`, `attack/test_unauthorized.py` (version vulnérable)
- `demo_secured_local.txt`    : idem pour la version sécurisée
- `pytest_suites_local.txt`   : résumé de `python scripts/run_tests.py`

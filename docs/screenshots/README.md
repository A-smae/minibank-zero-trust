# Captures d'écran à réaliser

Aucune capture n'est fournie : elles doivent être prises lors de **votre** exécution réelle avec Docker.
Nommez-les ainsi et insérez-les dans le rapport (emplacements prévus dans `report/rapport_zero_trust.pdf`).

| Fichier | Contenu |
|---|---|
| `01_docker_vulnerable_up.png` | `docker compose -f docker-compose.vulnerable.yml up --build` avec les 3 services démarrés |
| `02_swagger_accounts.png` | http://localhost:8000/docs |
| `03_attaque_reussie.png` | Sortie de `attack.py` en version vulnérable (HTTP 200, solde 1000 → 1500 ou 800 → 1300) |
| `04_docker_secured_up.png` | Démarrage de la version sécurisée |
| `05_attaque_bloquee.png` | Sortie de `attack.py` en version sécurisée (HTTP 401) |
| `06_tests_pytest.png` | `python scripts/run_tests.py` |
| `07_matrice_demo.png` | `python -m pytest attack/test_unauthorized.py -v` sur la pile sécurisée |

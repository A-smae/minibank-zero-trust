FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /attack
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY attack.py test_unauthorized.py ./

RUN useradd --system --create-home attacker
USER attacker

# Le conteneur reste actif sans exposer de port ; on lance l'attaque avec :
#   docker compose -f <fichier> exec attacker python attack.py
CMD ["tail", "-f", "/dev/null"]

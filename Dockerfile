FROM python:3.11-slim

WORKDIR /app
COPY api/ .
RUN pip install --no-cache-dir -r requirements.txt

# Créer utilisateur non-root pour la sécurité
RUN useradd -m -s /bin/bash appuser
USER appuser

EXPOSE 5000
CMD ["python", "app.py"]

FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc gdal-bin libgdal-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt pyproject.toml ./
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY sql/ ./sql/
COPY scripts/ ./scripts/
COPY ontology/ ./ontology/
COPY data/templates/ ./data/templates/

RUN pip install --no-cache-dir -e .

ENTRYPOINT ["python", "-m", "heuro"]
CMD ["--help"]

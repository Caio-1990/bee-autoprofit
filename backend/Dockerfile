# Imagem mínima para API ou worker ARQ (Bee AutoProfit).
FROM python:3.11-slim
WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -e .

# Por defeito: worker ARQ (sobrepor no compose para uvicorn).
CMD ["arq", "bee_autoprofit.worker.WorkerSettings"]

FROM python:3.13-slim@sha256:70729b46c69b4f1e97c4822c1af3df53a1476cf5ddc6c087c0c10bc3a5678c2f AS build
WORKDIR /build
COPY requirements.txt .
RUN python -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt
RUN /opt/venv/bin/python -c "from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2; ONNXMiniLM_L6_V2()(['Initialize embedding artifact'])"

FROM python:3.13-slim@sha256:70729b46c69b4f1e97c4822c1af3df53a1476cf5ddc6c087c0c10bc3a5678c2f
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    GENERATION_PROFILE=api \
    HOME=/home/appuser
WORKDIR /app
COPY --from=build /opt/venv /opt/venv
RUN useradd --create-home --uid 10001 appuser && mkdir -p /app/artifacts/quant && chown -R appuser:appuser /app
COPY --chown=appuser:appuser main.py ./
COPY --chown=appuser:appuser src/ ./src/
COPY --chown=appuser:appuser prompts/ ./prompts/
COPY --chown=appuser:appuser web/ ./web/
COPY --chown=appuser:appuser data/source_inventory.json ./data/source_inventory.json
COPY --chown=appuser:appuser data/corpus/ ./data/corpus/
COPY --chown=appuser:appuser data/financials/ ./data/financials/
COPY --chown=appuser:appuser chroma_index/ ./chroma_index/
COPY --from=build --chown=appuser:appuser /root/.cache/chroma/ /home/appuser/.cache/chroma/
USER appuser
EXPOSE 8080
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port \"${PORT}\""]

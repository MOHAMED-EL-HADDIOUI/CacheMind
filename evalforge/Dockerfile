FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml .
RUN pip install --no-cache-dir -e ".[dev]" 2>/dev/null || pip install --no-cache-dir fastapi uvicorn pydantic pydantic-settings httpx numpy prometheus-client PyJWT python-dotenv openai pyyaml

COPY src/ src/
COPY evalforge/ evalforge/ 2>/dev/null || true

EXPOSE 8000

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]

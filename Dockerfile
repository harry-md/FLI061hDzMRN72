FROM docker.io/library/python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.16 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache
ENV PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY src/ ./src/
COPY main.py ./
RUN mkdir /app/articles && chown 10001:10001 /app/articles
USER 10001:10001
CMD ["python", "main.py"]

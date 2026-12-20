# FLI061hDzMRN72

## Local development

Install uv and run `uv sync --locked` from the repository root.
Copy `.env.sample` to `.env` if it does not already exist. Set `GEMINI_API_KEY`
locally and fill in `FILE_SEARCH_STORE_NAME` after creating a store.
The key is optional for offline tests.

```sh
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
```

## Podman development image

```sh
podman build -t localhost/fli061hdzmrn72:dev .
podman run --rm -it localhost/fli061hdzmrn72:dev
```

The development image opens a Python shell with runtime dependencies installed.

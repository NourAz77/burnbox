# secure-file-transfer

A FastAPI service for transferring files securely.

## Run

```sh
createdb secure_file_transfer
cp .env.example .env   # then fill in the values
uv sync
uv run --env-file .env fastapi dev src/main.py
```

## Test

```sh
uv run pytest
uv run ruff check
```

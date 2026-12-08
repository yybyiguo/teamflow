# TeamFlow API

FastAPI backend for TeamFlow. Full setup, architecture and API documentation live in the
[repository README](../README.md).

```bash
python -m venv .venv
.venv/Scripts/activate          # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

- Swagger: <http://127.0.0.1:8000/docs>
- Tests: `pytest`
- Lint: `ruff check app tests`

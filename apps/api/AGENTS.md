# API and worker instructions

- Use typed Python and Ruff. Organize endpoints under `/api/v1`; use Pydantic schemas and FastAPI dependency injection to keep routes thin.
- Put business rules in services and SQL access in repositories. Give each request or worker unit a scoped database session. Keep SQLite writer transactions short and avoid holding them during inference or OCR.
- Run CPU-intensive work in a separate process. Claim jobs atomically, recover expired claims, persist checkpoints idempotently, and bound batches, OCR time, and thread counts.
- Raise specific errors and return structured API errors. Use structured logs with identifiers, stages, and durations while keeping document content and secrets out of logs.
- Write deterministic Pytest tests for services and integration tests for routes, database migrations, and job recovery. Keep real-model runs separate from ordinary CI.

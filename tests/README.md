# Automated tests

Run the PostgreSQL-backed integration suite from the repository root:

```bash
uv run --env-file .env pytest -v
```

The test fixture creates a uniquely named temporary schema and drops it after each
test. It does not modify the application's normal `inventory` schema.

The fixture reads `TEST_DATABASE_URL` from the process environment and falls back
to `DATABASE_URL`. When using `.env`, pass `--env-file .env` to `uv run` so
the variable is exported to the pytest process.

The configured test database user must be allowed to create and drop schemas.
PostgreSQL must be running before the tests start.

The suite covers authentication, refresh-token lifecycle, RBAC, user management,
role management, permission assignment, products, and categories.

CI runs Ruff, MyPy, and this PostgreSQL-backed test suite for pull requests and pushes to supported branches.

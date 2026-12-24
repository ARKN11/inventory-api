# Automated tests

Run the test suite from the repository root:

    uv run pytest

The tests use PostgreSQL and create a uniquely named temporary schema for each test
run. The schema is removed when the test session finishes, so the application's
normal inventory schema and its data are not modified.

By default, the test suite uses DATABASE_URL from the project's .env file.
To use a separate test database, set TEST_DATABASE_URL before running pytest:

    TEST_DATABASE_URL='postgresql+asyncpg://user:password@localhost:5432/inventory_test_db' uv run pytest

The configured database user must be allowed to create and drop schemas. PostgreSQL
must be running before the tests start.

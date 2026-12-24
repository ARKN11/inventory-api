# Inventory API

A database-backed inventory management REST API built with **FastAPI**, **Pydantic v2**, **SQLAlchemy 2**, and **PostgreSQL**. The project is developed as part of the Dotin Lab Backend Internship.

## Features

- Product and category CRUD operations.
- Product filtering, searching, and pagination.
- PostgreSQL persistence and Alembic migrations.
- Password hashing with Argon2id.
- JWT access tokens (HS256) and opaque refresh tokens.
- Refresh-token rotation, reuse detection, and revocation.
- Role-based access control (RBAC) with database-backed permissions.
- User, role, and permission management endpoints.
- Async database access with SQLAlchemy.
- Integration tests, Ruff linting, and MyPy type checking.

## Architecture

The application follows a layered structure:

```text
src/inventory_api/
├── database/       # Engine, sessions, migrations support, seed and admin CLI
├── dependencies/   # Authentication and permission dependencies
├── exceptions/     # Shared HTTP exception helpers
├── middleware/     # Request observability
├── models/         # SQLAlchemy models
├── repositories/   # Database access
├── routers/        # HTTP endpoints
├── schemas/        # Pydantic request/response models
└── services/       # Business and security logic
```

The main request flow is:

```text
Client -> Middleware -> Router -> Dependency -> Service -> Repository -> PostgreSQL
```

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- PostgreSQL 15+
- Git

## Local setup

### 1. Install dependencies

```bash
uv sync --all-groups
```

### 2. Configure environment

Copy the example file and edit the database credentials:

```bash
cp .env.example .env
```

Generate a strong JWT signing secret:

```bash
openssl rand -hex 32
```

Put the generated value in `JWT_SECRET_KEY`. The application requires at least 32 bytes. Never commit `.env` or share its contents.

`DATABASE_URL` is used by the application. `TEST_DATABASE_URL` is used by the integration-test fixture to create and drop an isolated temporary schema. The test database user must have permission to create schemas and tables.

### 3. Apply migrations

```bash
uv run alembic upgrade head
```

### 4. Seed roles and permissions

```bash
uv run python -m inventory_api.database.seed
```

The seed is additive and idempotent: it creates missing roles, permissions, and associations without deleting existing records.

### 5. Create the first administrator

```bash
uv run python -m inventory_api.database.create_admin
```

The command prompts for an email and password. Passwords must contain 8–128 characters. There is no public registration endpoint.

### 6. Start the API

```bash
uv run fastapi dev
```

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## Authentication

### Login

`POST /api/v1/auth/login`

Request:

```json
{
  "email": "admin@example.com",
  "password": "your-password"
}
```

The response contains a short-lived access token and a refresh token.

### Access tokens

- JWT signed with HS256.
- Default lifetime: 15 minutes.
- The API reloads the user and current role permissions from PostgreSQL on authenticated requests.
- Inactive users are rejected even if their access token has not expired.

### Refresh tokens

- Cryptographically random opaque values.
- Only SHA-256 hashes are stored in PostgreSQL.
- Default lifetime: 7 days.
- Rotation invalidates the previous token.
- Reuse of a rotated token revokes all active refresh sessions for that user.
- Logout revokes the submitted refresh token.

Access tokens are stateless and remain valid until expiry; logout revokes refresh capability, while deactivating a user blocks authenticated requests immediately.

## Roles and permissions

The seed defines three initial roles:

| Role | Intended access |
| --- | --- |
| `admin` | User, role, and permission administration |
| `inventory_manager` | Product, category, and inventory management |
| `viewer` | Read-only product, category, and inventory access |

Permissions are stored in PostgreSQL and evaluated on every authenticated request. Role-permission changes therefore affect existing access tokens on the next request.

### Access-control endpoints

| Method | Endpoint | Required permission |
| --- | --- | --- |
| GET | `/api/v1/users` | `users:read` |
| POST | `/api/v1/users` | `users:create` |
| PATCH | `/api/v1/users/{user_id}` | `users:update` |
| GET | `/api/v1/roles` | `roles:read` |
| POST | `/api/v1/roles` | `roles:create` |
| PATCH | `/api/v1/roles/{role_id}` | `roles:update` |
| DELETE | `/api/v1/roles/{role_id}` | `roles:delete` |
| GET | `/api/v1/permissions` | `permissions:read` |
| PUT | `/api/v1/roles/{role_id}/permissions` | `permissions:assign` |

System roles cannot be renamed or deleted. Roles assigned to users cannot be deleted. The admin role cannot lose its core user, role, and permission-management permissions. An administrator cannot modify their own account through the user-management endpoint.

### Product and category permissions

- Product reads: `products:read`
- Product creation: `products:create`
- Product updates: `products:update`
- Product deletion: `products:delete`
- Category operations: `categories:read/create/update/delete`
- Stock updates: `inventory:update`
- Inventory reads: `inventory:read`

## Testing and quality

Run the integration tests with the test environment loaded:

```bash
uv run --env-file .env pytest -v
```

Run Ruff and MyPy:

```bash
uv run ruff check src tests
uv run mypy src
```

The test fixture creates a unique PostgreSQL schema per test and drops it afterward. The test database role must be allowed to create schemas.

GitHub Actions runs Ruff, MyPy, and the PostgreSQL-backed test suite for pushes to the main, develop, and feature branches and for pull requests.

## Security notes

- Use a unique, randomly generated JWT secret of at least 32 bytes.
- Keep environment files and credentials out of version control.
- Run the database with a least-privilege application role; use a separate test role with schema-creation permissions.
- Use HTTPS in deployed environments.
- Configure production CORS, trusted hosts, rate limiting, database backups, and secret rotation at deployment time.
- Review audit logging and session-management requirements before exposing the API publicly.

## Project context

Developed as part of the **Dotin Lab Backend Internship**, with an emphasis on maintainable architecture, modern asynchronous Python, database-backed application design, and security fundamentals.

## Frontend dashboard

A Persian, RTL, responsive React admin dashboard is available in frontend/.

~~~bash
cd frontend
cp .env.example .env
npm install
npm run dev
~~~

The Vite development server runs at http://localhost:5173 and connects to the API at http://127.0.0.1:8000 by default. Configure VITE_API_BASE_URL in frontend/.env when using a different API address.

The backend allows the two local Vite origins for development. Production deployments must explicitly configure trusted frontend origins and use HTTPS.

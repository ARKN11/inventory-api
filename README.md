# Inventory Management System

A full-stack inventory management application with an asynchronous REST API and a Persian, right-to-left administration dashboard. The backend is built with **FastAPI**, **SQLAlchemy 2**, **Pydantic v2**, and **PostgreSQL**; the frontend uses **React**, **TypeScript**, and **Vite**.

## Features

- Product and category management (create, read, update, delete).
- Product search, filtering, and pagination.
- Stock management.
- JWT authentication with short-lived access tokens and rotating refresh tokens.
- Refresh-token reuse detection and revocation.
- Database-backed role-based access control (RBAC).
- User, role, and permission administration.
- Async database operations and Alembic migrations.
- Responsive Persian RTL admin dashboard.
- PostgreSQL-backed tests, Ruff linting, and MyPy type checking.

## Architecture

The backend uses a layered design:

```text
src/inventory_api/
├── database/       # Engine, sessions, migrations, RBAC seed and admin CLI
├── dependencies/   # Authentication and permission dependencies
├── exceptions/     # HTTP exception helpers
├── middleware/     # Request observability
├── models/         # SQLAlchemy models
├── repositories/   # Data access
├── routers/        # API endpoints
├── schemas/        # Pydantic schemas
└── services/       # Business logic

frontend/           # React + TypeScript admin dashboard
```

Request flow:

```text
Client → Middleware → Router → Dependencies → Service → Repository → PostgreSQL
```

## Technology

- Python 3.12+
- FastAPI
- SQLAlchemy 2 (async)
- Pydantic v2 and pydantic-settings
- PostgreSQL
- Alembic
- JWT (HS256), Argon2id, opaque refresh tokens
- React 19, TypeScript, Vite
- Docker Compose
- uv, pytest, Ruff, MyPy

## Local development

### Prerequisites

Install [Python 3.12+](https://www.python.org/), [uv](https://docs.astral.sh/uv/), [Docker](https://www.docker.com/), and [Node.js](https://nodejs.org/) with npm.

### 1. Clone and configure the backend

```bash
git clone https://github.com/ARKN11/inventory-api.git
cd inventory-api
uv sync --all-groups
cp .env.example .env
```

Generate a JWT secret:

```bash
openssl rand -hex 32
```

Configure the root `.env` file. For the included local Docker database, use the same password for the PostgreSQL container and database URLs:

```dotenv
POSTGRES_ADMIN_PASSWORD=replace-with-a-strong-local-password
DATABASE_URL=postgresql+asyncpg://inventory_admin:replace-with-a-strong-local-password@localhost:5432/inventory_db
TEST_DATABASE_URL=postgresql+asyncpg://inventory_admin:replace-with-a-strong-local-password@localhost:5432/inventory_db
JWT_SECRET_KEY=paste-the-generated-secret-here
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
```

Keep `.env` private and never commit credentials or secrets.

### 2. Start PostgreSQL

From the repository root:

```bash
docker compose up -d
docker compose ps
```

The Compose configuration starts PostgreSQL and persists its data in a Docker volume.

### 3. Initialize the database

Apply the migrations and create the initial roles and permissions:

```bash
uv run alembic upgrade head
uv run python -m inventory_api.database.seed
```

Create the first administrator:

```bash
uv run python -m inventory_api.database.create_admin
```

The command prompts for the administrator email and password. Public user registration is not provided.

### 4. Run the backend

```bash
uv run fastapi dev
```

- API: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

### 5. Run the frontend

Open a second terminal:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Dashboard: http://localhost:5173

The frontend uses `VITE_API_BASE_URL` from `frontend/.env`. Its default value is:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

The backend is configured to allow the two local Vite development origins. Configure CORS explicitly before deploying the frontend elsewhere.

## Authentication and security

- Access tokens are HS256-signed JWTs (15-minute default lifetime).
- Refresh tokens are cryptographically random opaque values; only their SHA-256 hashes are stored.
- Refresh-token rotation invalidates the previous token.
- Reuse of a rotated refresh token revokes the user's active refresh sessions.
- Logout revokes the submitted refresh token.
- Authenticated requests reload the user and current role permissions from the database.
- Inactive users are rejected even if their access token has not expired.
- Passwords are hashed with Argon2id.

Logging out revokes refresh capability; an already issued access token remains valid until expiry. Deactivating a user blocks authenticated requests immediately.

## Roles and permissions

The initial RBAC seed creates these roles:

| Role | Access |
| --- | --- |
| `admin` | Full access to products, categories, inventory, users, roles, and permissions. |
| `inventory_manager` | Manage products, categories, and inventory; no user or role administration. |
| `viewer` | Read-only access to products, categories, and inventory. |

Permissions are stored in PostgreSQL and checked on each authenticated request. Changes to a user's role or role permissions take effect on subsequent requests.

System roles cannot be renamed or deleted. Roles assigned to users cannot be deleted. The admin role is protected from losing its core user, role, and permission-management permissions. Administrators cannot modify their own account through the user-management endpoint.

The seed operation is additive and idempotent: it creates missing roles, permissions, and associations without deleting existing data.

## API overview

All API routes are prefixed with `/api/v1`.

| Area | Method | Endpoint | Purpose |
| --- | --- | --- | --- |
| Authentication | POST | `/auth/login` | Authenticate and issue tokens |
| Authentication | POST | `/auth/refresh` | Rotate refresh token |
| Authentication | POST | `/auth/logout` | Revoke refresh token |
| Products | GET | `/products` | List, filter, search, and paginate products |
| Products | GET | `/products/{product_id}` | Get a product |
| Products | POST | `/products` | Create a product |
| Products | PUT/PATCH | `/products/{product_id}` | Replace or update a product |
| Products | DELETE | `/products/{product_id}` | Delete a product |
| Inventory | POST | `/products/{product_id}/increase-stock` | Increase product stock |
| Categories | GET | `/categories` | List categories |
| Categories | GET | `/categories/{category_id}` | Get a category |
| Categories | POST | `/categories` | Create a category |
| Categories | PUT | `/categories/{category_id}` | Update a category |
| Categories | DELETE | `/categories/{category_id}` | Delete a category |
| Users | GET/POST | `/users` | List or create users |
| Users | PATCH | `/users/{user_id}` | Update a user |
| Roles | GET/POST | `/roles` | List or create roles |
| Roles | PATCH/DELETE | `/roles/{role_id}` | Update or delete a role |
| Permissions | GET | `/permissions` | List permissions |
| Permissions | PUT | `/roles/{role_id}/permissions` | Assign permissions to a role |

Interactive API documentation is available at `/docs` when the backend is running.

## Tests and code quality

The integration-test suite uses PostgreSQL and creates an isolated schema for each test. The configured test database user must be allowed to create and drop schemas.

Run tests:

```bash
uv run --env-file .env pytest -v
```

Run static checks:

```bash
uv run ruff check src tests
uv run mypy src
```

Build the frontend:

```bash
cd frontend
npm run build
```

GitHub Actions runs backend quality checks and PostgreSQL-backed tests for pushes and pull requests.

## Production deployment

The included Compose file is intended for local development. Before production deployment:

- Use a dedicated least-privilege database user for the application and a separate test database/user.
- Set strong, unique secrets through the deployment environment; never use development credentials.
- Serve the API and dashboard over HTTPS.
- Restrict CORS to the deployed frontend origin.
- Configure trusted hosts, rate limiting, database backups, monitoring, and secret rotation.
- Review operational logging and session-management requirements before public exposure.

---

Developed as a Dotin Lab Backend Internship project.

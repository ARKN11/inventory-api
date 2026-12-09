# Inventory API

A RESTful API for managing products and inventory operations, built with **FastAPI**, **Pydantic v2**, and modern Python.

This project is being developed as part of the Dotin Lab Backend Internship. Its primary goal is to build a clean, maintainable, and well-tested backend application while applying professional Python and FastAPI development practices.

## Overview

Inventory API provides endpoints for managing product information and performing basic inventory operations.

The application currently uses in-memory storage and is designed as a learning project that will progressively evolve toward a database-backed backend application.

### Current Features

- Create, retrieve, update, and delete products.
- Retrieve a list of products.
- Filter products by category.
- Search products by name.
- Paginate product listings using `skip` and `limit`.
- Increase product stock.
- Validate request data using Pydantic.
- Return appropriate HTTP status codes and error responses.
- Generate a unique request ID for each request.
- Measure request processing time.
- Log request lifecycle information.
- Automated API and repository tests.
- Static type checking with MyPy.

## Technology Stack

| Technology  | Purpose                                  |
| ----------- | ---------------------------------------- |
| Python      | Main programming language                |
| FastAPI     | API framework                            |
| Pydantic v2 | Data validation and serialization        |
| Uvicorn     | ASGI server                              |
| uv          | Python project and dependency management |
| pytest      | Automated testing                        |
| HTTPX       | HTTP client for API tests                |
| MyPy        | Static type checking                     |
| Git         | Version control                          |
| Docker      | Development infrastructure               |
| PostgreSQL  | Planned database integration             |

## Project Structure

```text
inventory-api/
│
├── src/
│   └── inventory_api/
│       │
│       ├── main.py
│       │
│       ├── routers/
│       │   └── products.py
│       │
│       ├── schemas/
│       │   └── product.py
│       │
│       ├── services/
│       │   └── product_service.py
│       │
│       ├── repositories/
│       │   └── product_repository.py
│       │
│       └── middleware/
│           └── observability.py
│
├── tests/
│   ├── test_products.py
│   └── test_product_repository.py
│
├── pyproject.toml
├── uv.lock
├── .gitignore
└── README.md
```

## Architecture

The application follows a **Monolithic Architecture with Layer-Based Organization**.

The application runs as a single deployable unit, while its source code is separated into components with distinct responsibilities.

### Application Layers

#### 1. Router Layer

Location: `routers/`

Responsible for:

- Defining API endpoints.
- Handling HTTP requests and responses.
- Validating request parameters.
- Returning appropriate HTTP status codes.
- Translating application errors into HTTP responses.

#### 2. Schema Layer

Location: `schemas/`

Responsible for:

- Defining request and response models.
- Validating incoming data.
- Defining reusable field constraints.
- Providing typed data structures.

Pydantic models are used for runtime validation and serialization.

#### 3. Service Layer

Location: `services/`

Responsible for:

- Implementing application and business logic.
- Coordinating operations.
- Applying inventory-related rules.
- Communicating with the data access layer.

#### 4. Repository Layer

Location: `repositories/`

Responsible for:

- Providing data access operations.
- Managing the current in-memory product collection.
- Encapsulating basic CRUD operations.

The repository implementation is currently based on an in-memory data structure. Its long-term role will be evaluated during database integration.

#### 5. Middleware Layer

Location: `middleware/`

Responsible for cross-cutting request processing.

The current observability middleware:

- Generates a request ID.
- Records request processing time.
- Logs request lifecycle information.
- Adds `X-Request-ID` and `X-Process-Time` response headers when a response is available.

### Request Lifecycle

A typical product request follows this flow:

```text
Client
  |
  v
Middleware
  |
  v
Router
  |
  v
Service
  |
  v
Repository
  |
  v
In-Memory Storage
```

The response travels back through the application layers and middleware to the client.

## API Endpoints

Base URL:

```text
http://127.0.0.1:8000
```

| Method | Endpoint                                | Description                |
| ------ | --------------------------------------- | -------------------------- |
| GET    | `/`                                     | Root endpoint              |
| GET    | `/products`                             | Retrieve products          |
| GET    | `/products/{product_id}`                | Retrieve a product         |
| POST   | `/products`                             | Create a product           |
| PUT    | `/products/{product_id}`                | Replace a product          |
| PATCH  | `/products/{product_id}`                | Partially update a product |
| DELETE | `/products/{product_id}`                | Delete a product           |
| POST   | `/products/{product_id}/increase-stock` | Increase product stock     |

### Product Filtering and Pagination

The product listing endpoint supports:

- `category`: Filter products by category.
- `search`: Search products by name.
- `skip`: Number of records to skip.
- `limit`: Maximum number of records to return.

Example:

```http
GET /products?category=Electronics&search=keyboard&skip=0&limit=10
```

### Example Product Request

Create a product:

```http
POST /products
Content-Type: application/json
```

```json
{
  "name": "Keyboard",
  "price": 85,
  "stock": 20,
  "category": "Electronics"
}
```

Example response:

```json
{
  "id": 64,
  "name": "Keyboard",
  "price": 85,
  "stock": 20,
  "category": "Electronics"
}
```

The product ID shown is illustrative; actual IDs depend on the current in-memory data.

## Getting Started

### Prerequisites

- Python 3.12 or newer.
- uv package manager.
- Git.

### 1. Clone the Repository

```bash
git clone https://github.com/ARKN11/inventory-api.git
cd inventory-api
```

### 2. Install Dependencies

```bash
uv sync --all-groups
```

### 3. Run the Development Server

```bash
uv run fastapi dev
```

The API will be available at:

```text
http://127.0.0.1:8000
```

### 4. Explore API Documentation

FastAPI automatically generates interactive API documentation.

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## Testing and Code Quality

### Run Tests

```bash
uv run pytest -q
```

### Run Static Type Checking

```bash
uv run mypy src
```

### Check Code Formatting and Whitespace

```bash
git diff --check
```

## Current Limitations

The project is still under active development.

Current limitations include:

- Product data is stored in memory.
- Data is lost when the application restarts.
- There is no persistent database integration yet.
- There is no authentication or authorization system.
- There is no multi-warehouse inventory management.
- There is no inventory movement history.
- The current repository implementation is not yet backed by SQLAlchemy or PostgreSQL.

These limitations are intentional at this stage of development.

## Development Roadmap

The project will progressively evolve through the following areas:

1. Architecture refinement and code quality improvements.
2. Advanced Python concepts, including asynchronous programming and generators.
3. PostgreSQL integration and SQLAlchemy 2.
4. Database migrations using Alembic.
5. Authentication and authorization.
6. Automated testing and improved error handling.
7. Docker-based application deployment.
8. Additional inventory management capabilities.

Further features will be introduced based on actual application requirements rather than architectural patterns alone.

## Development Philosophy

The project emphasizes:

- Separation of responsibilities.
- Readable and maintainable code.
- Strong typing and data validation.
- Meaningful automated tests.
- Explicit architectural decisions.
- Incremental development through Git branches and pull requests.
- Understanding implementation decisions rather than simply adding features.

## Project Context

Developed as part of the **Dotin Lab Backend Internship**, with a focus on professional backend engineering practices and modern Python development.

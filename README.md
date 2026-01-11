# Task Management API

A RESTful API for managing tasks, built with FastAPI and SQLModel.

## Features

- Create, read, update, and delete tasks
- Filter tasks by status (pending, in_progress, completed)
- Input validation and proper error handling
- SQLite for development, PostgreSQL-ready for production
- Comprehensive test suite

## Quick Start

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

### Installation

1. Clone the repository and navigate to the project:

```bash
cd task-management-api
```

2. Install dependencies:

```bash
# Using uv (recommended)
uv sync --all-extras

# Or using pip
pip install -e ".[dev]"
```

3. Configure the database:

```bash
# Copy the example env file
cp .env.example .env

# Edit .env with your database URL
# SQLite (default for development):
DATABASE_URL=sqlite:///./tasks.db

# PostgreSQL (recommended for production):
DATABASE_URL=postgresql://user:password@host/database
```

### Running the API

```bash
# Using uv
uv run uvicorn main:app --reload

# Or directly
uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`

### API Documentation

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API info |
| POST | `/tasks` | Create a new task |
| GET | `/tasks` | Get all tasks (optional `?status=` filter) |
| GET | `/tasks/{id}` | Get a task by ID |
| PATCH | `/tasks/{id}` | Update a task |
| DELETE | `/tasks/{id}` | Delete a task |

## Task Schema

### Create Task (POST /tasks)

```json
{
  "title": "string (required)",
  "description": "string (optional)",
  "status": "pending | in_progress | completed (default: pending)"
}
```

### Update Task (PATCH /tasks/{id})

```json
{
  "title": "string (optional)",
  "description": "string (optional)",
  "status": "pending | in_progress | completed (optional)"
}
```

### Task Response

```json
{
  "id": 1,
  "title": "My Task",
  "description": "Task description",
  "status": "pending",
  "created_at": "2024-01-15T10:30:00",
  "updated_at": "2024-01-15T10:30:00"
}
```

## Examples

### Create a task

```bash
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Learn FastAPI", "description": "Build a REST API"}'
```

### Get all tasks

```bash
curl http://localhost:8000/tasks
```

### Filter by status

```bash
curl "http://localhost:8000/tasks?status=pending"
```

### Update a task

```bash
curl -X PATCH http://localhost:8000/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "completed"}'
```

### Delete a task

```bash
curl -X DELETE http://localhost:8000/tasks/1
```

## Running Tests

```bash
# Using uv
uv run pytest -v

# With coverage
uv run pytest --cov=app

# Or directly
pytest -v
```

## Project Structure

```
task-management-api/
├── app/
│   ├── __init__.py
│   ├── main.py        # FastAPI application and endpoints
│   ├── models.py      # SQLModel models and schemas
│   └── database.py    # Database configuration
├── tests/
│   ├── __init__.py
│   ├── conftest.py    # Test fixtures
│   └── test_tasks.py  # API tests
├── main.py            # Entry point
├── pyproject.toml     # Dependencies
├── .env               # Environment variables
└── README.md
```

## Using PostgreSQL (Production)

For production, use a managed PostgreSQL service like [Neon](https://neon.tech):

1. Create a free Neon account and database
2. Copy the connection string
3. Update your `.env`:

```bash
DATABASE_URL=postgresql://user:password@ep-xxx.region.aws.neon.tech/taskdb?sslmode=require
```

## License

MIT

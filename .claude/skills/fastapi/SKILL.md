---
name: fastapi
description: |
  Build FastAPI applications from hello world to production-ready. Covers REST APIs, full-stack apps with Jinja2, and microservices. Includes SQLModel database patterns, authentication (JWT, OAuth2, API keys), testing, and deployment. Use this skill when: (1) Creating new FastAPI projects, (2) Adding endpoints or routes, (3) Setting up authentication, (4) Configuring databases with SQLModel, (5) Writing tests, (6) Deploying FastAPI apps, (7) User invokes /fastapi command.
---

# FastAPI Development

## Quick Start

### Minimal App
```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

Run: `fastapi dev main.py` or `uvicorn main:app --reload`

### With Database (SQLModel)
```python
from fastapi import FastAPI, Depends, HTTPException
from sqlmodel import SQLModel, Field, Session, create_engine, select

# Model
class Item(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    price: float

# Database
engine = create_engine("sqlite:///./app.db")
SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session

# App
app = FastAPI()

@app.post("/items/", response_model=Item)
def create_item(item: Item, session: Session = Depends(get_session)):
    session.add(item)
    session.commit()
    session.refresh(item)
    return item

@app.get("/items/{item_id}", response_model=Item)
def read_item(item_id: int, session: Session = Depends(get_session)):
    item = session.get(Item, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item
```

---

## Core Patterns

### Path & Query Parameters
```python
@app.get("/items/{item_id}")
async def read_item(
    item_id: int,                           # Path parameter (required)
    q: str | None = None,                   # Query parameter (optional)
    skip: int = 0,                          # Query with default
    limit: int = Query(default=10, le=100)  # Query with validation
):
    return {"item_id": item_id, "q": q}
```

### Request Body
```python
from pydantic import BaseModel

class ItemCreate(BaseModel):
    name: str
    price: float
    description: str | None = None

@app.post("/items/")
async def create_item(item: ItemCreate):
    return item
```

### Response Models
```python
class ItemRead(BaseModel):
    id: int
    name: str
    price: float

@app.get("/items/{id}", response_model=ItemRead)
async def get_item(id: int):
    ...

@app.get("/items/", response_model=list[ItemRead])
async def list_items():
    ...
```

### Dependencies
```python
from fastapi import Depends

async def common_parameters(skip: int = 0, limit: int = 100):
    return {"skip": skip, "limit": limit}

@app.get("/items/")
async def read_items(commons: dict = Depends(common_parameters)):
    return commons
```

### Error Handling
```python
from fastapi import HTTPException

@app.get("/items/{id}")
async def get_item(id: int):
    if id not in items:
        raise HTTPException(status_code=404, detail="Item not found")
    return items[id]

# Custom exception handler
from fastapi.responses import JSONResponse

class ItemNotFoundError(Exception):
    def __init__(self, item_id: int):
        self.item_id = item_id

@app.exception_handler(ItemNotFoundError)
async def item_not_found_handler(request, exc: ItemNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"message": f"Item {exc.item_id} not found"}
    )
```

### Background Tasks
```python
from fastapi import BackgroundTasks

def send_email(email: str, message: str):
    # Send email logic
    pass

@app.post("/send-notification/")
async def send_notification(
    email: str,
    background_tasks: BackgroundTasks
):
    background_tasks.add_task(send_email, email, "Welcome!")
    return {"message": "Notification sent in background"}
```

---

## Jinja2 Templates (Full-Stack)

```python
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.get("/")
async def home(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "title": "Home"}
    )
```

```html
<!-- templates/index.html -->
<!DOCTYPE html>
<html>
<head><title>{{ title }}</title></head>
<body>
    <h1>{{ title }}</h1>
</body>
</html>
```

---

## File Uploads

```python
from fastapi import UploadFile, File

@app.post("/upload/")
async def upload_file(file: UploadFile = File(...)):
    contents = await file.read()
    return {"filename": file.filename, "size": len(contents)}

@app.post("/upload-multiple/")
async def upload_files(files: list[UploadFile] = File(...)):
    return {"filenames": [f.filename for f in files]}
```

---

## WebSockets

```python
from fastapi import WebSocket, WebSocketDisconnect

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            await websocket.send_text(f"Echo: {data}")
    except WebSocketDisconnect:
        pass
```

---

## Project Bootstrap

Use template files from `assets/project-template/` to scaffold new projects:

1. Copy template structure to new project directory
2. Rename and configure `.env.example` to `.env`
3. Install dependencies: `pip install -e ".[dev]"` or `uv sync`
4. Run: `fastapi dev app/main.py`

---

## Reference Documentation

Detailed patterns for specific features:

| Topic | Reference File | When to Use |
|-------|---------------|-------------|
| Authentication | [references/auth.md](references/auth.md) | JWT, OAuth2, API keys, RBAC |
| Database | [references/database.md](references/database.md) | SQLModel models, CRUD, migrations |
| Testing | [references/testing.md](references/testing.md) | pytest, async tests, mocking |
| Deployment | [references/deployment.md](references/deployment.md) | Docker, cloud, production config |
| Project Structure | [references/project-structures.md](references/project-structures.md) | Organizing code for different scales |

---

## Common Commands

```bash
# Development
fastapi dev main.py              # Run with auto-reload
uvicorn app.main:app --reload    # Alternative

# Production
uvicorn app.main:app --host 0.0.0.0 --port 8000
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker

# Database migrations
alembic init alembic                         # Initialize
alembic revision --autogenerate -m "msg"     # Create migration
alembic upgrade head                         # Apply migrations

# Testing
pytest                           # Run all tests
pytest -v                        # Verbose
pytest --cov=app                 # With coverage
```

---

## Installation

```bash
# Full installation
pip install "fastapi[standard]"

# With database support
pip install "fastapi[standard]" sqlmodel alembic

# With auth support
pip install "fastapi[standard]" python-jose[cryptography] passlib[bcrypt]
```

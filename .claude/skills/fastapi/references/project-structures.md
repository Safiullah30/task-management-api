# Project Structures

## Table of Contents
- [Simple Project](#simple-project)
- [Standard Project](#standard-project)
- [Large Scale Project](#large-scale-project)
- [Microservices Structure](#microservices-structure)

---

## Simple Project

For small APIs, scripts, or learning purposes.

```
project/
├── main.py
├── requirements.txt
└── .env
```

```python
# main.py - Everything in one file
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    price: float

items_db = {}

@app.post("/items/")
async def create_item(item: Item):
    items_db[item.name] = item
    return item

@app.get("/items/{name}")
async def read_item(name: str):
    if name not in items_db:
        raise HTTPException(status_code=404, detail="Item not found")
    return items_db[name]
```

---

## Standard Project

For most production applications.

```
project/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app creation and configuration
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py          # Shared dependencies (get_session, get_current_user)
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── api.py       # Router aggregation
│   │       └── routes/
│   │           ├── __init__.py
│   │           ├── users.py
│   │           ├── items.py
│   │           └── auth.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py        # Settings and configuration
│   │   ├── security.py      # Password hashing, JWT
│   │   └── database.py      # Database connection
│   ├── models/
│   │   ├── __init__.py      # Export all models
│   │   ├── user.py
│   │   └── item.py
│   ├── schemas/             # Pydantic schemas (if separate from models)
│   │   ├── __init__.py
│   │   ├── user.py
│   │   └── item.py
│   ├── crud/
│   │   ├── __init__.py
│   │   ├── base.py          # Generic CRUD class
│   │   ├── user.py
│   │   └── item.py
│   └── services/            # Business logic
│       ├── __init__.py
│       └── email.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_users.py
│   └── test_items.py
├── alembic/
│   ├── versions/
│   └── env.py
├── alembic.ini
├── pyproject.toml
├── .env
├── .env.example
└── Dockerfile
```

### Key Files

```python
# app/main.py
from fastapi import FastAPI
from app.api.v1.api import api_router
from app.core.config import settings

app = FastAPI(title=settings.PROJECT_NAME)
app.include_router(api_router, prefix="/api/v1")
```

```python
# app/api/v1/api.py
from fastapi import APIRouter
from app.api.v1.routes import users, items, auth

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(items.router, prefix="/items", tags=["items"])
```

```python
# app/api/deps.py
from typing import Generator
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session

from app.core.database import engine
from app.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

def get_session() -> Generator:
    with Session(engine) as session:
        yield session

async def get_current_user(
    session: Session = Depends(get_session),
    token: str = Depends(oauth2_scheme)
) -> User:
    # Validate token and return user
    ...
```

```python
# app/models/__init__.py
from app.models.user import User, UserCreate, UserRead, UserUpdate
from app.models.item import Item, ItemCreate, ItemRead, ItemUpdate
```

---

## Large Scale Project

For complex applications with multiple domains.

```
project/
├── src/
│   └── app/
│       ├── __init__.py
│       ├── main.py
│       ├── api/
│       │   ├── deps.py
│       │   └── v1/
│       │       ├── api.py
│       │       └── endpoints/
│       ├── core/
│       │   ├── config.py
│       │   ├── security.py
│       │   ├── events.py        # Startup/shutdown events
│       │   └── exceptions.py    # Custom exceptions
│       ├── db/
│       │   ├── base.py          # Import all models for Alembic
│       │   ├── session.py
│       │   └── init_db.py       # Initial data
│       ├── domains/             # Domain-driven design
│       │   ├── users/
│       │   │   ├── models.py
│       │   │   ├── schemas.py
│       │   │   ├── crud.py
│       │   │   ├── service.py
│       │   │   └── routes.py
│       │   ├── products/
│       │   │   ├── models.py
│       │   │   ├── schemas.py
│       │   │   ├── crud.py
│       │   │   ├── service.py
│       │   │   └── routes.py
│       │   └── orders/
│       │       └── ...
│       ├── middleware/
│       │   ├── logging.py
│       │   ├── cors.py
│       │   └── rate_limit.py
│       ├── tasks/               # Background tasks (Celery)
│       │   ├── __init__.py
│       │   ├── celery_app.py
│       │   └── email_tasks.py
│       └── utils/
│           ├── helpers.py
│           └── validators.py
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
├── scripts/
│   ├── start.sh
│   └── seed_db.py
├── docker/
│   ├── Dockerfile
│   ├── Dockerfile.dev
│   └── docker-compose.yml
├── k8s/
│   ├── deployment.yaml
│   └── service.yaml
├── alembic/
├── docs/
├── pyproject.toml
└── Makefile
```

### Domain Structure
```python
# src/app/domains/users/service.py
from sqlmodel import Session
from app.domains.users.crud import user_crud
from app.domains.users.schemas import UserCreate
from app.core.security import get_password_hash

class UserService:
    def __init__(self, session: Session):
        self.session = session
        self.crud = user_crud

    async def register_user(self, user_in: UserCreate):
        # Check if exists
        existing = self.crud.get_by_email(self.session, email=user_in.email)
        if existing:
            raise ValueError("Email already registered")

        # Create user
        user = self.crud.create(self.session, obj_in=user_in)

        # Send welcome email
        await send_welcome_email(user.email)

        return user
```

---

## Microservices Structure

For distributed systems.

```
project/
├── services/
│   ├── gateway/                 # API Gateway
│   │   ├── app/
│   │   │   ├── main.py
│   │   │   ├── routes.py
│   │   │   └── proxy.py
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   ├── user-service/
│   │   ├── app/
│   │   │   ├── main.py
│   │   │   ├── models.py
│   │   │   ├── routes.py
│   │   │   └── events.py       # Event publishing
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   ├── order-service/
│   │   ├── app/
│   │   │   ├── main.py
│   │   │   ├── models.py
│   │   │   ├── routes.py
│   │   │   └── consumers.py    # Event consuming
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   └── notification-service/
│       └── ...
├── shared/                      # Shared libraries
│   ├── common/
│   │   ├── schemas.py
│   │   ├── events.py
│   │   └── clients.py          # Service clients
│   └── setup.py
├── infrastructure/
│   ├── docker-compose.yml
│   ├── k8s/
│   └── terraform/
└── docs/
    └── architecture.md
```

### Service Communication
```python
# services/user-service/app/events.py
import json
from redis import Redis

redis = Redis.from_url(settings.REDIS_URL)

def publish_user_created(user_id: int, email: str):
    event = {
        "type": "user.created",
        "data": {"user_id": user_id, "email": email}
    }
    redis.publish("user-events", json.dumps(event))

# services/notification-service/app/consumers.py
import asyncio
from redis import Redis

async def consume_user_events():
    redis = Redis.from_url(settings.REDIS_URL)
    pubsub = redis.pubsub()
    pubsub.subscribe("user-events")

    for message in pubsub.listen():
        if message["type"] == "message":
            event = json.loads(message["data"])
            if event["type"] == "user.created":
                await send_welcome_email(event["data"]["email"])
```

### API Gateway Pattern
```python
# services/gateway/app/main.py
from fastapi import FastAPI, Request
import httpx

app = FastAPI()

SERVICES = {
    "users": "http://user-service:8000",
    "orders": "http://order-service:8000",
}

@app.api_route("/{service}/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy(service: str, path: str, request: Request):
    if service not in SERVICES:
        raise HTTPException(status_code=404, detail="Service not found")

    async with httpx.AsyncClient() as client:
        url = f"{SERVICES[service]}/{path}"
        response = await client.request(
            method=request.method,
            url=url,
            headers=dict(request.headers),
            content=await request.body(),
        )
        return Response(
            content=response.content,
            status_code=response.status_code,
            headers=dict(response.headers)
        )
```

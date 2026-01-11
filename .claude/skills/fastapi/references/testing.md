# Testing Patterns

## Table of Contents
- [Setup](#setup)
- [Basic Testing](#basic-testing)
- [Database Testing](#database-testing)
- [Authentication Testing](#authentication-testing)
- [Async Testing](#async-testing)
- [Mocking](#mocking)

---

## Setup

### Dependencies
```bash
pip install pytest pytest-asyncio httpx
```

### pytest.ini
```ini
[pytest]
asyncio_mode = auto
testpaths = tests
python_files = test_*.py
python_functions = test_*
```

### Conftest Setup
```python
# tests/conftest.py
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.main import app
from app.core.database import get_session

@pytest.fixture(name="session")
def session_fixture():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session

@pytest.fixture(name="client")
def client_fixture(session: Session):
    def get_session_override():
        return session

    app.dependency_overrides[get_session] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()
```

---

## Basic Testing

### Testing Endpoints
```python
# tests/test_users.py
from fastapi.testclient import TestClient

def test_create_user(client: TestClient):
    response = client.post(
        "/api/v1/users/",
        json={"email": "test@example.com", "password": "testpass123"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@example.com"
    assert "id" in data

def test_read_user(client: TestClient, session: Session):
    # Create user in database first
    user = User(email="test@example.com", hashed_password="fakehash")
    session.add(user)
    session.commit()

    response = client.get(f"/api/v1/users/{user.id}")
    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"

def test_read_user_not_found(client: TestClient):
    response = client.get("/api/v1/users/999")
    assert response.status_code == 404

def test_validation_error(client: TestClient):
    response = client.post(
        "/api/v1/users/",
        json={"email": "invalid-email"}  # Missing password, invalid email
    )
    assert response.status_code == 422
```

### Testing Query Parameters
```python
def test_list_users_pagination(client: TestClient, session: Session):
    # Create 15 users
    for i in range(15):
        session.add(User(email=f"user{i}@example.com", hashed_password="hash"))
    session.commit()

    # Test default pagination
    response = client.get("/api/v1/users/")
    assert len(response.json()) == 10  # Default limit

    # Test custom pagination
    response = client.get("/api/v1/users/?skip=10&limit=5")
    assert len(response.json()) == 5
```

---

## Database Testing

### Testing with Transactions (Rollback)
```python
# tests/conftest.py
@pytest.fixture(name="session")
def session_fixture():
    engine = create_engine("sqlite://", poolclass=StaticPool)
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        # Start a transaction
        session.begin()
        yield session
        # Rollback after each test
        session.rollback()
```

### Testing CRUD Operations
```python
# tests/test_crud.py
from app.crud.user import crud_user
from app.models import UserCreate

def test_create_user(session: Session):
    user_in = UserCreate(email="test@example.com", password="password123")
    user = crud_user.create(session, obj_in=user_in)

    assert user.email == "test@example.com"
    assert user.hashed_password != "password123"  # Should be hashed

def test_get_user_by_email(session: Session):
    user_in = UserCreate(email="test@example.com", password="password123")
    crud_user.create(session, obj_in=user_in)

    user = crud_user.get_by_email(session, email="test@example.com")
    assert user is not None
    assert user.email == "test@example.com"

def test_update_user(session: Session):
    user = crud_user.create(
        session,
        obj_in=UserCreate(email="old@example.com", password="pass")
    )

    updated = crud_user.update(
        session,
        db_obj=user,
        obj_in=UserUpdate(email="new@example.com")
    )

    assert updated.email == "new@example.com"
```

---

## Authentication Testing

### Auth Fixtures
```python
# tests/conftest.py
from app.core.security import create_access_token

@pytest.fixture
def user_token_headers(session: Session) -> dict[str, str]:
    user = User(
        email="testuser@example.com",
        hashed_password=get_password_hash("testpass"),
        is_active=True
    )
    session.add(user)
    session.commit()

    token = create_access_token(subject=user.id)
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def admin_token_headers(session: Session) -> dict[str, str]:
    admin = User(
        email="admin@example.com",
        hashed_password=get_password_hash("adminpass"),
        is_active=True,
        role="admin"
    )
    session.add(admin)
    session.commit()

    token = create_access_token(subject=admin.id)
    return {"Authorization": f"Bearer {token}"}
```

### Testing Protected Endpoints
```python
def test_protected_endpoint_no_auth(client: TestClient):
    response = client.get("/api/v1/users/me")
    assert response.status_code == 401

def test_protected_endpoint_with_auth(
    client: TestClient,
    user_token_headers: dict
):
    response = client.get("/api/v1/users/me", headers=user_token_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "testuser@example.com"

def test_admin_endpoint_as_user(
    client: TestClient,
    user_token_headers: dict
):
    response = client.delete(
        "/api/v1/users/1",
        headers=user_token_headers
    )
    assert response.status_code == 403  # Forbidden

def test_admin_endpoint_as_admin(
    client: TestClient,
    admin_token_headers: dict
):
    response = client.delete(
        "/api/v1/users/1",
        headers=admin_token_headers
    )
    assert response.status_code in [200, 404]  # Success or not found
```

---

## Async Testing

### Async Conftest
```python
# tests/conftest.py
import pytest
from httpx import AsyncClient, ASGITransport
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import get_async_session

@pytest.fixture
async def async_session():
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

    async_session_maker = async_sessionmaker(engine, class_=AsyncSession)
    async with async_session_maker() as session:
        yield session

@pytest.fixture
async def async_client(async_session: AsyncSession):
    async def get_session_override():
        yield async_session

    app.dependency_overrides[get_async_session] = get_session_override

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        yield client

    app.dependency_overrides.clear()
```

### Async Tests
```python
# tests/test_async.py
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_create_user_async(async_client: AsyncClient):
    response = await async_client.post(
        "/api/v1/users/",
        json={"email": "test@example.com", "password": "testpass"}
    )
    assert response.status_code == 201

@pytest.mark.asyncio
async def test_read_users_async(async_client: AsyncClient):
    response = await async_client.get("/api/v1/users/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
```

---

## Mocking

### Mocking External Services
```python
from unittest.mock import patch, AsyncMock

def test_send_email(client: TestClient):
    with patch("app.services.email.send_email") as mock_send:
        mock_send.return_value = True

        response = client.post(
            "/api/v1/users/",
            json={"email": "test@example.com", "password": "pass"}
        )

        assert response.status_code == 201
        mock_send.assert_called_once_with(
            to="test@example.com",
            subject="Welcome!",
        )

@pytest.mark.asyncio
async def test_external_api_call(async_client: AsyncClient):
    with patch("app.services.external.fetch_data", new_callable=AsyncMock) as mock:
        mock.return_value = {"data": "mocked"}

        response = await async_client.get("/api/v1/external/")

        assert response.status_code == 200
        assert response.json()["data"] == "mocked"
```

### Mocking Dependencies
```python
from app.api.deps import get_current_user

def test_with_mocked_user(client: TestClient):
    mock_user = User(id=1, email="mock@example.com")

    app.dependency_overrides[get_current_user] = lambda: mock_user

    response = client.get("/api/v1/users/me")
    assert response.json()["email"] == "mock@example.com"

    app.dependency_overrides.clear()
```

# SQLModel Database Patterns

## Table of Contents
- [Setup and Configuration](#setup-and-configuration)
- [Model Definitions](#model-definitions)
- [Relationships](#relationships)
- [CRUD Operations](#crud-operations)
- [Migrations with Alembic](#migrations-with-alembic)
- [Advanced Patterns](#advanced-patterns)

---

## Setup and Configuration

### Dependencies
```bash
pip install sqlmodel alembic psycopg2-binary  # PostgreSQL
# or
pip install sqlmodel alembic aiosqlite        # SQLite (async)
```

### Database Configuration
```python
# app/core/database.py
from sqlmodel import SQLModel, Session, create_engine

DATABASE_URL = "postgresql://user:password@localhost/dbname"
# For SQLite: "sqlite:///./app.db"

engine = create_engine(DATABASE_URL, echo=True)  # echo=False in production

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session
```

### Async Database Setup
```python
# app/core/database.py
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

DATABASE_URL = "postgresql+asyncpg://user:password@localhost/dbname"
# For SQLite: "sqlite+aiosqlite:///./app.db"

async_engine = create_async_engine(DATABASE_URL, echo=True)

async_session_maker = async_sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False
)

async def get_async_session() -> AsyncSession:
    async with async_session_maker() as session:
        yield session

async def create_db_and_tables():
    async with async_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
```

---

## Model Definitions

### Basic Model
```python
# app/models/user.py
from datetime import datetime
from sqlmodel import SQLModel, Field

class UserBase(SQLModel):
    email: str = Field(unique=True, index=True)
    full_name: str | None = None
    is_active: bool = True

class User(UserBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class UserCreate(UserBase):
    password: str

class UserRead(UserBase):
    id: int
    created_at: datetime

class UserUpdate(SQLModel):
    email: str | None = None
    full_name: str | None = None
    password: str | None = None
```

### Model with Validation
```python
from pydantic import field_validator, EmailStr
from sqlmodel import SQLModel, Field

class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    username: str = Field(min_length=3, max_length=50, unique=True)

    @field_validator("username")
    @classmethod
    def username_alphanumeric(cls, v: str) -> str:
        if not v.isalnum():
            raise ValueError("Username must be alphanumeric")
        return v.lower()
```

---

## Relationships

### One-to-Many
```python
# app/models/post.py
from sqlmodel import SQLModel, Field, Relationship

class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str
    posts: list["Post"] = Relationship(back_populates="author")

class Post(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str
    content: str
    author_id: int = Field(foreign_key="user.id")
    author: User | None = Relationship(back_populates="posts")
```

### Many-to-Many
```python
# app/models/tags.py
from sqlmodel import SQLModel, Field, Relationship

class PostTagLink(SQLModel, table=True):
    post_id: int = Field(foreign_key="post.id", primary_key=True)
    tag_id: int = Field(foreign_key="tag.id", primary_key=True)

class Tag(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(unique=True)
    posts: list["Post"] = Relationship(back_populates="tags", link_model=PostTagLink)

class Post(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str
    tags: list[Tag] = Relationship(back_populates="posts", link_model=PostTagLink)
```

### Self-Referential (Tree Structure)
```python
class Category(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    parent_id: int | None = Field(default=None, foreign_key="category.id")

    parent: "Category | None" = Relationship(
        back_populates="children",
        sa_relationship_kwargs={"remote_side": "Category.id"}
    )
    children: list["Category"] = Relationship(back_populates="parent")
```

---

## CRUD Operations

### Generic CRUD Class
```python
# app/crud/base.py
from typing import Generic, TypeVar, Type
from sqlmodel import SQLModel, Session, select

ModelType = TypeVar("ModelType", bound=SQLModel)
CreateSchemaType = TypeVar("CreateSchemaType", bound=SQLModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=SQLModel)

class CRUDBase(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType]):
        self.model = model

    def get(self, session: Session, id: int) -> ModelType | None:
        return session.get(self.model, id)

    def get_multi(
        self, session: Session, *, skip: int = 0, limit: int = 100
    ) -> list[ModelType]:
        statement = select(self.model).offset(skip).limit(limit)
        return session.exec(statement).all()

    def create(self, session: Session, *, obj_in: CreateSchemaType) -> ModelType:
        db_obj = self.model.model_validate(obj_in)
        session.add(db_obj)
        session.commit()
        session.refresh(db_obj)
        return db_obj

    def update(
        self, session: Session, *, db_obj: ModelType, obj_in: UpdateSchemaType
    ) -> ModelType:
        update_data = obj_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        session.add(db_obj)
        session.commit()
        session.refresh(db_obj)
        return db_obj

    def delete(self, session: Session, *, id: int) -> ModelType | None:
        obj = session.get(self.model, id)
        if obj:
            session.delete(obj)
            session.commit()
        return obj
```

### Using CRUD
```python
# app/crud/user.py
from app.crud.base import CRUDBase
from app.models import User, UserCreate, UserUpdate
from app.core.security import get_password_hash

class CRUDUser(CRUDBase[User, UserCreate, UserUpdate]):
    def create(self, session: Session, *, obj_in: UserCreate) -> User:
        db_obj = User(
            email=obj_in.email,
            hashed_password=get_password_hash(obj_in.password),
            full_name=obj_in.full_name,
        )
        session.add(db_obj)
        session.commit()
        session.refresh(db_obj)
        return db_obj

    def get_by_email(self, session: Session, *, email: str) -> User | None:
        statement = select(User).where(User.email == email)
        return session.exec(statement).first()

crud_user = CRUDUser(User)
```

---

## Migrations with Alembic

### Initialize Alembic
```bash
alembic init alembic
```

### Configure alembic/env.py
```python
# alembic/env.py
from sqlmodel import SQLModel
from app.core.database import DATABASE_URL
from app.models import *  # Import all models

config.set_main_option("sqlalchemy.url", DATABASE_URL)
target_metadata = SQLModel.metadata
```

### Common Commands
```bash
# Create migration
alembic revision --autogenerate -m "Add user table"

# Apply migrations
alembic upgrade head

# Rollback one step
alembic downgrade -1

# View history
alembic history
```

---

## Advanced Patterns

### Soft Delete
```python
from datetime import datetime
from sqlmodel import SQLModel, Field, Session, select

class SoftDeleteMixin(SQLModel):
    deleted_at: datetime | None = Field(default=None)

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

class User(SoftDeleteMixin, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str

# Query only non-deleted
def get_active_users(session: Session) -> list[User]:
    statement = select(User).where(User.deleted_at == None)
    return session.exec(statement).all()

# Soft delete
def soft_delete_user(session: Session, user: User):
    user.deleted_at = datetime.utcnow()
    session.add(user)
    session.commit()
```

### Pagination
```python
from sqlmodel import Session, select, func

class Page(SQLModel):
    items: list
    total: int
    page: int
    size: int
    pages: int

def paginate(
    session: Session,
    model,
    page: int = 1,
    size: int = 10,
    filters=None
) -> Page:
    statement = select(model)
    if filters:
        statement = statement.where(*filters)

    total = session.exec(select(func.count()).select_from(statement.subquery())).one()

    items = session.exec(
        statement.offset((page - 1) * size).limit(size)
    ).all()

    return Page(
        items=items,
        total=total,
        page=page,
        size=size,
        pages=(total + size - 1) // size
    )
```

### Async CRUD
```python
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select

async def get_user(session: AsyncSession, user_id: int) -> User | None:
    return await session.get(User, user_id)

async def get_users(session: AsyncSession) -> list[User]:
    result = await session.exec(select(User))
    return result.all()

async def create_user(session: AsyncSession, user: UserCreate) -> User:
    db_user = User.model_validate(user)
    session.add(db_user)
    await session.commit()
    await session.refresh(db_user)
    return db_user
```

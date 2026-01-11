from datetime import datetime, timezone
from enum import Enum

from sqlmodel import SQLModel, Field


def utc_now() -> datetime:
    """Return current UTC time."""
    return datetime.now(timezone.utc)


class TaskStatus(str, Enum):
    """Enum for task status values."""
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"


class TaskBase(SQLModel):
    """Base model with shared task fields."""
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    status: TaskStatus = Field(default=TaskStatus.pending)


class Task(TaskBase, table=True):
    """Database model for tasks."""
    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class TaskCreate(TaskBase):
    """Schema for creating a new task."""
    pass


class TaskUpdate(SQLModel):
    """Schema for updating an existing task (all fields optional)."""
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    status: TaskStatus | None = None


class TaskRead(TaskBase):
    """Schema for reading a task (response model)."""
    id: int
    created_at: datetime
    updated_at: datetime

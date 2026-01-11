"""Tests for Task Management API endpoints."""

import pytest
from fastapi.testclient import TestClient


class TestCreateTask:
    """Tests for POST /tasks endpoint."""

    def test_create_task_with_title_only(self, client: TestClient):
        """Should create a task with only a title."""
        response = client.post("/tasks", json={"title": "My first task"})

        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "My first task"
        assert data["description"] is None
        assert data["status"] == "pending"
        assert "id" in data
        assert "created_at" in data
        assert "updated_at" in data

    def test_create_task_with_all_fields(self, client: TestClient):
        """Should create a task with title, description, and status."""
        response = client.post("/tasks", json={
            "title": "Complete project",
            "description": "Finish the API implementation",
            "status": "in_progress"
        })

        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Complete project"
        assert data["description"] == "Finish the API implementation"
        assert data["status"] == "in_progress"

    def test_create_task_without_title_fails(self, client: TestClient):
        """Should return 422 when title is missing."""
        response = client.post("/tasks", json={"description": "No title"})

        assert response.status_code == 422

    def test_create_task_with_empty_title_fails(self, client: TestClient):
        """Should return 422 when title is empty string."""
        response = client.post("/tasks", json={"title": ""})

        assert response.status_code == 422

    def test_create_task_with_invalid_status_fails(self, client: TestClient):
        """Should return 422 when status is invalid."""
        response = client.post("/tasks", json={
            "title": "Test task",
            "status": "invalid_status"
        })

        assert response.status_code == 422


class TestGetAllTasks:
    """Tests for GET /tasks endpoint."""

    def test_get_tasks_empty(self, client: TestClient):
        """Should return empty list when no tasks exist."""
        response = client.get("/tasks")

        assert response.status_code == 200
        assert response.json() == []

    def test_get_tasks_returns_all(self, client: TestClient):
        """Should return all tasks."""
        # Create multiple tasks
        client.post("/tasks", json={"title": "Task 1"})
        client.post("/tasks", json={"title": "Task 2"})
        client.post("/tasks", json={"title": "Task 3"})

        response = client.get("/tasks")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3

    def test_get_tasks_filter_by_status(self, client: TestClient):
        """Should filter tasks by status."""
        client.post("/tasks", json={"title": "Pending task", "status": "pending"})
        client.post("/tasks", json={"title": "In progress task", "status": "in_progress"})
        client.post("/tasks", json={"title": "Completed task", "status": "completed"})

        response = client.get("/tasks", params={"status": "pending"})

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["status"] == "pending"

    def test_get_tasks_filter_by_invalid_status(self, client: TestClient):
        """Should return 422 for invalid status filter."""
        response = client.get("/tasks", params={"status": "invalid"})

        assert response.status_code == 422


class TestGetSingleTask:
    """Tests for GET /tasks/{task_id} endpoint."""

    def test_get_task_by_id(self, client: TestClient):
        """Should return a task by its ID."""
        create_response = client.post("/tasks", json={"title": "Find me"})
        task_id = create_response.json()["id"]

        response = client.get(f"/tasks/{task_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == task_id
        assert data["title"] == "Find me"

    def test_get_task_not_found(self, client: TestClient):
        """Should return 404 when task doesn't exist."""
        response = client.get("/tasks/9999")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


class TestUpdateTask:
    """Tests for PATCH /tasks/{task_id} endpoint."""

    def test_update_task_title(self, client: TestClient):
        """Should update task title."""
        create_response = client.post("/tasks", json={"title": "Original"})
        task_id = create_response.json()["id"]

        response = client.patch(f"/tasks/{task_id}", json={"title": "Updated"})

        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated"

    def test_update_task_description(self, client: TestClient):
        """Should update task description."""
        create_response = client.post("/tasks", json={"title": "Test"})
        task_id = create_response.json()["id"]

        response = client.patch(f"/tasks/{task_id}", json={
            "description": "New description"
        })

        assert response.status_code == 200
        assert response.json()["description"] == "New description"

    def test_update_task_status(self, client: TestClient):
        """Should update task status."""
        create_response = client.post("/tasks", json={"title": "Test"})
        task_id = create_response.json()["id"]

        response = client.patch(f"/tasks/{task_id}", json={"status": "completed"})

        assert response.status_code == 200
        assert response.json()["status"] == "completed"

    def test_update_task_multiple_fields(self, client: TestClient):
        """Should update multiple fields at once."""
        create_response = client.post("/tasks", json={"title": "Original"})
        task_id = create_response.json()["id"]

        response = client.patch(f"/tasks/{task_id}", json={
            "title": "New Title",
            "description": "New Description",
            "status": "in_progress"
        })

        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "New Title"
        assert data["description"] == "New Description"
        assert data["status"] == "in_progress"

    def test_update_task_not_found(self, client: TestClient):
        """Should return 404 when task doesn't exist."""
        response = client.patch("/tasks/9999", json={"title": "Updated"})

        assert response.status_code == 404

    def test_update_task_with_empty_title_fails(self, client: TestClient):
        """Should return 422 when updating with empty title."""
        create_response = client.post("/tasks", json={"title": "Original"})
        task_id = create_response.json()["id"]

        response = client.patch(f"/tasks/{task_id}", json={"title": ""})

        assert response.status_code == 422

    def test_update_task_updates_timestamp(self, client: TestClient):
        """Should update the updated_at timestamp."""
        create_response = client.post("/tasks", json={"title": "Test"})
        task_id = create_response.json()["id"]
        original_updated_at = create_response.json()["updated_at"]

        response = client.patch(f"/tasks/{task_id}", json={"title": "Updated"})

        assert response.json()["updated_at"] >= original_updated_at


class TestDeleteTask:
    """Tests for DELETE /tasks/{task_id} endpoint."""

    def test_delete_task(self, client: TestClient):
        """Should delete a task."""
        create_response = client.post("/tasks", json={"title": "Delete me"})
        task_id = create_response.json()["id"]

        response = client.delete(f"/tasks/{task_id}")

        assert response.status_code == 204

        # Verify task is deleted
        get_response = client.get(f"/tasks/{task_id}")
        assert get_response.status_code == 404

    def test_delete_task_not_found(self, client: TestClient):
        """Should return 404 when task doesn't exist."""
        response = client.delete("/tasks/9999")

        assert response.status_code == 404


class TestAPIRoot:
    """Tests for root endpoint."""

    def test_root_endpoint(self, client: TestClient):
        """Should return API info."""
        response = client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert "message" in data or "name" in data

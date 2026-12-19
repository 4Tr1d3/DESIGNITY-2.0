"""Persistent project aggregate shared by Quick and Pro modes."""

from __future__ import annotations

import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


PROJECT_MODES = {"quick", "pro"}


class ProjectValidationError(ValueError):
    """Raised when a project payload cannot be persisted safely."""


class ProjectRepository:
    """Small SQLite repository; keeps persistence independent from Flask views."""

    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)

    @contextmanager
    def _connection(self):
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    mode TEXT NOT NULL CHECK(mode IN ('quick', 'pro')),
                    description TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _clean_payload(payload: object, *, partial: bool = False) -> dict:
        if not isinstance(payload, dict):
            raise ProjectValidationError("Тело запроса должно быть JSON-объектом.")

        result: dict[str, str] = {}
        for field, limit in (("name", 120), ("description", 4000)):
            if field not in payload:
                continue
            value = payload[field]
            if not isinstance(value, str):
                raise ProjectValidationError(f"Поле {field} должно быть строкой.")
            value = value.strip()
            if field == "name" and not value:
                raise ProjectValidationError("Укажите название проекта.")
            if len(value) > limit:
                raise ProjectValidationError(
                    f"Поле {field} не должно быть длиннее {limit} символов."
                )
            result[field] = value

        if "mode" in payload:
            mode = payload["mode"]
            if mode not in PROJECT_MODES:
                raise ProjectValidationError("mode должен быть quick или pro.")
            result["mode"] = mode

        if not partial:
            if "name" not in result:
                raise ProjectValidationError("Укажите название проекта.")
            if "mode" not in result:
                raise ProjectValidationError("Укажите режим проекта: quick или pro.")
        elif not result:
            raise ProjectValidationError("Передайте хотя бы одно поле для обновления.")
        return result

    @staticmethod
    def _serialize(row: sqlite3.Row | None) -> dict | None:
        return dict(row) if row is not None else None

    def create(self, payload: object) -> dict:
        data = self._clean_payload(payload)
        now = datetime.now(timezone.utc).isoformat()
        project = {
            "id": str(uuid.uuid4()),
            "name": data["name"],
            "mode": data["mode"],
            "description": data.get("description", ""),
            "created_at": now,
            "updated_at": now,
        }
        with self._connection() as connection:
            connection.execute(
                """INSERT INTO projects (id, name, mode, description, created_at, updated_at)
                   VALUES (:id, :name, :mode, :description, :created_at, :updated_at)""",
                project,
            )
        return project

    def list(self, mode: str | None = None) -> list[dict]:
        if mode is not None and mode not in PROJECT_MODES:
            raise ProjectValidationError("mode должен быть quick или pro.")
        query = "SELECT * FROM projects"
        parameters: tuple = ()
        if mode:
            query += " WHERE mode = ?"
            parameters = (mode,)
        query += " ORDER BY updated_at DESC"
        with self._connection() as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [dict(row) for row in rows]

    def get(self, project_id: str) -> dict | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM projects WHERE id = ?", (project_id,)
            ).fetchone()
        return self._serialize(row)

    def update(self, project_id: str, payload: object) -> dict | None:
        data = self._clean_payload(payload, partial=True)
        fields = list(data)
        data["updated_at"] = datetime.now(timezone.utc).isoformat()
        assignments = ", ".join(f"{field} = :{field}" for field in fields)
        assignments += ", updated_at = :updated_at"
        data["id"] = project_id
        with self._connection() as connection:
            cursor = connection.execute(
                f"UPDATE projects SET {assignments} WHERE id = :id", data
            )
            if cursor.rowcount == 0:
                return None
            row = connection.execute(
                "SELECT * FROM projects WHERE id = ?", (project_id,)
            ).fetchone()
        return self._serialize(row)

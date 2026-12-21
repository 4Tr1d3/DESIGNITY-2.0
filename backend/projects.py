"""Persistent project aggregate shared by Quick and Pro modes."""

from __future__ import annotations

import sqlite3
import json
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
            connection.execute(
                """CREATE TABLE IF NOT EXISTS project_assets (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    kind TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    content_type TEXT NOT NULL,
                    storage_path TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS project_artifacts (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    kind TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS generation_history (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    payload TEXT NOT NULL
                )"""
            )

    def add_history_entry(self, entry: dict) -> dict:
        with self._connection() as connection:
            connection.execute(
                "INSERT INTO generation_history (id, created_at, payload) VALUES (?, ?, ?)",
                (entry["id"], entry["created_at"], json.dumps(entry, ensure_ascii=False)),
            )
        return entry

    def list_history(self) -> list[dict]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT payload FROM generation_history ORDER BY created_at DESC"
            ).fetchall()
        entries = []
        for row in rows:
            try:
                entry = json.loads(row["payload"])
            except (TypeError, json.JSONDecodeError):
                continue
            if isinstance(entry, dict):
                entries.append(entry)
        return entries

    def get_history_entry(self, entry_id: str) -> dict | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT payload FROM generation_history WHERE id = ?", (entry_id,)
            ).fetchone()
        if row is None:
            return None
        try:
            entry = json.loads(row["payload"])
        except (TypeError, json.JSONDecodeError):
            return None
        return entry if isinstance(entry, dict) else None

    def remove_history_entry(self, entry_id: str) -> bool:
        with self._connection() as connection:
            cursor = connection.execute("DELETE FROM generation_history WHERE id = ?", (entry_id,))
        return cursor.rowcount > 0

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

    def remove_project(self, project_id: str) -> list[str] | None:
        """Delete a project and return its uploaded file paths for filesystem cleanup."""
        with self._connection() as connection:
            row = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
            if row is None:
                return None
            paths = [item["storage_path"] for item in connection.execute(
                "SELECT storage_path FROM project_assets WHERE project_id = ?", (project_id,)
            ).fetchall()]
            connection.execute("DELETE FROM project_assets WHERE project_id = ?", (project_id,))
            connection.execute("DELETE FROM project_artifacts WHERE project_id = ?", (project_id,))
            connection.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        return paths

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

    def add_asset(self, project_id: str, *, kind: str, filename: str,
                  content_type: str, storage_path: str) -> dict | None:
        asset = {
            "id": str(uuid.uuid4()), "project_id": project_id, "kind": kind,
            "filename": filename, "content_type": content_type,
            "storage_path": storage_path,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        with self._connection() as connection:
            if connection.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone() is None:
                return None
            connection.execute(
                """INSERT INTO project_assets
                   (id, project_id, kind, filename, content_type, storage_path, created_at)
                   VALUES (:id, :project_id, :kind, :filename, :content_type, :storage_path, :created_at)""",
                asset,
            )
        return asset

    def remove_asset(self, project_id: str, asset_id: str) -> str | None:
        """Remove a project asset and return its stored path when it existed."""
        with self._connection() as connection:
            row = connection.execute(
                "SELECT storage_path FROM project_assets WHERE id = ? AND project_id = ?",
                (asset_id, project_id),
            ).fetchone()
            if row is None:
                return None
            connection.execute(
                "DELETE FROM project_assets WHERE id = ? AND project_id = ?",
                (asset_id, project_id),
            )
        return row["storage_path"]

    def remove_assets_except(self, project_id: str, kind: str, keep_ids: list[str]) -> list[str]:
        with self._connection() as connection:
            if keep_ids:
                placeholders = ",".join("?" for _ in keep_ids)
                rows = connection.execute(
                    f"SELECT id, storage_path FROM project_assets WHERE project_id = ? AND kind = ? AND id NOT IN ({placeholders})",
                    (project_id, kind, *keep_ids),
                ).fetchall()
            else:
                rows = connection.execute(
                    "SELECT id, storage_path FROM project_assets WHERE project_id = ? AND kind = ?",
                    (project_id, kind),
                ).fetchall()
            if rows:
                connection.executemany("DELETE FROM project_assets WHERE id = ?", [(row["id"],) for row in rows])
        return [row["storage_path"] for row in rows]

    def add_artifact(self, project_id: str, *, kind: str, payload: str) -> dict | None:
        artifact = {
            "id": str(uuid.uuid4()), "project_id": project_id, "kind": kind,
            "payload": payload, "created_at": datetime.now(timezone.utc).isoformat(),
        }
        with self._connection() as connection:
            if connection.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone() is None:
                return None
            connection.execute(
                """INSERT INTO project_artifacts (id, project_id, kind, payload, created_at)
                   VALUES (:id, :project_id, :kind, :payload, :created_at)""",
                artifact,
            )
        return artifact

    def save_project_artifact(self, project_id: str, *, kind: str, payload: str) -> tuple[dict | None, bool]:
        """Keep the latest analysis and brief as one canonical artifact per project."""
        with self._connection() as connection:
            if connection.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone() is None:
                return None, False
            existing = None
            if kind in {"analysis", "brief"}:
                existing_items = connection.execute(
                    "SELECT id FROM project_artifacts WHERE project_id = ? AND kind = ? ORDER BY created_at DESC",
                    (project_id, kind),
                ).fetchall()
                existing = existing_items[0] if existing_items else None
                if len(existing_items) > 1:
                    connection.executemany(
                        "DELETE FROM project_artifacts WHERE id = ?",
                        [(item["id"],) for item in existing_items[1:]],
                    )
            if existing:
                connection.execute(
                    "UPDATE project_artifacts SET payload = ? WHERE id = ?",
                    (payload, existing["id"]),
                )
                connection.execute(
                    "UPDATE projects SET updated_at = ? WHERE id = ?",
                    (datetime.now(timezone.utc).isoformat(), project_id),
                )
                row = connection.execute(
                    "SELECT id, project_id, kind, payload, created_at FROM project_artifacts WHERE id = ?",
                    (existing["id"],),
                ).fetchone()
                return dict(row), False
            artifact = {
                "id": str(uuid.uuid4()), "project_id": project_id, "kind": kind,
                "payload": payload, "created_at": datetime.now(timezone.utc).isoformat(),
            }
            connection.execute(
                "INSERT INTO project_artifacts (id, project_id, kind, payload, created_at) VALUES (:id, :project_id, :kind, :payload, :created_at)",
                artifact,
            )
            connection.execute(
                "UPDATE projects SET updated_at = ? WHERE id = ?",
                (artifact["created_at"], project_id),
            )
        return artifact, True

    def update_artifact(self, project_id: str, artifact_id: str, *, payload: str,
                        kind: str = "moodboard") -> dict | None:
        with self._connection() as connection:
            cursor = connection.execute(
                "UPDATE project_artifacts SET payload = ? WHERE id = ? AND project_id = ? AND kind = ?",
                (payload, artifact_id, project_id, kind),
            )
            if cursor.rowcount == 0:
                return None
            row = connection.execute(
                "SELECT id, project_id, kind, payload, created_at FROM project_artifacts WHERE id = ?",
                (artifact_id,),
            ).fetchone()
        return dict(row)

    def get_workspace(self, project_id: str) -> dict | None:
        with self._connection() as connection:
            project = connection.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
            if project is None:
                return None
            assets = connection.execute(
                "SELECT id, kind, filename, content_type, created_at FROM project_assets WHERE project_id = ? ORDER BY created_at",
                (project_id,),
            ).fetchall()
            artifacts = connection.execute(
                "SELECT id, kind, payload, created_at FROM project_artifacts WHERE project_id = ? ORDER BY created_at",
                (project_id,),
            ).fetchall()
        artifact_items = [dict(row) for row in artifacts]
        for item in artifact_items:
            try:
                item["payload"] = json.loads(item["payload"])
            except (TypeError, json.JSONDecodeError):
                item["payload"] = {}
        return {"project": dict(project), "assets": [dict(row) for row in assets],
                "artifacts": artifact_items}

"""Contract tests for the shared Quick/Pro project API."""

import tempfile
import unittest
import os
from pathlib import Path

import example_app
from backend.projects import ProjectRepository

# example_app loads the local .env for application runtime. The AI unit tests
# assert their documented default independently from a developer's .env.
os.environ.pop("OLLAMA_NUM_CTX", None)


class ProjectsApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        repository = ProjectRepository(Path(self.temp_dir.name) / "projects.sqlite3")
        repository.initialize()
        example_app.app.extensions["project_repository"] = repository
        self.client = example_app.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_creates_and_lists_projects_for_both_modes(self):
        quick = self.client.post("/api/projects", json={
            "name": "Кухня", "mode": "quick", "description": "Тёплый минимализм",
        })
        pro = self.client.post("/api/projects", json={
            "name": "Айдентика", "mode": "pro",
        })

        self.assertEqual(quick.status_code, 201)
        self.assertEqual(pro.status_code, 201)
        self.assertEqual(len(self.client.get("/api/projects").get_json()["data"]), 2)
        filtered = self.client.get("/api/projects?mode=quick").get_json()["data"]
        self.assertEqual([item["name"] for item in filtered], ["Кухня"])

    def test_rejects_invalid_mode_and_missing_name(self):
        bad_mode = self.client.post("/api/projects", json={"name": "Тест", "mode": "team"})
        no_name = self.client.post("/api/projects", json={"mode": "quick"})

        self.assertEqual(bad_mode.status_code, 400)
        self.assertEqual(no_name.status_code, 400)

    def test_rejects_blank_name_on_update(self):
        created = self.client.post("/api/projects", json={"name": "Тест", "mode": "quick"})
        project_id = created.get_json()["data"]["id"]

        response = self.client.patch(f"/api/projects/{project_id}", json={"name": "  "})

        self.assertEqual(response.status_code, 400)

    def test_gets_and_updates_project(self):
        created = self.client.post("/api/projects", json={"name": "Черновик", "mode": "pro"})
        project_id = created.get_json()["data"]["id"]

        updated = self.client.patch(
            f"/api/projects/{project_id}", json={"name": "Финальный бриф"}
        )

        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["data"]["name"], "Финальный бриф")
        self.assertEqual(self.client.get(f"/api/projects/{project_id}").status_code, 200)
        self.assertEqual(self.client.get("/api/projects/missing").status_code, 404)

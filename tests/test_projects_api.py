"""Contract tests for the shared Quick/Pro project API."""

import tempfile
import unittest
import os
import io
from unittest.mock import patch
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
        self.addCleanup(self.temp_dir.cleanup)
        self._previous_upload_dir = example_app.app.config.get("PROJECT_UPLOAD_DIR")
        self.addCleanup(self._restore_upload_dir)

    def _restore_upload_dir(self):
        if self._previous_upload_dir is not None:
            example_app.app.config["PROJECT_UPLOAD_DIR"] = self._previous_upload_dir

    def tearDown(self):
        pass

    def test_analyze_endpoint_requires_object_for_quick_mode(self):
        response = self.client.post("/api/analyze", data={
            "mode": "quick",
            "images": (io.BytesIO(b"ref"), "ref.png", "image/png"),
        }, content_type="multipart/form-data")

        self.assertEqual(response.status_code, 400)
        self.assertIn("фотографию объекта", response.get_json()["error"])

    def test_pro_analysis_without_images_requires_text_context(self):
        empty = self.client.post("/api/analyze", data={"mode": "pro"}, content_type="multipart/form-data")
        self.assertEqual(empty.status_code, 400)
        self.assertIn("описание проекта", empty.get_json()["error"])

    @patch("backend.api.generate_text_only_analysis", return_value={
        "summary": "Предварительное направление", "images_analysis": [], "analysis_type": "text_only",
    })
    def test_pro_analysis_without_images_uses_text_direction(self, generate_mock):
        response = self.client.post("/api/analyze", data={
            "mode": "pro", "description": "Создать айдентику кофейни",
            "reference_urls": ["https://pinterest.com/example"],
            "language": "en",
        }, content_type="multipart/form-data")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["data"]["analysis_type"], "text_only")
        generate_mock.assert_called_once_with("Создать айдентику кофейни", ["https://pinterest.com/example"], "en")

    @patch("backend.api.analyze_references", return_value={"summary": "Готово"})
    def test_quick_analysis_passes_generic_context_and_separate_images(self, analyze_mock):
        response = self.client.post("/api/analyze", data={
            "mode": "quick",
            "context_type": "Постер",
            "context_keep": "Логотип",
            "description": "Сделать выразительнее",
            "images": (io.BytesIO(b"reference-bytes"), "reference.png", "image/png"),
            "object_images": (io.BytesIO(b"current-bytes"), "current.png", "image/png"),
        }, content_type="multipart/form-data")

        self.assertEqual(response.status_code, 200)
        args, kwargs = analyze_mock.call_args
        self.assertEqual(args[1], "Тип: Постер\nЗадача: Сделать выразительнее\nВажно сохранить: Логотип")
        self.assertEqual(args[0], [("reference.png", b"reference-bytes")])
        self.assertEqual(kwargs["object_images"], [("current.png", b"current-bytes")])
        self.assertEqual(kwargs["mode"], "quick")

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

    def test_deletes_project_and_its_uploaded_files(self):
        created = self.client.post("/api/projects", json={"name": "Удалить", "mode": "pro"})
        project_id = created.get_json()["data"]["id"]
        upload_root = Path(self.temp_dir.name) / "uploads"
        example_app.app.config["PROJECT_UPLOAD_DIR"] = str(upload_root)
        self.client.post(
            f"/api/projects/{project_id}/assets",
            data={"kind": "reference", "files": (io.BytesIO(b"ref"), "ref.png", "image/png")},
            content_type="multipart/form-data",
        )
        files = [path for path in upload_root.rglob("*") if path.is_file()]

        removed = self.client.delete(f"/api/projects/{project_id}")

        self.assertEqual(removed.status_code, 200)
        self.assertEqual(self.client.get(f"/api/projects/{project_id}").status_code, 404)
        self.assertTrue(files)
        self.assertFalse(any(path.exists() for path in files))

    def test_saves_and_updates_pro_color_studio_palette(self):
        created = self.client.post("/api/projects", json={"name": "Цвета", "mode": "pro"})
        project_id = created.get_json()["data"]["id"]
        saved = self.client.post(f"/api/projects/{project_id}/artifacts", json={
            "kind": "palette", "payload": {"colors": [{"name": "Тёплый", "hex": "#AABBCC", "usage": "Фон"}]},
        })
        artifact_id = saved.get_json()["data"]["id"]
        updated = self.client.put(f"/api/projects/{project_id}/artifacts/{artifact_id}", json={
            "kind": "palette", "payload": {"colors": [{"name": "Акцент", "hex": "#112233", "usage": "Кнопки"}]},
        })
        self.assertEqual(saved.status_code, 201)
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["data"]["payload"]["colors"][0]["hex"], "#112233")

        quick = self.client.post("/api/projects", json={"name": "Quick", "mode": "quick"})
        rejected = self.client.post(f"/api/projects/{quick.get_json()['data']['id']}/artifacts", json={
            "kind": "palette", "payload": {"colors": []},
        })
        self.assertEqual(rejected.status_code, 400)

    def test_saves_typography_studio_system(self):
        created = self.client.post("/api/projects", json={"name": "Шрифты", "mode": "pro"})
        project_id = created.get_json()["data"]["id"]
        typography = {
            "style": "Выразительный заголовок",
            "recommendations": "Читаемый основной текст",
            "sample": "Пример",
            "roles": [
                {"role": "heading", "family": "Georgia, serif", "size": 42},
                {"role": "body", "family": "system-ui, sans-serif", "size": 16},
                {"role": "accent", "family": "Arial, sans-serif", "size": 13},
            ],
        }
        saved = self.client.post(f"/api/projects/{project_id}/artifacts", json={
            "kind": "typography", "payload": typography,
        })
        updated_payload = {**typography, "style": "Редакционный стиль"}
        updated = self.client.put(f"/api/projects/{project_id}/artifacts/{saved.get_json()['data']['id']}", json={
            "kind": "typography", "payload": updated_payload,
        })
        self.assertEqual(saved.status_code, 201)
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["data"]["payload"]["style"], "Редакционный стиль")

        invalid = self.client.post(f"/api/projects/{project_id}/artifacts", json={
            "kind": "typography", "payload": {**typography, "roles": [{"role": "heading", "family": "evil", "size": 42}]},
        })
        self.assertEqual(invalid.status_code, 400)

    def test_uploads_asset_and_persists_artifact_in_workspace(self):
        created = self.client.post("/api/projects", json={"name": "Тест", "mode": "quick"})
        project_id = created.get_json()["data"]["id"]
        upload_root = Path(self.temp_dir.name) / "uploads"
        example_app.app.config["PROJECT_UPLOAD_DIR"] = str(upload_root)

        uploaded = self.client.post(
            f"/api/projects/{project_id}/assets",
            data={"kind": "object", "files": (io.BytesIO(b"fake-image-data"), "room.png", "image/png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(uploaded.status_code, 201)
        asset = uploaded.get_json()["data"][0]
        downloaded = self.client.get(f"/api/projects/{project_id}/assets/{asset['id']}")
        self.assertEqual(downloaded.status_code, 200)
        self.assertEqual(downloaded.data, b"fake-image-data")

        saved = self.client.post(f"/api/projects/{project_id}/artifacts", json={
            "kind": "analysis", "payload": {"summary": "Светлая палитра"},
        })
        self.assertEqual(saved.status_code, 201)
        workspace = self.client.get(f"/api/projects/{project_id}").get_json()["data"]
        self.assertEqual(workspace["assets"][0]["filename"], "room.png")
        self.assertEqual(workspace["artifacts"][0]["payload"]["summary"], "Светлая палитра")

    def test_reference_image_can_be_previewed_and_removed_from_library(self):
        created = self.client.post("/api/projects", json={"name": "Moodboard", "mode": "pro"})
        project_id = created.get_json()["data"]["id"]
        upload_root = Path(self.temp_dir.name) / "uploads"
        example_app.app.config["PROJECT_UPLOAD_DIR"] = str(upload_root)
        uploaded = self.client.post(
            f"/api/projects/{project_id}/assets",
            data={"kind": "reference", "files": (io.BytesIO(b"image-data"), "ref.png", "image/png")},
            content_type="multipart/form-data",
        )
        asset_id = uploaded.get_json()["data"][0]["id"]

        preview = self.client.get(f"/api/projects/{project_id}/assets/{asset_id}?inline=1")
        preview.close()
        removed = self.client.delete(f"/api/projects/{project_id}/assets/{asset_id}")
        missing = self.client.get(f"/api/projects/{project_id}/assets/{asset_id}?inline=1")

        self.assertEqual(preview.status_code, 200)
        self.assertIn("inline", preview.headers.get("Content-Disposition", ""))
        self.assertEqual(removed.status_code, 200)
        self.assertEqual(missing.status_code, 404)
        self.assertFalse([path for path in upload_root.rglob("*") if path.is_file()])

    def test_saves_only_http_reference_links(self):
        created = self.client.post("/api/projects", json={"name": "Портфолио", "mode": "pro"})
        project_id = created.get_json()["data"]["id"]

        saved = self.client.post(f"/api/projects/{project_id}/artifacts", json={
            "kind": "reference_link", "payload": {"url": "https://www.behance.net/gallery/123"},
        })
        rejected = self.client.post(f"/api/projects/{project_id}/artifacts", json={
            "kind": "reference_link", "payload": {"url": "javascript:alert(1)"},
        })

        self.assertEqual(saved.status_code, 201)
        self.assertEqual(saved.get_json()["data"]["payload"]["host"], "www.behance.net")
        self.assertEqual(rejected.status_code, 400)

        quick = self.client.post("/api/projects", json={"name": "Идея", "mode": "quick"})
        quick_id = quick.get_json()["data"]["id"]
        quick_link = self.client.post(f"/api/projects/{quick_id}/artifacts", json={
            "kind": "reference_link", "payload": {"url": "https://pinterest.com/example"},
        })
        self.assertEqual(quick_link.status_code, 400)

    def test_saves_and_updates_pro_moodboard(self):
        created = self.client.post("/api/projects", json={"name": "Board", "mode": "pro"})
        project_id = created.get_json()["data"]["id"]
        uploaded = self.client.post(
            f"/api/projects/{project_id}/assets",
            data={"kind": "reference", "files": (io.BytesIO(b"ref"), "ref.png", "image/png")},
            content_type="multipart/form-data",
        )
        asset_id = uploaded.get_json()["data"][0]["id"]
        board = self.client.post(f"/api/projects/{project_id}/artifacts", json={
            "kind": "moodboard", "payload": {"items": [
                {"type": "reference", "asset_id": asset_id},
                {"type": "note", "text": "Главный акцент", "color": "#fff4e8"},
            ]},
        })
        artifact_id = board.get_json()["data"]["id"]
        changed = self.client.put(f"/api/projects/{project_id}/artifacts/{artifact_id}", json={
            "kind": "moodboard", "payload": {"items": [{"type": "note", "text": "Тёплый акцент"}]},
        })
        workspace = self.client.get(f"/api/projects/{project_id}").get_json()["data"]

        self.assertEqual(board.status_code, 201)
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(workspace["artifacts"][0]["payload"]["items"][0]["text"], "Тёплый акцент")

        quick = self.client.post("/api/projects", json={"name": "Quick", "mode": "quick"})
        rejected = self.client.post(f"/api/projects/{quick.get_json()['data']['id']}/artifacts", json={
            "kind": "moodboard", "payload": {"items": []},
        })
        self.assertEqual(rejected.status_code, 400)

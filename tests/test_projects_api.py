"""Contract tests for the shared Quick/Pro project API."""

import tempfile
import unittest
import os
import io
from unittest.mock import patch
from pathlib import Path
from PIL import Image

import example_app
from backend.projects import ProjectRepository

# example_app loads the local .env for application runtime. The AI unit tests
# assert their documented default independently from a developer's .env.
os.environ.pop("OLLAMA_NUM_CTX", None)


class ProjectsApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "projects.sqlite3"
        repository = ProjectRepository(self.database_path)
        repository.initialize()
        example_app.app.extensions["project_repository"] = repository
        self.client = example_app.app.test_client()
        self.addCleanup(self.temp_dir.cleanup)
        self._previous_upload_dir = example_app.app.config.get("PROJECT_UPLOAD_DIR")
        self.addCleanup(self._restore_upload_dir)

    def _restore_upload_dir(self):
        if self._previous_upload_dir is not None:
            example_app.app.config["PROJECT_UPLOAD_DIR"] = self._previous_upload_dir

    @staticmethod
    def _png_bytes(color=(230, 120, 70)):
        buffer = io.BytesIO()
        Image.new("RGB", (40, 40), color).save(buffer, format="PNG")
        return buffer.getvalue()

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

    def test_generation_history_persists_across_repository_reinitialization(self):
        created = self.client.post("/api/history", json={
            "description": "Комната", "analysis": {"summary": "Тёплый минимализм"},
            "selected_features": ["Палитра"], "brief": {"concept": "Светлый интерьер"},
        })
        entry_id = created.get_json()["data"]["id"]
        replacement_repository = ProjectRepository(self.database_path)
        replacement_repository.initialize()
        example_app.app.extensions["project_repository"] = replacement_repository

        restored = self.client.get(f"/api/history/{entry_id}")
        listed = self.client.get("/api/history")

        self.assertEqual(restored.status_code, 200)
        self.assertEqual(restored.get_json()["data"]["brief"]["concept"], "Светлый интерьер")
        self.assertEqual(listed.get_json()["data"][0]["summary"], "Тёплый минимализм")

    def test_reanalysis_replaces_the_project_analysis_instead_of_duplicating_it(self):
        project_id = self.client.post("/api/projects", json={
            "name": "Тест", "mode": "quick",
        }).get_json()["data"]["id"]
        first = self.client.post(f"/api/projects/{project_id}/artifacts", json={
            "kind": "analysis", "payload": {"summary": "Первый проход"},
        })
        repeated = self.client.post(f"/api/projects/{project_id}/artifacts", json={
            "kind": "analysis", "payload": {"summary": "Уточнённый проход"},
        })
        artifacts = self.client.get(f"/api/projects/{project_id}").get_json()["data"]["artifacts"]

        self.assertEqual(first.status_code, 201)
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(first.get_json()["data"]["id"], repeated.get_json()["data"]["id"])
        self.assertEqual([item["kind"] for item in artifacts], ["analysis"])
        self.assertEqual(artifacts[0]["payload"]["summary"], "Уточнённый проход")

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

    def test_quick_project_can_be_promoted_to_pro_without_losing_materials(self):
        project_id = self.client.post("/api/projects", json={
            "name": "Общий проект", "mode": "quick", "description": "Оставить данные",
        }).get_json()["data"]["id"]
        uploaded = self.client.post(f"/api/projects/{project_id}/assets", data={
            "kind": "object", "files": (io.BytesIO(self._png_bytes()), "object.png", "image/png"),
        }, content_type="multipart/form-data")
        asset_id = uploaded.get_json()["data"][0]["id"]
        analysis = self.client.post(f"/api/projects/{project_id}/artifacts", json={
            "kind": "analysis", "payload": {"summary": "Сохранённый Quick-анализ"},
        })
        artifact_id = analysis.get_json()["data"]["id"]

        promoted = self.client.patch(f"/api/projects/{project_id}", json={"mode": "pro"})
        workspace = self.client.get(f"/api/projects/{project_id}").get_json()["data"]

        self.assertEqual(promoted.status_code, 200)
        self.assertEqual(workspace["project"]["mode"], "pro")
        self.assertEqual(workspace["project"]["description"], "Оставить данные")
        self.assertEqual([asset["id"] for asset in workspace["assets"]], [asset_id])
        self.assertEqual([item["id"] for item in workspace["artifacts"]], [artifact_id])
        self.assertEqual(workspace["artifacts"][0]["payload"]["summary"], "Сохранённый Quick-анализ")
        self.assertEqual(self.client.get(f"/api/projects/{project_id}").status_code, 200)
        self.assertEqual(self.client.get("/api/projects/missing").status_code, 404)

    def test_deletes_project_and_its_uploaded_files(self):
        created = self.client.post("/api/projects", json={"name": "Удалить", "mode": "pro"})
        project_id = created.get_json()["data"]["id"]
        upload_root = Path(self.temp_dir.name) / "uploads"
        example_app.app.config["PROJECT_UPLOAD_DIR"] = str(upload_root)
        self.client.post(
            f"/api/projects/{project_id}/assets",
            data={"kind": "reference", "files": (io.BytesIO(self._png_bytes()), "ref.png", "image/png")},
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

    @patch("backend.projects_api.continue_project_work", return_value={"reply": "Понял, обновлю контраст.", "board_actions": [{"type": "note", "text": "Усилить контраст", "fill": "#f5eee6"}]})
    def test_project_chat_persists_followups_and_updated_photo(self, continue_mock):
        created = self.client.post("/api/projects", json={"name": "Итерации", "mode": "quick"})
        project_id = created.get_json()["data"]["id"]
        upload_root = Path(self.temp_dir.name) / "uploads"
        example_app.app.config["PROJECT_UPLOAD_DIR"] = str(upload_root)
        self.client.post(
            f"/api/projects/{project_id}/assets",
            data={"kind": "object", "files": (io.BytesIO(self._png_bytes()), "original.png", "image/png")},
            content_type="multipart/form-data",
        )
        analysis = self.client.post(f"/api/projects/{project_id}/artifacts", json={
            "kind": "analysis", "payload": {"summary": "Светлый постер"},
        })
        analysis.close()
        first = self.client.post(
            f"/api/projects/{project_id}/continue",
            data={
                "message": "Поменял фон, проверь контраст",
                "language": "ru",
                "image": (io.BytesIO(self._png_bytes((30, 30, 30))), "updated.png", "image/png"),
            },
            content_type="multipart/form-data",
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(len(continue_mock.call_args.kwargs["images"]), 2)
        self.assertIn("Понял", first.get_json()["data"]["messages"][-1]["content"])
        self.assertEqual(first.get_json()["data"]["messages"][-1]["board_actions"][0]["text"], "Усилить контраст")
        image_id = first.get_json()["data"]["image_asset_id"]
        preview = self.client.get(f"/api/projects/{project_id}/assets/{image_id}?inline=1")
        self.assertEqual(preview.status_code, 200)
        preview.close()

        second = self.client.post(f"/api/projects/{project_id}/continue", data={
            "message": "Сделай акцент мягче", "language": "ru",
        }, content_type="multipart/form-data")
        self.assertEqual(second.status_code, 200)
        history = continue_mock.call_args.kwargs["history"]
        self.assertEqual(len(history), 2)
        self.assertEqual(len(continue_mock.call_args.kwargs["images"]), 1)
        workspace = self.client.get(f"/api/projects/{project_id}").get_json()["data"]
        conversation = next(item for item in workspace["artifacts"] if item["kind"] == "conversation")
        self.assertEqual(len(conversation["payload"]["messages"]), 4)

    def test_uploads_asset_and_persists_artifact_in_workspace(self):
        created = self.client.post("/api/projects", json={"name": "Тест", "mode": "quick"})
        project_id = created.get_json()["data"]["id"]
        upload_root = Path(self.temp_dir.name) / "uploads"
        example_app.app.config["PROJECT_UPLOAD_DIR"] = str(upload_root)

        uploaded = self.client.post(
            f"/api/projects/{project_id}/assets",
            data={"kind": "object", "files": (io.BytesIO(self._png_bytes()), "room.png", "image/png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(uploaded.status_code, 201)
        asset = uploaded.get_json()["data"][0]
        downloaded = self.client.get(f"/api/projects/{project_id}/assets/{asset['id']}")
        self.assertEqual(downloaded.status_code, 200)
        self.assertEqual(downloaded.mimetype, "image/jpeg")
        self.assertEqual(Image.open(io.BytesIO(downloaded.data)).format, "JPEG")
        downloaded.close()

        saved = self.client.post(f"/api/projects/{project_id}/artifacts", json={
            "kind": "analysis", "payload": {"summary": "Светлая палитра"},
        })
        self.assertEqual(saved.status_code, 201)
        workspace = self.client.get(f"/api/projects/{project_id}").get_json()["data"]
        self.assertEqual(workspace["assets"][0]["filename"], "room.jpg")
        self.assertEqual(workspace["artifacts"][0]["payload"]["summary"], "Светлая палитра")

    def test_replacing_project_image_set_removes_stale_assets_and_files(self):
        project_id = self.client.post("/api/projects", json={
            "name": "Обновление файлов", "mode": "quick",
        }).get_json()["data"]["id"]
        upload_root = Path(self.temp_dir.name) / "uploads"
        example_app.app.config["PROJECT_UPLOAD_DIR"] = str(upload_root)
        first = self.client.post(f"/api/projects/{project_id}/assets", data={
            "kind": "object", "files": (io.BytesIO(self._png_bytes()), "old.png", "image/png"),
        }, content_type="multipart/form-data")
        old_id = first.get_json()["data"][0]["id"]

        replaced = self.client.post(f"/api/projects/{project_id}/assets", data={
            "kind": "object", "replace": "1",
            "files": (io.BytesIO(self._png_bytes((30, 30, 30))), "new.png", "image/png"),
        }, content_type="multipart/form-data")
        workspace = self.client.get(f"/api/projects/{project_id}").get_json()["data"]
        old_asset = self.client.get(f"/api/projects/{project_id}/assets/{old_id}")

        self.assertEqual(replaced.status_code, 201)
        self.assertEqual([asset["filename"] for asset in workspace["assets"]], ["new.jpg"])
        self.assertEqual(old_asset.status_code, 404)
        self.assertEqual([path.name.split("_", 1)[-1] for path in upload_root.rglob("*") if path.is_file()], ["new.jpg"])

    def test_project_upload_rejects_fake_image_mimetype(self):
        project_id = self.client.post("/api/projects", json={
            "name": "Проверка файла", "mode": "pro",
        }).get_json()["data"]["id"]
        upload_root = Path(self.temp_dir.name) / "uploads"
        example_app.app.config["PROJECT_UPLOAD_DIR"] = str(upload_root)
        response = self.client.post(f"/api/projects/{project_id}/assets", data={
            "kind": "reference", "files": (io.BytesIO(b"not an image"), "fake.png", "image/png"),
        }, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(upload_root.exists())

    def test_reference_image_can_be_previewed_and_removed_from_library(self):
        created = self.client.post("/api/projects", json={"name": "Moodboard", "mode": "pro"})
        project_id = created.get_json()["data"]["id"]
        upload_root = Path(self.temp_dir.name) / "uploads"
        example_app.app.config["PROJECT_UPLOAD_DIR"] = str(upload_root)
        uploaded = self.client.post(
            f"/api/projects/{project_id}/assets",
            data={"kind": "reference", "files": (io.BytesIO(self._png_bytes()), "ref.png", "image/png")},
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
            data={"kind": "reference", "files": (io.BytesIO(self._png_bytes()), "ref.png", "image/png")},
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
        saved_items = changed.get_json()["data"]["payload"]["items"]
        self.assertTrue(saved_items[0].get("id"))
        stable_id = saved_items[0]["id"]
        changed_again = self.client.put(f"/api/projects/{project_id}/artifacts/{artifact_id}", json={
            "kind": "moodboard", "payload": {"items": [{"id": stable_id, "type": "note", "text": "Обновлено"}]},
        })
        self.assertEqual(changed_again.get_json()["data"]["payload"]["items"][0]["id"], stable_id)
        self.assertEqual(workspace["artifacts"][0]["payload"]["items"][0]["text"], "Тёплый акцент")

        quick = self.client.post("/api/projects", json={"name": "Quick", "mode": "quick"})
        rejected = self.client.post(f"/api/projects/{quick.get_json()['data']['id']}/artifacts", json={
            "kind": "moodboard", "payload": {"items": []},
        })
        self.assertEqual(rejected.status_code, 400)

    def test_local_contrast_check_reports_known_and_missing_colors(self):
        good = self.client.post("/api/projects/checks/contrast", json={"foreground": "#000000", "background": "#ffffff"})
        weak = self.client.post("/api/projects/checks/contrast", json={"foreground": "#777777", "background": "#ffffff"})
        missing = self.client.post("/api/projects/checks/contrast", json={"foreground": "bad", "background": "#ffffff"})
        self.assertEqual(good.get_json()["data"]["status"], "pass")
        self.assertGreaterEqual(good.get_json()["data"]["ratio"], 4.5)
        self.assertEqual(weak.get_json()["data"]["status"], "attention")
        self.assertEqual(missing.get_json()["data"]["status"], "insufficient_data")

    def test_dedicated_board_page_and_canvas_objects_are_saved(self):
        page = self.client.get("/board")
        self.assertEqual(page.status_code, 200)
        page.close()
        project_id = self.client.post("/api/projects", json={"name": "Board", "mode": "pro"}).get_json()["data"]["id"]
        response = self.client.post(f"/api/projects/{project_id}/artifacts", json={"kind": "moodboard", "payload": {"items": [
            {"id": "shape-one", "type": "circle", "x": 120, "y": 45, "fill": "#f0865f"},
            {"id": "line-one", "type": "stroke", "points": [[1, 2], [3, 5]], "fill": "#222222"},
        ]}})
        self.assertEqual(response.status_code, 201)
        saved = self.client.get(f"/api/projects/{project_id}").get_json()["data"]["artifacts"][0]["payload"]["items"]
        self.assertEqual(saved[0]["x"], 120)
        self.assertEqual(saved[1]["points"], [[1, 2], [3, 5]])

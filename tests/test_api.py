"""HTTP-контракт Flask API без запуска Ollama."""

import unittest
from io import BytesIO
from unittest.mock import patch

from example_app import app, history_store


class ApiTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def test_health(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["success"])

    def test_homepage_and_legacy_main_alias_are_available(self):
        for path in ("/", "/main.html"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"DESIGNITY", response.data)
                response.close()

    def test_analyze_requires_images(self):
        response = self.client.post("/api/analyze", data={})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.get_json()["success"])

    @patch("backend.api.analyze_references")
    def test_analyze_returns_service_result(self, analyze_references):
        analyze_references.return_value = {"summary": "Тест", "images_analysis": []}
        response = self.client.post(
            "/api/analyze",
            data={"images": [(BytesIO(b"image-data"), "reference.png")]},
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["success"])
        self.assertEqual(response.get_json()["data"]["summary"], "Тест")

    @patch("backend.api.generate_design_brief")
    def test_create_brief_passes_selection_to_service(self, generate_design_brief):
        generate_design_brief.return_value = {"concept": "Тестовый бриф"}
        response = self.client.post(
            "/api/create-brief",
            json={
                "analysis": {"summary": "Тест"},
                "selected_features": ["Минимализм"],
                "description": "Проект",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["success"])
        generate_design_brief.assert_called_once_with(
            analysis={"summary": "Тест"},
            selected_features=["Минимализм"],
            user_description="Проект",
        )


class HistoryTests(unittest.TestCase):
    """Тесты эндпоинтов истории генераций."""

    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()
        history_store.clear()

    def test_history_list_empty(self):
        """Пустая история возвращает пустой список."""
        response = self.client.get("/api/history")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["success"])
        self.assertEqual(response.get_json()["data"], [])

    def test_history_create_and_list(self):
        """Создание записи и получение её в списке истории."""
        payload = {
            "description": "Тестовый проект",
            "analysis": {
                "summary": "Тестовое резюме",
                "images_analysis": [
                    {"image_name": "ref1.png", "description": "Референс 1"},
                    {"image_name": "ref2.png", "description": "Референс 2"},
                ],
            },
            "selected_features": ["Минимализм", "Сетка"],
            "brief": {
                "concept": "Тестовая концепция",
                "visual_direction": "Минимализм",
            },
        }

        create_response = self.client.post(
            "/api/history",
            json=payload,
        )
        self.assertEqual(create_response.status_code, 201)
        self.assertTrue(create_response.get_json()["success"])
        entry_id = create_response.get_json()["data"]["id"]
        self.assertIsInstance(entry_id, str)

        list_response = self.client.get("/api/history")
        self.assertEqual(list_response.status_code, 200)
        data = list_response.get_json()["data"]
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["id"], entry_id)
        self.assertEqual(data[0]["description"], "Тестовый проект")
        self.assertEqual(data[0]["summary"], "Тестовое резюме")
        self.assertEqual(data[0]["image_count"], 2)

    def test_history_delete(self):
        """Удаление записи истории."""
        create_response = self.client.post(
            "/api/history",
            json={
                "description": "Для удаления",
                "analysis": {"summary": "Резюме"},
                "selected_features": [],
                "brief": {},
            },
        )
        entry_id = create_response.get_json()["data"]["id"]

        delete_response = self.client.delete(f"/api/history/{entry_id}")
        self.assertEqual(delete_response.status_code, 200)
        self.assertTrue(delete_response.get_json()["success"])

        list_response = self.client.get("/api/history")
        self.assertEqual(len(list_response.get_json()["data"]), 0)

    def test_history_delete_not_found(self):
        """Удаление несуществующей записи возвращает 404."""
        response = self.client.delete("/api/history/non-existent-id")
        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.get_json()["success"])

    def test_history_get_full_entry(self):
        """Получение полной записи истории по ID."""
        create_response = self.client.post(
            "/api/history",
            json={
                "description": "Тестовый проект",
                "analysis": {
                    "summary": "Тестовое резюме",
                    "images_analysis": [
                        {"image_name": "ref1.png", "description": "Референс 1"},
                        {"image_name": "ref2.png", "description": "Референс 2"},
                    ],
                },
                "selected_features": ["Минимализм", "Сетка"],
                "brief": {
                    "concept": "Тестовая концепция",
                    "visual_direction": "Минимализм",
                },
            },
        )
        entry_id = create_response.get_json()["data"]["id"]

        response = self.client.get(f"/api/history/{entry_id}")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["success"])
        data = response.get_json()["data"]
        self.assertEqual(data["id"], entry_id)
        self.assertEqual(data["description"], "Тестовый проект")
        self.assertEqual(data["analysis"]["summary"], "Тестовое резюме")
        self.assertEqual(len(data["analysis"]["images_analysis"]), 2)
        self.assertEqual(data["selected_features"], ["Минимализм", "Сетка"])
        self.assertEqual(data["brief"]["concept"], "Тестовая концепция")

    def test_history_get_not_found(self):
        """Получение несуществующей записи возвращает 404."""
        response = self.client.get("/api/history/non-existent-id")
        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.get_json()["success"])


if __name__ == "__main__":
    unittest.main()

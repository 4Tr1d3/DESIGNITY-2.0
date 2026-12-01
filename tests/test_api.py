"""HTTP-контракт Flask API без запуска Ollama."""

import unittest
from io import BytesIO
from unittest.mock import patch

from example_app import app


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


if __name__ == "__main__":
    unittest.main()

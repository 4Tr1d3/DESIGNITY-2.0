"""Базовые unit-тесты AI-логики без запуска Ollama."""

import json
import unittest
from io import BytesIO
from unittest.mock import patch

from PIL import Image

from backend.ai_service import (
    ReferenceAnalysisError,
    _prepare_image,
    analyze_references,
    generate_design_brief,
)


def make_png(color=(230, 100, 40)):
    buffer = BytesIO()
    Image.new("RGB", (64, 64), color).save(buffer, format="PNG")
    return buffer.getvalue()


class ImagePreparationTests(unittest.TestCase):
    def test_image_is_converted_to_jpeg_and_palette_is_extracted(self):
        prepared, palette = _prepare_image(make_png(), "reference.png")
        self.assertEqual(prepared[:2], b"\xff\xd8")
        self.assertTrue(palette)
        self.assertEqual(palette[0], "#E66428")

    def test_empty_image_is_rejected(self):
        with self.assertRaises(ReferenceAnalysisError):
            _prepare_image(b"", "empty.png")


class AnalysisTests(unittest.TestCase):
    def test_analysis_returns_one_result_per_image(self):
        response = {
            "summary": "Минималистичная концепция",
            "images_analysis": [{"description": "Первый"}, {"description": "Второй"}],
            "common_features": ["Сетка"],
            "differences": ["Разные оттенки"],
            "style_keywords": ["минимализм"],
            "design_recommendations": [],
        }
        with patch("backend.ai_service.chat", return_value=json.dumps(response, ensure_ascii=False)):
            result = analyze_references(
                [("one.png", make_png()), ("two.png", make_png((20, 40, 60)))],
                "Тестовый проект",
            )
        self.assertEqual(len(result["images_analysis"]), 2)
        self.assertEqual(result["images_analysis"][0]["image_name"], "one.png")
        self.assertTrue(result["color_palette"])

    def test_less_than_two_images_is_rejected(self):
        with self.assertRaises(ReferenceAnalysisError):
            analyze_references([("one.png", make_png())])


class BriefTests(unittest.TestCase):
    def test_brief_requires_selected_features(self):
        with self.assertRaises(ReferenceAnalysisError):
            generate_design_brief({"summary": "Тест"}, [])

    def test_brief_is_generated_from_selected_features(self):
        response = {
            "concept": "Цельная концепция",
            "visual_direction": "Минимализм",
            "target_audience": "Требует уточнения",
            "color_palette": [],
            "typography": "Sans-serif",
            "composition": "Сетка",
            "mood": "Спокойный",
            "key_elements": ["Карточки"],
            "final_recommendations": ["Сохранить сетку"],
        }
        with patch("backend.ai_service.chat", return_value=json.dumps(response, ensure_ascii=False)):
            result = generate_design_brief(
                {"summary": "Тест", "color_palette": []},
                ["Сетка", "Минимализм"],
                "Сайт кофейни",
            )
        self.assertEqual(result["concept"], "Цельная концепция")
        self.assertEqual(result["key_elements"], ["Карточки"])


if __name__ == "__main__":
    unittest.main()

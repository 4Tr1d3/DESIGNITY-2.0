"""Базовые unit-тесты AI-логики без запуска Ollama."""

import json
import unittest
from io import BytesIO
from unittest.mock import patch

from PIL import Image

from backend.ai_service import (
    ReferenceAnalysisError,
    _chat_json,
    _prepare_image,
    analyze_references,
    generate_design_brief,
    generate_text_only_analysis,
    continue_project_work,
)
from backend.ollama_client import OllamaClientError


def make_png(color=(230, 100, 40)):
    buffer = BytesIO()
    Image.new("RGB", (64, 64), color).save(buffer, format="PNG")
    return buffer.getvalue()


class ImagePreparationTests(unittest.TestCase):
    def test_extreme_image_dimensions_are_rejected_before_decode(self):
        with patch("backend.ai_service.Image.open") as open_image:
            open_image.return_value.format = "PNG"
            open_image.return_value.width = 10000
            open_image.return_value.height = 10000
            with self.assertRaisesRegex(ReferenceAnalysisError, "слишком большое разрешение"):
                _prepare_image(b"header", "oversized.png")
        open_image.return_value.load.assert_not_called()

    def test_image_is_converted_to_jpeg_and_palette_is_extracted(self):
        prepared, palette = _prepare_image(make_png(), "reference.png")
        self.assertEqual(prepared[:2], b"\xff\xd8")
        self.assertTrue(palette)
        self.assertEqual(palette[0], "#E66428")

    def test_large_reference_is_resized_before_model_inference(self):
        buffer = BytesIO()
        Image.new("RGB", (2400, 1200), (120, 130, 140)).save(buffer, format="JPEG")
        prepared, _ = _prepare_image(buffer.getvalue(), "large.jpg")
        with Image.open(BytesIO(prepared)) as image:
            self.assertEqual(image.size, (1600, 800))

    def test_empty_image_is_rejected(self):
        with self.assertRaises(ReferenceAnalysisError):
            _prepare_image(b"", "empty.png")


class AnalysisTests(unittest.TestCase):
    @staticmethod
    def batch_response():
        return {
            "summary": "Общий стиль группы",
            "images_analysis": [
                {
                    "description": "Изображение группы",
                    "visual_style": "Минимализм",
                    "composition": "Сетка",
                    "typography": "Нейтральная",
                    "mood": "Спокойный",
                    "graphic_features": ["Линии"],
                }
            ],
            "common_features": ["Сетка"],
            "differences": ["Разный масштаб"],
            "style_keywords": ["минимализм"],
            "design_recommendations": [],
        }

    @staticmethod
    def merge_response():
        return {
            "summary": "Единое визуальное направление",
            "common_features": ["Сетка"],
            "differences": ["Разный масштаб"],
            "style_keywords": ["минимализм"],
            "typography": {
                "recommended_style": "Нейтральная",
                "characteristics": [],
                "recommendations": "Сохранить иерархию",
            },
            "composition": {
                "principles": ["Сетка"],
                "recommendations": "Соблюдать отступы",
            },
            "design_recommendations": [],
        }

    def test_analysis_batches_2_3_6_and_9_images(self):
        for image_count in (2, 3, 6, 9):
            with self.subTest(image_count=image_count):
                def fake_chat(prompt, images=None, **_kwargs):
                    if images is None:
                        return json.dumps(self.merge_response(), ensure_ascii=False)
                    return json.dumps(self.batch_response(), ensure_ascii=False)

                with patch("backend.ai_service.chat", side_effect=fake_chat) as mock_chat:
                    result = analyze_references([
                        (f"image-{index}.png", make_png((index * 15, 40, 60)))
                        for index in range(image_count)
                    ])

                image_calls = [
                    call for call in mock_chat.call_args_list
                    if len(call.args) > 1 and call.args[1] is not None
                ]
                self.assertEqual(
                    [len(call.args[1]) for call in image_calls],
                    [3] * (image_count // 3) + ([image_count % 3] if image_count % 3 else [])
                    if image_count > 3 else [image_count],
                )
                self.assertTrue(all(call.kwargs["num_predict"] == 5500 for call in image_calls))
                if image_count > 3:
                    merge_calls = [
                        call for call in mock_chat.call_args_list
                        if len(call.args) == 1 and call.kwargs.get("images") is None
                    ]
                    self.assertEqual(len(merge_calls), 1)
                    self.assertEqual(merge_calls[0].kwargs["num_predict"], 2800)
                    self.assertLess(len(merge_calls[0].args[0]), 12000)
                self.assertEqual(len(result["images_analysis"]), image_count)

    def test_analysis_reports_error_from_one_group(self):
        calls = 0

        def fake_chat(_prompt, images=None, **_kwargs):
            nonlocal calls
            if images is None:
                return json.dumps(self.merge_response(), ensure_ascii=False)
            calls += 1
            if calls == 2:
                raise OllamaClientError("Временная ошибка группы")
            return json.dumps(self.batch_response(), ensure_ascii=False)

        with patch("backend.ai_service.chat", side_effect=fake_chat):
            with self.assertRaisesRegex(ReferenceAnalysisError, "Группа 2"):
                analyze_references([
                    (f"image-{index}.png", make_png((index * 15, 40, 60)))
                    for index in range(6)
                ])

        self.assertEqual(calls, 2)

    def test_analysis_returns_one_result_per_image(self):
        response = {
            "summary": "Минималистичная концепция",
            "images_analysis": [
                {"description": "Первый", "visual_score": 5, "visual_score_reason": "Ясная композиция"},
                {"description": "Второй", "visual_score": 2, "visual_score_reason": "Мало визуальных опор"},
            ],
            "common_features": ["Сетка"],
            "differences": ["Разные оттенки"],
            "style_keywords": ["минимализм"],
            "design_recommendations": [],
        }
        with patch("backend.ai_service.chat", return_value=json.dumps(response, ensure_ascii=False)) as chat_mock:
            result = analyze_references(
                [("one.png", make_png()), ("two.png", make_png((20, 40, 60)))],
                "Тестовый проект",
                language="en",
            )
        self.assertEqual(len(result["images_analysis"]), 2)
        self.assertEqual(result["images_analysis"][0]["image_name"], "one.png")
        self.assertEqual(result["images_analysis"][0]["visual_score"], 5)
        self.assertEqual(result["images_analysis"][1]["visual_score"], 2)
        self.assertIn("визуальную выразительность и полезность", chat_mock.call_args.args[0])
        self.assertIn("English", chat_mock.call_args.args[0])
        self.assertTrue(result["color_palette"])

    def test_quick_mode_uses_object_images_and_returns_recommendations(self):
        quick_response = {
            "object_summary": "Текущий вариант использует нейтральную палитру.",
            "recommended_direction": 1,
            "recommended_reason": "Лучше всего соответствует запросу на выразительность.",
            "observations": ["В центре композиции расположен основной объект."],
            "style_keywords": ["спокойный", "выразительный"],
            "directions": [
                {
                    "title": "Более выразительный акцент",
                    "concept": "Сохранить базовую композицию и усилить фокус.",
                    "changes": [
                        {"area": "Центральная часть", "action": "Добавить контрастный цветовой акцент.", "reason": "В референсе 1 акцент направляет внимание.", "reference_indices": [1]},
                        {"area": "Заголовок", "action": "Увеличить контраст заголовка с фоном.", "reason": "Заголовок станет заметнее.", "reference_indices": [1]},
                    ],
                    "preserve": ["Логотип"],
                    "tradeoff": "Акцент может отвлечь от второстепенного текста.",
                },
                {
                    "title": "Более спокойная подача",
                    "concept": "Сохранить нейтральную основу и упорядочить акценты.",
                    "changes": [
                        {"area": "Фон", "action": "Оставить светлую нейтральную основу.", "reason": "Она поддерживает спокойный тон.", "reference_indices": [1]},
                        {"area": "Подзаголовок", "action": "Отделить подзаголовок от основного текста отступом.", "reason": "Так проще читать блоки.", "reference_indices": []},
                    ],
                    "preserve": ["Логотип"],
                    "tradeoff": "Вариант будет менее контрастным.",
                },
            ],
            "recommendations": [{
                "category": "Цветовая палитра",
                "recommendation": "Рассмотреть тёплый светлый оттенок.",
                "reason": "Он поддержит спокойные референсы.",
            }],
            "color_suggestions": [{"name": "Тёплый белый", "hex": "#F2EDE3", "usage": "Фон"}],
            "constraints": ["Проверить освещение при дневном свете."],
        }

        with patch(
            "backend.ai_service.chat",
            return_value=json.dumps(quick_response, ensure_ascii=False),
        ) as chat_mock:
            result = analyze_references(
                [("reference.png", make_png((230, 220, 205)))],
                "Тип: постер\nЗадача: Сделать выразительнее\nВажно сохранить: логотип",
                object_images=[("kitchen.png", make_png((170, 160, 145)))],
                mode="quick",
            )

        self.assertEqual(result["object_analysis"]["summary"], quick_response["object_summary"])
        self.assertEqual(result["object_analysis"]["recommended_direction"], 1)
        self.assertEqual(result["object_analysis"]["recommended_reason"], quick_response["recommended_reason"])
        self.assertEqual(result["object_analysis"]["recommendations"][0]["category"], "Цветовая палитра")
        self.assertEqual(result["object_analysis"]["directions"][0]["changes"][0]["reference_indices"], [1])
        self.assertEqual(chat_mock.call_count, 1)
        self.assertEqual(len(chat_mock.call_args.args[1]), 1)
        self.assertEqual(chat_mock.call_args.kwargs["num_predict"], 700)
        with Image.open(BytesIO(chat_mock.call_args.args[1][0])) as contact_sheet:
            self.assertEqual(contact_sheet.size, (512, 512))
        prompt = chat_mock.call_args.args[0]
        self.assertIn("контактная картинка", prompt)
        self.assertIn("Важно сохранить: логотип", prompt)
        self.assertIn('"reference_number":1', prompt)
        self.assertIn("recommended_direction", prompt)

    def test_quick_mode_requires_object_image(self):
        with self.assertRaisesRegex(ReferenceAnalysisError, "фото объекта"):
            analyze_references(
                [("reference.png", make_png())], mode="quick"
            )

    def test_quick_mode_limits_reference_count_for_fast_path(self):
        references = [(f"reference-{index}.png", make_png()) for index in range(4)]
        with self.assertRaisesRegex(ReferenceAnalysisError, "не больше 3"):
            analyze_references(
                references,
                object_images=[("object.png", make_png())],
                mode="quick",
            )

    def test_less_than_two_images_is_rejected(self):
        with self.assertRaises(ReferenceAnalysisError):
            analyze_references([("one.png", make_png())])

    def test_invalid_image_does_not_block_valid_images(self):
        response = {
            "summary": "Общий стиль",
            "images_analysis": [{"description": "Первый"}, {"description": "Второй"}],
            "common_features": [],
            "differences": [],
        }
        with patch("backend.ai_service.chat", return_value=json.dumps(response)):
            result = analyze_references(
                [
                    ("broken.png", b"not-an-image"),
                    ("one.png", make_png()),
                    ("two.png", make_png((20, 40, 60))),
                ]
            )

        self.assertEqual(
            [item["image_name"] for item in result["images_analysis"]],
            ["one.png", "two.png"],
        )
        self.assertEqual(result["file_errors"][0]["image_name"], "broken.png")

    def test_truncated_json_response_is_rejected(self):
        with patch(
            "backend.ai_service.chat",
            return_value='{"summary":"РћР±СЂРµР·Р°РЅРЅС‹Р№ РѕС‚РІРµС‚"',
        ):
            with self.assertRaises(ReferenceAnalysisError):
                analyze_references(
                    [("one.png", make_png()), ("two.png", make_png((20, 40, 60)))]
                )


class BriefTests(unittest.TestCase):
    def test_invalid_model_json_is_retried_once(self):
        with patch("backend.ai_service.chat", side_effect=["{broken", '{"reply":"исправил"}']) as model:
            result = _chat_json("Верни JSON")
        self.assertEqual(result, {"reply": "исправил"})
        self.assertEqual(model.call_count, 2)
        self.assertIn("некорректным", model.call_args.args[0])

    def test_text_only_analysis_returns_provisional_direction_without_claiming_url_review(self):
        response = {
            "summary": "Сдержанная айдентика с тёплым акцентом.",
            "common_features": ["Чёткая иерархия"],
            "differences": [],
            "style_keywords": ["тёплый", "лаконичный"],
            "design_recommendations": [{"category": "Цвет", "recommendation": "Добавить терракотовый акцент."}],
            "source_note": "Предварительно по тексту; ссылки не открывались.",
        }
        with patch("backend.ai_service.chat", return_value=json.dumps(response, ensure_ascii=False)) as mock_chat:
            result = generate_text_only_analysis(
                "Айдентика кофейни", ["https://pinterest.com/example"]
            )

        self.assertEqual(result["analysis_type"], "text_only")
        self.assertEqual(result["images_analysis"], [])
        self.assertEqual(result["source_links"], ["https://pinterest.com/example"])
        self.assertIn("не открывал ссылки", mock_chat.call_args.args[0])
        self.assertIsNone(mock_chat.call_args.args[1] if len(mock_chat.call_args.args) > 1 else None)

    def test_text_only_analysis_requires_description_or_url(self):
        with self.assertRaisesRegex(ReferenceAnalysisError, "описание проекта"):
            generate_text_only_analysis("")

    def test_text_only_analysis_uses_selected_output_language(self):
        response = {"summary": "A calm visual identity", "source_note": "Preliminary text analysis; links were not opened."}
        with patch("backend.ai_service.chat", return_value=json.dumps(response)) as mock_chat:
            result = generate_text_only_analysis("Cafe identity", language="en")
        self.assertEqual(result["summary"], "A calm visual identity")
        self.assertIn("English", mock_chat.call_args.args[0])

    def test_brief_requires_selected_features(self):
        with self.assertRaises(ReferenceAnalysisError):
            generate_design_brief({"summary": "Тест"}, [])

    def test_brief_prompt_compacts_many_long_image_descriptions(self):
        from backend.prompts import build_brief_prompt

        analysis = {
            "summary": "Сводка",
            "images_analysis": [
                {
                    "image_name": f"image-{index}.png",
                    "description": "Описание " * 200,
                    "visual_style": "Стиль " * 100,
                    "composition": "Композиция " * 100,
                    "typography": "Типографика " * 100,
                    "mood": "Настроение " * 100,
                    "graphic_features": ["Графический элемент " * 50] * 8,
                }
                for index in range(10)
            ],
            "common_features": ["Общее " * 100] * 20,
            "differences": ["Различие " * 100] * 20,
            "style_keywords": ["Стиль"] * 20,
            "color_palette": [{"hex": "#112233"}] * 20,
        }
        prompt = build_brief_prompt(analysis, ["Выбранная характеристика"], "Проект " * 1000)
        self.assertLess(len(prompt), 18000)
        self.assertIn("Выбранная характеристика", prompt)
        self.assertIn("image-9.png", prompt)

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
        with patch("backend.ai_service.chat", return_value=json.dumps(response, ensure_ascii=False)) as mock_chat:
            result = generate_design_brief(
                {"summary": "Тест", "color_palette": []},
                ["Сетка", "Минимализм"],
                "Сайт кофейни",
            )
        self.assertEqual(result["concept"], "Цельная концепция")
        self.assertEqual(result["key_elements"], ["Карточки"])
        prompt = mock_chat.call_args.args[0]
        self.assertFalse(prompt.startswith("/no_think"))
        self.assertIn("Сетка", prompt)
        self.assertIn("Минимализм", prompt)
        self.assertFalse(mock_chat.call_args.kwargs["think"])
        self.assertEqual(mock_chat.call_args.kwargs["num_predict"], 2400)

    def test_brief_applies_saved_project_tools(self):
        response = {"concept": "Связная система", "color_palette": [], "key_elements": [], "final_recommendations": []}
        project_context = {
            "palette": [{"name": "Тёплый акцент", "hex": "#AABBCC", "usage": "Кнопки"}],
            "typography": {"style": "Контрастные заголовки", "roles": [{"role": "heading", "family": "Georgia, serif", "size": 40}]},
            "moodboard_notes": ["Сохранить много воздуха"],
        }
        with patch("backend.ai_service.chat", return_value=json.dumps(response, ensure_ascii=False)) as mock_chat:
            result = generate_design_brief({"summary": "Тест"}, ["Композиция"], project_context=project_context)
        prompt = mock_chat.call_args.args[0]
        self.assertIn("#AABBCC", prompt)
        self.assertIn("Georgia, serif", prompt)
        self.assertIn("Сохранить много воздуха", prompt)
        self.assertTrue(result["project_context_applied"]["typography_applied"])

    def test_project_continuation_uses_history_and_attached_updated_image(self):
        project = {"name": "Тест", "mode": "quick", "description": "Постер"}
        response = {"reply": "Сохранил композицию и добавил новый акцент.", "board_actions": [{"type": "note", "text": "Усилить акцент", "fill": "#f5eee6"}]}
        with patch("backend.ai_service.chat", return_value=json.dumps(response, ensure_ascii=False)) as mock_chat:
            reply = continue_project_work(
                project=project,
                analysis={"summary": "Светлый постер"},
                brief={"concept": "Минималистичная композиция"},
                project_context={"palette": [{"hex": "#AABBCC"}]},
                history=[{"role": "user", "content": "Сделай минималистично"}],
                user_message="Поменял фон на тёмный, проверь контраст",
                images=[b"original", b"updated"],
            )
        self.assertIn("новый акцент", reply["reply"])
        self.assertEqual(reply["board_actions"][0]["type"], "note")
        prompt = mock_chat.call_args.args[0]
        self.assertIn("Светлый постер", prompt)
        self.assertIn("Сделай минималистично", prompt)
        self.assertIn("Поменял фон на тёмный", prompt)
        self.assertIn("new_image_attached", prompt)
        self.assertEqual(mock_chat.call_args.args[1], [b"original", b"updated"])


if __name__ == "__main__":
    unittest.main()

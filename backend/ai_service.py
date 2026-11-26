"""AI-сервис Designity на базе локальной Qwen3-VL через Ollama."""

from __future__ import annotations

import json
import logging
from io import BytesIO

from PIL import Image, UnidentifiedImageError

from .ollama_client import OllamaClientError, chat
from .prompts import build_brief_prompt, build_reference_analysis_prompt

logger = logging.getLogger(__name__)

MIN_IMAGES = 2
MAX_IMAGES = 10
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_SIDE = 1600
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


class ReferenceAnalysisError(Exception):
    """Понятная ошибка обработки референсов или генерации брифа."""


def _extract_json(response_text: str) -> dict:
    """Извлекает полноценный JSON-объект из ответа модели."""
    text = (response_text or "").strip()
    if not text:
        raise ReferenceAnalysisError("Нейросеть вернула пустой ответ.")

    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\\n".join(lines).strip()

    decoder = json.JSONDecoder()
    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        result = None
        # Игнорируем случайный текст до/после JSON, но не подделываем
        # недостающие данные и не маскируем оборванный ответ.
        for position, character in enumerate(text):
            if character != "{":
                continue
            try:
                candidate, _ = decoder.raw_decode(text[position:])
            except json.JSONDecodeError:
                continue
            if isinstance(candidate, dict):
                result = candidate
                break

        if result is None:
            logger.error(
                "Некорректный/неполный JSON. Длина ответа: %s; конец ответа: %r",
                len(text),
                text[-500:],
            )
            raise ReferenceAnalysisError(
                "Нейросеть вернула неполный или некорректный JSON. "
                "Попробуйте сократить описание проекта или повторить запрос."
            )

    if not isinstance(result, dict):
        raise ReferenceAnalysisError("Ответ нейросети должен быть JSON-объектом.")
    return result


def _prepare_image(file_bytes: bytes, filename: str) -> tuple[bytes, list[str]]:
    """Проверяет, нормализует изображение и извлекает реальные доминирующие цвета."""
    if not file_bytes:
        raise ReferenceAnalysisError(f"Файл {filename} пустой.")
    if len(file_bytes) > MAX_IMAGE_BYTES:
        raise ReferenceAnalysisError(f"Файл {filename} превышает 10 МБ.")

    try:
        image = Image.open(BytesIO(file_bytes))
        if image.format not in ALLOWED_FORMATS:
            raise ReferenceAnalysisError(
                f"Формат {filename} не поддерживается. Используйте JPEG, PNG или WEBP."
            )
        image.load()

        if image.mode in ("RGBA", "LA") or "transparency" in image.info:
            rgba = image.convert("RGBA")
            background = Image.new("RGBA", rgba.size, "white")
            image = Image.alpha_composite(background, rgba).convert("RGB")
        else:
            image = image.convert("RGB")

        # Извлекаем палитру из пикселей, а не просим нейросеть угадывать HEX-коды.
        sample = image.copy()
        sample.thumbnail((256, 256))
        quantized = sample.quantize(colors=5, method=Image.Quantize.MEDIANCUT)
        color_counts = sorted(quantized.getcolors(256 * 256) or [], reverse=True)
        raw_palette = quantized.getpalette() or []
        dominant_colors: list[str] = []
        for _, palette_index in color_counts:
            offset = palette_index * 3
            rgb = raw_palette[offset:offset + 3]
            if len(rgb) == 3:
                hex_color = "#{:02X}{:02X}{:02X}".format(*rgb)
                if hex_color not in dominant_colors:
                    dominant_colors.append(hex_color)
            if len(dominant_colors) == 5:
                break

        if max(image.size) > MAX_IMAGE_SIDE:
            image.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE), Image.Resampling.LANCZOS)

        output = BytesIO()
        image.save(output, format="JPEG", quality=88, optimize=True)
        return output.getvalue(), dominant_colors

    except ReferenceAnalysisError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ReferenceAnalysisError(
            f"Не удалось прочитать или обработать изображение {filename}."
        ) from exc


def _validate_analysis_shape(result: dict, images: list[tuple[str, bytes]], palettes: list[list[str]]) -> dict:
    result.setdefault("summary", "Общее описание не получено.")
    image_results = result.get("images_analysis")
    if not isinstance(image_results, list):
        image_results = []

    normalized_images = []
    for index, (filename, _) in enumerate(images):
        item = image_results[index] if index < len(image_results) and isinstance(image_results[index], dict) else {}
        item["image_name"] = filename
        item.setdefault("description", "Описание не получено.")
        item.setdefault("visual_style", "Не удалось надёжно определить.")
        item["colors"] = palettes[index]
        item.setdefault("composition", "Не удалось надёжно определить.")
        item.setdefault("typography", "Не удалось надёжно определить.")
        item.setdefault("mood", "Не удалось надёжно определить.")
        item.setdefault("graphic_features", [])
        normalized_images.append(item)

    result["images_analysis"] = normalized_images
    for key in ("common_features", "differences", "style_keywords", "design_recommendations"):
        if not isinstance(result.get(key), list):
            result[key] = []

    # Собираем палитру из реальных пикселей и убираем визуально близкие оттенки.
    palette_items = []
    seen_rgb: list[tuple[int, int, int]] = []

    def to_rgb(hex_color: str) -> tuple[int, int, int]:
        value = hex_color.lstrip("#")
        return tuple(int(value[index:index + 2], 16) for index in (0, 2, 4))

    for image_index, colors in enumerate(palettes, start=1):
        for hex_color in colors:
            if not isinstance(hex_color, str) or len(hex_color) != 7 or not hex_color.startswith("#"):
                continue
            rgb = to_rgb(hex_color)
            is_similar = any(
                sum((rgb[channel] - old[channel]) ** 2 for channel in range(3)) ** 0.5 < 32
                for old in seen_rgb
            )
            if is_similar:
                continue

            seen_rgb.append(rgb)
            palette_items.append({
                "color": f"Цвет {len(palette_items) + 1}",
                "hex": hex_color,
                "usage": f"Извлечён из референса {image_index}; роль определяется в дизайн-брифе.",
            })
            if len(palette_items) >= 6:
                break
        if len(palette_items) >= 6:
            break
    result["color_palette"] = palette_items
    result.setdefault("typography", {"recommended_style": "Требует уточнения", "characteristics": [], "recommendations": ""})
    result.setdefault("composition", {"principles": [], "recommendations": ""})
    return result


def analyze_references(images: list[tuple[str, bytes]], user_description: str = "") -> dict:
    """Анализирует 2–10 референсов локальной моделью Qwen3-VL."""
    if not images:
        raise ReferenceAnalysisError("Необходимо загрузить изображения.")
    if len(images) < MIN_IMAGES:
        raise ReferenceAnalysisError("Для анализа необходимо загрузить минимум 2 изображения.")
    if len(images) > MAX_IMAGES:
        raise ReferenceAnalysisError("Можно загрузить максимум 10 изображений.")

    prepared_images: list[bytes] = []
    palettes: list[list[str]] = []
    filenames: list[str] = []

    for filename, raw_bytes in images:
        prepared, colors = _prepare_image(raw_bytes, filename)
        prepared_images.append(prepared)
        palettes.append(colors)
        filenames.append(filename)

    prompt = build_reference_analysis_prompt(filenames, user_description)
    logger.info("Запускаем анализ %s референсов через локальную модель Qwen.", len(images))

    try:
        response_text = chat(prompt, prepared_images)
    except OllamaClientError as exc:
        logger.exception("Ошибка локального AI-сервиса Ollama.")
        raise ReferenceAnalysisError(str(exc)) from exc

    result = _extract_json(response_text)
    result = _validate_analysis_shape(result, images, palettes)
    logger.info("Анализ референсов успешно завершён.")
    return result


def generate_design_brief(
    analysis: dict,
    selected_features: list[str],
    user_description: str = "",
) -> dict:
    """Создаёт дизайн-бриф с учётом выбранных пользователем характеристик."""
    if not isinstance(analysis, dict):
        raise ReferenceAnalysisError("Не найдены результаты анализа. Сначала проанализируйте референсы.")
    if not isinstance(selected_features, list) or not selected_features:
        raise ReferenceAnalysisError("Выберите хотя бы одну характеристику для дизайн-брифа.")

    clean_features = [str(item).strip() for item in selected_features if str(item).strip()]
    if not clean_features:
        raise ReferenceAnalysisError("Выберите хотя бы одну характеристику для дизайн-брифа.")

    prompt = build_brief_prompt(analysis, clean_features, user_description)
    try:
        response_text = chat(prompt, images=None)
    except OllamaClientError as exc:
        logger.exception("Ошибка при генерации дизайн-брифа через Ollama.")
        raise ReferenceAnalysisError(str(exc)) from exc

    result = _extract_json(response_text)
    required_fields = (
        "concept", "visual_direction", "target_audience", "color_palette",
        "typography", "composition", "mood", "key_elements", "final_recommendations",
    )
    for field in required_fields:
        result.setdefault(field, "Не указано." if field not in ("color_palette", "key_elements", "final_recommendations") else [])
    if not isinstance(result["color_palette"], list):
        result["color_palette"] = analysis.get("color_palette", [])
    if not isinstance(result["key_elements"], list):
        result["key_elements"] = []
    if not isinstance(result["final_recommendations"], list):
        result["final_recommendations"] = []

    logger.info("Дизайн-бриф сформирован с учётом %s выбранных характеристик.", len(clean_features))
    return result

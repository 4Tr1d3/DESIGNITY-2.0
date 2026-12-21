"""AI-сервис Designity на базе локальной Qwen3-VL через Ollama."""

from __future__ import annotations

import json
import logging
import re
from io import BytesIO

from PIL import Image, UnidentifiedImageError

from .ollama_client import OllamaClientError, chat
from .prompts import (
    build_analysis_merge_prompt,
    build_brief_prompt,
    build_project_followup_prompt,
    build_reference_analysis_prompt,
)

logger = logging.getLogger(__name__)

MIN_IMAGES = 2
MAX_IMAGES = 10
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000
MAX_IMAGE_SIDE = 1600
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
ANALYSIS_BATCH_SIZE = 3
IMAGE_ANALYSIS_NUM_PREDICT = 5500
MERGE_NUM_PREDICT = 2800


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
        text = "\n".join(lines).strip()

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


def _chat_json(prompt: str, images: list[bytes] | None = None, **options) -> dict:
    """Retry once when a successful model response is not valid JSON."""
    for attempt in range(2):
        retry_prompt = prompt if attempt == 0 else (
            prompt + "\nПредыдущий ответ был некорректным. Верни заново один полный валидный JSON-объект без Markdown и пояснений."
        )
        result = chat(retry_prompt, images, **options) if images else chat(retry_prompt, images=None, **options)
        try:
            return _extract_json(result)
        except ReferenceAnalysisError:
            if attempt == 1:
                raise
    raise ReferenceAnalysisError("Нейросеть не вернула корректный JSON.")


def _explicit_board_color(message: str) -> str | None:
    """Honor a plainly requested board color even if the model misses it."""
    text = (message or "").casefold()
    colors = (
        (r"ч[её]рн\w*|\bblack\b", "#111111"),
        (r"бел\w*|\bwhite\b", "#ffffff"),
        (r"сер\w*|\bgray\b|\bgrey\b", "#808080"),
        (r"красн\w*|\bred\b", "#e53935"),
        (r"син\w*|голуб\w*|\bblue\b", "#2563eb"),
        (r"зел[её]н\w*|\bgreen\b", "#16a34a"),
        (r"ж[её]лт\w*|\byellow\b", "#facc15"),
        (r"оранж\w*|\borange\b", "#f97316"),
        (r"фиолет\w*|\bpurple\b", "#8b5cf6"),
        (r"розов\w*|\bpink\b", "#ec4899"),
        (r"коричнев\w*|\bbrown\b", "#8b5e3c"),
    )
    for pattern, hex_color in colors:
        match = re.search(pattern, text)
        if not match:
            continue
        prefix = text[max(0, match.start() - 24):match.start()]
        if re.search(r"\bне\s+(?:(?:делай|используй|выбирай|крась|рисуй)\s+)?$", prefix):
            continue
        return hex_color
    return None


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
        if image.width * image.height > MAX_IMAGE_PIXELS:
            raise ReferenceAnalysisError(
                f"Изображение {filename} имеет слишком большое разрешение. Уменьшите его и повторите загрузку."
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


def _validate_analysis_shape(
    result: dict, images: list[tuple[str, bytes]], palettes: list[list[str]], language: str = "ru"
) -> dict:
    unknown = "Could not reliably identify." if language == "en" else "Не удалось надёжно определить."
    result.setdefault("summary", "No overall description was returned." if language == "en" else "Общее описание не получено.")
    image_results = result.get("images_analysis")
    if not isinstance(image_results, list):
        image_results = []

    normalized_images = []
    for index, (filename, _) in enumerate(images):
        item = image_results[index] if index < len(image_results) and isinstance(image_results[index], dict) else {}
        item["image_name"] = filename
        item.setdefault("description", "No description was returned." if language == "en" else "Описание не получено.")
        item.setdefault("visual_style", unknown)
        item["colors"] = palettes[index]
        item.setdefault("composition", unknown)
        item.setdefault("typography", unknown)
        item.setdefault("mood", unknown)
        item.setdefault("graphic_features", [])
        score = item.get("visual_score")
        item["visual_score"] = max(1, min(5, score)) if isinstance(score, int) and not isinstance(score, bool) else 3
        item.setdefault("visual_score_reason", "Score reflects composition clarity and visual impact." if language == "en" else "Оценка основана на ясности композиции и выразительности визуального решения.")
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
                "color": f"Color {len(palette_items) + 1}" if language == "en" else f"Цвет {len(palette_items) + 1}",
                "hex": hex_color,
                "usage": (f"Extracted from reference {image_index}; usage is set in the design brief."
                          if language == "en" else f"Извлечён из референса {image_index}; роль определяется в дизайн-брифе."),
            })
            if len(palette_items) >= 6:
                break
        if len(palette_items) >= 6:
            break
    result["color_palette"] = palette_items
    result.setdefault("typography", {"recommended_style": "Needs clarification" if language == "en" else "Требует уточнения", "characteristics": [], "recommendations": ""})
    result.setdefault("composition", {"principles": [], "recommendations": ""})
    return result


def _compact_batch_result(result: dict) -> dict:
    """Оставляет только компактную сводку группы для финального объединения."""
    def compact_text(value: object, limit: int = 480) -> str:
        text = str(value or "").strip()
        return text if len(text) <= limit else f"{text[:limit - 1]}…"

    typography = result.get("typography")
    typography = typography if isinstance(typography, dict) else {}
    composition = result.get("composition")
    composition = composition if isinstance(composition, dict) else {}

    images = []
    for item in result.get("images_analysis", []):
        if not isinstance(item, dict):
            continue
        graphic_features = item.get("graphic_features")
        if not isinstance(graphic_features, list):
            graphic_features = [graphic_features] if graphic_features else []
        images.append({
            "image_name": item.get("image_name", ""),
            "description": compact_text(item.get("description")),
            "visual_style": compact_text(item.get("visual_style")),
            "composition": compact_text(item.get("composition")),
            "typography": compact_text(item.get("typography")),
            "mood": compact_text(item.get("mood")),
            "visual_score": item.get("visual_score", 3),
            "visual_score_reason": compact_text(item.get("visual_score_reason"), 180),
            "graphic_features": [
                compact_text(value, 180)
                for value in graphic_features[:5]
            ],
        })

    recommendations = []
    for item in (result.get("design_recommendations") or [])[:6]:
        if isinstance(item, dict):
            recommendations.append({
                "category": compact_text(item.get("category"), 120),
                "recommendation": compact_text(item.get("recommendation")),
            })
        else:
            recommendations.append(compact_text(item))

    return {
        "images_analysis": images,
        "common_features": [compact_text(value) for value in (result.get("common_features") or [])[:8]],
        "differences": [compact_text(value) for value in (result.get("differences") or [])[:8]],
        "style_keywords": [compact_text(value, 120) for value in (result.get("style_keywords") or [])[:8]],
        "design_recommendations": recommendations,
        "typography": {
            "recommended_style": compact_text(
                typography.get("recommended_style")
            ),
            "characteristics": [
                compact_text(value, 180)
                for value in (typography.get("characteristics") or [])[:5]
            ],
            "recommendations": compact_text(
                typography.get("recommendations")
            ),
        },
        "composition": {
            "principles": [
                compact_text(value, 180)
                for value in (composition.get("principles") or [])[:5]
            ],
            "recommendations": compact_text(
                composition.get("recommendations")
            ),
        },
    }


def analyze_references(
    images: list[tuple[str, bytes]],
    user_description: str = "",
    *,
    object_images: list[tuple[str, bytes]] | None = None,
    mode: str = "pro",
    language: str = "ru",
) -> dict:
    """Анализирует 2–10 референсов локальной моделью Qwen3-VL."""
    object_images = object_images or []
    if mode not in {"quick", "pro"}:
        raise ReferenceAnalysisError("Режим должен быть quick или pro.")
    if mode == "quick" and not object_images:
        raise ReferenceAnalysisError("Для Quick Mode нужно добавить фото объекта.")
    if not images:
        raise ReferenceAnalysisError("Необходимо загрузить изображения.")
    minimum_references = 1 if mode == "quick" else MIN_IMAGES
    if len(images) < minimum_references:
        raise ReferenceAnalysisError("Для анализа необходимо загрузить минимум 2 изображения.")
    if len(images) > MAX_IMAGES:
        raise ReferenceAnalysisError("Можно загрузить максимум 10 изображений.")
    if len(object_images) > MAX_IMAGES:
        raise ReferenceAnalysisError("Можно загрузить максимум 10 фотографий объекта.")

    prepared_records: list[tuple[str, bytes, bytes, list[str]]] = []
    file_errors: list[dict[str, str]] = []

    for filename, raw_bytes in images:
        try:
            prepared, colors = _prepare_image(raw_bytes, filename)
        except ReferenceAnalysisError as exc:
            file_errors.append({"image_name": filename, "error": str(exc)})
            continue
        prepared_records.append((filename, raw_bytes, prepared, colors))

    if len(prepared_records) < minimum_references:
        if file_errors:
            details = " ".join(item["error"] for item in file_errors)
            raise ReferenceAnalysisError(
                f"Для анализа нужно минимум {minimum_references} корректных изображения. {details}"
            )
        raise ReferenceAnalysisError(
            f"Для анализа нужно минимум {minimum_references} корректных изображения."
        )

    valid_images = [(filename, raw_bytes) for filename, raw_bytes, _, _ in prepared_records]
    palettes = [colors for _, _, _, colors in prepared_records]
    batch_results: list[dict] = []
    batch_errors: list[str] = []

    logger.info(
        "Запускаем пакетный анализ %s референсов группами до %s изображений.",
        len(valid_images),
        ANALYSIS_BATCH_SIZE,
    )

    for batch_start in range(0, len(prepared_records), ANALYSIS_BATCH_SIZE):
        batch = prepared_records[batch_start:batch_start + ANALYSIS_BATCH_SIZE]
        batch_number = batch_start // ANALYSIS_BATCH_SIZE + 1
        batch_images = [(filename, raw_bytes) for filename, raw_bytes, _, _ in batch]
        batch_prepared = [prepared for _, _, prepared, _ in batch]
        batch_palettes = [colors for _, _, _, colors in batch]
        prompt = build_reference_analysis_prompt(
            [filename for filename, _, _, _ in batch],
            user_description,
            language,
        )

        try:
            batch_result = _chat_json(prompt, batch_prepared, think=False, num_predict=IMAGE_ANALYSIS_NUM_PREDICT)
            batch_results.append(
                _validate_analysis_shape(batch_result, batch_images, batch_palettes, language)
            )
        except (OllamaClientError, ReferenceAnalysisError) as exc:
            logger.exception("Ошибка анализа группы референсов %s.", batch_number)
            batch_errors.append(f"Группа {batch_number}: {exc}")

    if batch_errors:
        raise ReferenceAnalysisError(
            "Не удалось завершить анализ всех групп референсов. "
            + " ".join(batch_errors)
        )

    combined_images = [
        image
        for batch_result in batch_results
        for image in batch_result.get("images_analysis", [])
    ]

    if len(batch_results) == 1:
        result = batch_results[0]
    else:
        merge_prompt = build_analysis_merge_prompt(
            [_compact_batch_result(batch_result) for batch_result in batch_results],
            user_description,
            language,
        )
        try:
            result = _chat_json(
                merge_prompt,
                think=False,
                num_predict=MERGE_NUM_PREDICT,
            )
        except (OllamaClientError, ReferenceAnalysisError) as exc:
            logger.exception("Ошибка объединения результатов групп референсов.")
            raise ReferenceAnalysisError(
                f"Не удалось объединить результаты анализа групп. {exc}"
            ) from exc

        result["images_analysis"] = combined_images

    result = _validate_analysis_shape(result, valid_images, palettes, language)
    if mode == "quick":
        prepared_objects = []
        object_palettes = []
        object_errors = []
        for filename, raw_bytes in object_images:
            try:
                prepared, colors = _prepare_image(raw_bytes, filename)
                prepared_objects.append((filename, prepared))
                object_palettes.append(colors)
            except ReferenceAnalysisError as exc:
                object_errors.append({"image_name": filename, "error": str(exc)})
        if not prepared_objects:
            details = " ".join(item["error"] for item in object_errors)
            raise ReferenceAnalysisError(
                "Для Quick Mode требуется хотя бы одно корректное фото объекта. " + details
            )

        context = {
            "description": user_description,
            "object_images": [
                {"image_name": name, "extracted_colors": colors}
                for (name, _), colors in zip(prepared_objects, object_palettes)
            ],
            "reference_images": [
                {
                    "reference_number": index,
                    "image_name": image.get("image_name"),
                    "description": image.get("description"),
                    "visual_style": image.get("visual_style"),
                    "composition": image.get("composition"),
                    "mood": image.get("mood"),
                    "colors": image.get("colors", []),
                }
                for index, image in enumerate(result.get("images_analysis", []), start=1)
            ],
            "reference_analysis": {
                "summary": result.get("summary"),
                "common_features": result.get("common_features"),
                "style_keywords": result.get("style_keywords"),
                "design_recommendations": result.get("design_recommendations"),
            },
        }
        quick_prompt = (
            "Ты — универсальный визуальный консультант. Первые изображения — текущий вариант, следующие текстовые "
            "данные описывают задачу; референсы уже проанализированы в контексте. Текущим вариантом может быть "
            "предмет, упаковка, графика, интерфейс, одежда, пространство или другой визуальный результат. "
            "Не предполагай тип объекта, если он неясен по изображению или контексту. Сначала опиши только видимые "
            "наблюдения и отдели их от предположений. Сформируй 2–3 различающихся, реалистичных направления улучшения. "
            "После сравнения выбери одно самое подходящее направление с учётом задачи и того, что важно сохранить; "
            "верни его порядковый номер (начиная с 1) в recommended_direction и коротко объясни выбор в recommended_reason. "
            "Для каждого направления укажи: название, общий замысел и список конкретных изменений; в каждом изменении "
            "обозначь область (где), действие (что и как сделать), причину и номера референсов, которые послужили "
            "визуальной опорой (нумерация с 1; пустой список, если опоры нет). Номер должен совпадать с reference_number "
            "в описаниях референсов. Учитывай пожелания и то, что пользователь "
            "просит сохранить. Не выдумывай размеры, бюджет, свойства материалов, технические ограничения или факты, "
            "которых нельзя увидеть. Отмечай вопросы, которые нужно уточнить перед реализацией. Не создавай URL и "
            "не утверждай, что предлагаемый результат уже визуализирован. Цветовые идеи можно дать как предложения, "
            "не как точное измерение пикселей. Верни только JSON по схеме: {object_summary: string, "
            "recommended_direction: number, recommended_reason: string, observations: "
            "[string], directions: [{title: string, concept: string, changes: [{area: string, action: string, "
            "reason: string, reference_indices: [number]}]}], recommendations: [{category: string, recommendation: "
            "string, reason: string}], color_suggestions: [{name: string, hex: string, usage: string}], "
            "constraints: [string]}. "
            + f"Все текстовые поля JSON верни на {'English' if language == 'en' else 'русском языке'}. Контекст проекта и краткие результаты референсов: "
            + json.dumps(context, ensure_ascii=False, separators=(",", ":"))
        )
        try:
            quick_payload = _chat_json(
                quick_prompt,
                images=[image for _, image in prepared_objects],
                think=False,
                num_predict=2200,
            )
        except (OllamaClientError, ReferenceAnalysisError) as exc:
            raise ReferenceAnalysisError(
                f"Не удалось сформировать рекомендации для объекта. {exc}"
            ) from exc

        result["object_analysis"] = {
            "images": [
                {"image_name": name, "colors": colors}
                for (name, _), colors in zip(prepared_objects, object_palettes)
            ],
            "summary": str(quick_payload.get("object_summary") or ("No description was returned." if language == "en" else "Описание объекта не получено.")),
            "recommended_direction": quick_payload.get("recommended_direction") if isinstance(quick_payload.get("recommended_direction"), int) else 1,
            "recommended_reason": str(quick_payload.get("recommended_reason") or ("This direction best matches the stated task and preferences." if language == "en" else "Этот вариант лучше всего соответствует указанной задаче и пожеланиям.")),
            "observations": quick_payload.get("observations") if isinstance(quick_payload.get("observations"), list) else [],
            "directions": quick_payload.get("directions") if isinstance(quick_payload.get("directions"), list) else [],
            "recommendations": quick_payload.get("recommendations") if isinstance(quick_payload.get("recommendations"), list) else [],
            "color_suggestions": quick_payload.get("color_suggestions") if isinstance(quick_payload.get("color_suggestions"), list) else [],
            "constraints": quick_payload.get("constraints") if isinstance(quick_payload.get("constraints"), list) else [],
            "file_errors": object_errors,
        }
    if file_errors:
        result["file_errors"] = file_errors
    logger.info("Анализ референсов успешно завершён.")
    return result


def generate_design_brief(
    analysis: dict,
    selected_features: list[str],
    user_description: str = "",
    language: str = "ru",
    project_context: dict | None = None,
) -> dict:
    """Создаёт дизайн-бриф с учётом выбранных пользователем характеристик."""
    if not isinstance(analysis, dict):
        raise ReferenceAnalysisError("Не найдены результаты анализа. Сначала проанализируйте референсы.")
    if not isinstance(selected_features, list) or not selected_features:
        raise ReferenceAnalysisError("Выберите хотя бы одну характеристику для дизайн-брифа.")

    clean_features = [str(item).strip() for item in selected_features if str(item).strip()]
    if not clean_features:
        raise ReferenceAnalysisError("Выберите хотя бы одну характеристику для дизайн-брифа.")

    project_context = project_context if isinstance(project_context, dict) else {}
    prompt = build_brief_prompt(analysis, clean_features, user_description, language, project_context)
    try:
        result = _chat_json(prompt, think=False, num_predict=2400)
    except OllamaClientError as exc:
        logger.exception("Ошибка при генерации дизайн-брифа через Ollama.")
        raise ReferenceAnalysisError(str(exc)) from exc

    required_fields = (
        "concept", "visual_direction", "target_audience", "color_palette",
        "typography", "composition", "mood", "key_elements", "final_recommendations",
    )
    for field in required_fields:
        result.setdefault(field, ("Not specified." if language == "en" else "Не указано.")
                          if field not in ("color_palette", "key_elements", "final_recommendations") else [])
    if not isinstance(result["color_palette"], list):
        result["color_palette"] = analysis.get("color_palette", [])
    if not isinstance(result["key_elements"], list):
        result["key_elements"] = []
    if not isinstance(result["final_recommendations"], list):
        result["final_recommendations"] = []
    if project_context:
        saved_palette = project_context.get("palette")
        moodboard_notes = project_context.get("moodboard_notes")
        result["project_context_applied"] = {
            "palette_count": min(len(saved_palette), 12) if isinstance(saved_palette, list) else 0,
            "typography_applied": bool(project_context.get("typography")),
            "moodboard_notes_count": min(len(moodboard_notes), 12) if isinstance(moodboard_notes, list) else 0,
        }

    logger.info("Дизайн-бриф сформирован с учётом %s выбранных характеристик.", len(clean_features))
    return result


def continue_project_work(
    *,
    project: dict,
    analysis: dict,
    brief: dict,
    project_context: dict,
    history: list[dict],
    user_message: str,
    images: list[bytes] | None = None,
    language: str = "ru",
) -> str:
    """Continue a saved Quick/Pro project using its history and current design decisions."""
    message = str(user_message or "").strip()
    if not message:
        raise ReferenceAnalysisError("Напиши, что нужно изменить или продолжить.")
    if len(message) > 2000:
        raise ReferenceAnalysisError("Сообщение не должно быть длиннее 2000 символов.")
    prompt = build_project_followup_prompt(
        project=project,
        analysis=analysis if isinstance(analysis, dict) else {},
        brief=brief if isinstance(brief, dict) else {},
        project_context=project_context if isinstance(project_context, dict) else {},
        history=history if isinstance(history, list) else [],
        user_message=message,
        language=language,
        has_new_image=bool(images),
    )
    try:
        response = _chat_json(
            prompt,
            images=images or None,
            think=False,
            num_predict=1400,
        )
    except (OllamaClientError, ReferenceAnalysisError) as exc:
        raise ReferenceAnalysisError(f"Не удалось продолжить работу над проектом. {exc}") from exc
    reply = response.get("reply")
    if not isinstance(reply, str) or not reply.strip():
        raise ReferenceAnalysisError("ИИ вернул пустой ответ. Попробуй уточнить пожелание.")
    raw_actions = response.get("board_actions", [])
    actions = []
    requested_color = _explicit_board_color(message)
    if isinstance(raw_actions, list):
        for action in raw_actions[:8]:
            if not isinstance(action, dict) or action.get("type") not in {"note", "text", "circle", "rectangle", "line", "arrow"}:
                continue
            text = action.get("text", "")
            fill = action.get("fill", "#f5eee6")
            if not isinstance(text, str) or not isinstance(fill, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", fill):
                continue
            clean_action = {"type": action["type"], "text": text[:300], "fill": fill}
            for key in ("x", "y"):
                value = action.get(key, 0)
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    clean_action[key] = max(-500, min(500, round(value)))
            for key in ("width", "height"):
                value = action.get(key, 180 if action["type"] in {"circle", "line", "arrow"} else 240)
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    clean_action[key] = max(60, min(600, round(value)))
            if requested_color:
                clean_action["fill"] = requested_color
            actions.append(clean_action)
    return {"reply": reply.strip()[:4000], "board_actions": actions}


def generate_text_only_analysis(
    user_description: str,
    reference_urls: list[str] | None = None,
    language: str = "ru",
) -> dict:
    """Creates a provisional Pro direction from text when the user has no image files."""
    description = str(user_description or "").strip()[:4000]
    urls = [str(url).strip()[:2048] for url in (reference_urls or []) if str(url).strip()][:20]
    if not description and not urls:
        raise ReferenceAnalysisError("Для текстового анализа добавьте описание проекта или ссылку на референс.")

    context = {"project_description": description, "reference_urls_not_opened_by_model": urls}
    response_language = "English" if language == "en" else "русском языке"
    source_note_instruction = (
        "source_note must say that this is a preliminary text analysis and the URLs were not opened."
        if language == "en" else
        "source_note должен прямо говорить, что это предварительный текстовый анализ и URL не открывались."
    )
    prompt = (
        "Ты — арт-директор. Подготовь предварительное профессиональное визуальное направление по текстовому контексту. "
        "У тебя нет загруженных изображений и ты не открывал ссылки. Не описывай содержание страниц и не утверждай, "
        "что анализировал их; считай URL только источниками, которые пользователь может открыть самостоятельно. "
        "Используй описание задачи, отделяй рекомендации от фактов, не выдумывай аудиторию или ограничения. "
        "Предложи конкретные решения по стилю, композиции, типографике и визуальным приёмам. Верни короткий валидный JSON "
        f"на {response_language} без Markdown по схеме: {{summary: string, common_features: [string], differences: [string], "
        "style_keywords: [string], design_recommendations: [{category: string, recommendation: string}], "
        "typography: {recommended_style: string, characteristics: [string], recommendations: string}, "
        "composition: {principles: [string], recommendations: string}, source_note: string}. "
        f"{source_note_instruction} Все текстовые значения JSON верни на {response_language}. Контекст: "
        + json.dumps(context, ensure_ascii=False, separators=(",", ":"))
    )
    try:
        result = _chat_json(prompt, think=False, num_predict=1800)
    except (OllamaClientError, ReferenceAnalysisError) as exc:
        raise ReferenceAnalysisError(f"Не удалось сформировать предварительное направление. {exc}") from exc

    result.setdefault("summary", "Preliminary visual direction based on the project description." if language == "en" else "Предварительное визуальное направление по описанию проекта.")
    for key in ("common_features", "differences", "style_keywords", "design_recommendations"):
        if not isinstance(result.get(key), list):
            result[key] = []
    result.setdefault("typography", {"recommended_style": "Needs clarification" if language == "en" else "Требует уточнения", "characteristics": [], "recommendations": ""})
    result.setdefault("composition", {"principles": [], "recommendations": ""})
    result["images_analysis"] = []
    result["color_palette"] = []
    result["analysis_type"] = "text_only"
    result["source_links"] = urls
    default_note = "This is a preliminary text analysis. External links were not opened." if language == "en" else "Предварительный анализ основан на описании. Внешние ссылки не открывались."
    result["source_note"] = str(result.get("source_note") or default_note)
    return result

"""HTTP API Designity: анализ референсов и генерация дизайн-брифа."""

import logging

from flask import Blueprint, jsonify, request

from .ai_service import (
    ReferenceAnalysisError,
    analyze_references,
    generate_design_brief,
    generate_text_only_analysis,
)
from .ollama_client import get_model_name, is_ollama_available

logger = logging.getLogger(__name__)
ai_bp = Blueprint("designity_ai", __name__)


@ai_bp.get("/api/ai/health")
def ai_health():
    available, message = is_ollama_available()
    return jsonify({
        "success": available,
        "service": "Designity AI",
        "provider": "Ollama",
        "model": get_model_name(),
        "status": "available" if available else "unavailable",
        "message": message,
    }), (200 if available else 503)


@ai_bp.post("/api/analyze")
def analyze():
    """Analyzes object photos against visual references when supplied."""
    uploaded = request.files.getlist("images")
    object_uploaded = request.files.getlist("object_images")
    mode = (request.form.get("mode") or "pro").strip().lower()
    language = (request.form.get("language") or "ru").strip().lower()
    if language not in {"ru", "en"}:
        language = "ru"
    description = (request.form.get("description") or "").strip()

    if len(uploaded) > 10 or len(object_uploaded) > 10:
        return jsonify({"success": False, "error": "Можно загрузить максимум 10 изображений каждого типа."}), 400

    if mode not in {"quick", "pro"}:
        return jsonify({"success": False, "error": "mode должен быть quick или pro."}), 400
    if mode == "quick" and not object_uploaded:
        return jsonify({"success": False, "error": "Добавьте фотографию объекта для Quick Mode."}), 400
    if mode == "quick" and len(object_uploaded) > 1:
        return jsonify({"success": False, "error": "Для быстрого Quick-анализа добавьте одно фото текущего варианта."}), 400
    if mode == "quick" and not uploaded:
        return jsonify({"success": False, "error": "Добавьте хотя бы один визуальный референс."}), 400
    if mode == "quick" and len(uploaded) > 3:
        return jsonify({"success": False, "error": "Для быстрого Quick-анализа добавьте не больше 3 референсов."}), 400
    reference_urls = request.form.getlist("reference_urls")[:20]
    if mode == "pro" and uploaded and len(uploaded) < 2:
        return jsonify({"success": False, "error": "Добавьте минимум два изображения или запустите текстовый анализ без изображений."}), 400
    if mode == "pro" and not uploaded and not description and not reference_urls:
        return jsonify({"success": False, "error": "Без изображений добавьте описание проекта или ссылку на референс."}), 400
    if any(not item.filename for item in uploaded + object_uploaded):
        return jsonify({"success": False, "error": "Один из загруженных файлов не имеет имени."}), 400

    try:
        images = [(item.filename, item.read()) for item in uploaded]
        object_images = [(item.filename, item.read()) for item in object_uploaded]
        analysis_description = description
        if mode == "quick":
            context_type = (request.form.get("context_type") or "").strip()[:120]
            context_audience = (request.form.get("context_audience") or "").strip()[:160]
            context_use = (request.form.get("context_use") or "").strip()[:160]
            context_keep = (request.form.get("context_keep") or "").strip()[:300]
            context_parts = []
            if context_type:
                context_parts.append(f"Тип: {context_type}")
            if context_audience:
                context_parts.append(f"Для кого: {context_audience}")
            if context_use:
                context_parts.append(f"Где будет использоваться: {context_use}")
            if description:
                context_parts.append(f"Задача: {description}")
            if context_keep:
                context_parts.append(f"Важно сохранить: {context_keep}")
            analysis_description = "\n".join(context_parts)
        if mode == "pro" and not images:
            result = generate_text_only_analysis(analysis_description, reference_urls, language)
        else:
            result = analyze_references(
                images, analysis_description, object_images=object_images, mode=mode, language=language
            )
        if mode == "quick":
            result["quick_context"] = {
                "object_type": context_type,
                "audience": context_audience,
                "use_context": context_use,
                "task": description,
                "keep": context_keep,
            }
        result["mode"] = mode
        return jsonify({"success": True, "data": result}), 200
    except ReferenceAnalysisError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    except Exception:
        logger.exception("Необработанная ошибка анализа референсов.")
        return jsonify({
            "success": False,
            "error": "Внутренняя ошибка сервера при анализе изображений.",
        }), 500


@ai_bp.post("/api/create-brief")
def create_brief():
    """Принимает результаты анализа и выбор пользователя, возвращает готовый бриф."""
    payload = request.get_json(silent=True) or {}
    try:
        result = generate_design_brief(
            analysis=payload.get("analysis"),
            selected_features=payload.get("selected_features"),
            user_description=payload.get("description", ""),
            language=payload.get("language", "ru"),
            project_context=payload.get("project_context"),
        )
        return jsonify({"success": True, "data": result}), 200
    except ReferenceAnalysisError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    except Exception:
        logger.exception("Необработанная ошибка генерации дизайн-брифа.")
        return jsonify({
            "success": False,
            "error": "Не удалось сформировать дизайн-бриф. Попробуйте ещё раз.",
        }), 500

"""HTTP API Designity: анализ референсов и генерация дизайн-брифа."""

import logging

from flask import Blueprint, jsonify, request

from .ai_service import ReferenceAnalysisError, analyze_references, generate_design_brief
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
    """Принимает multipart/form-data: images (повторяемое поле), description."""
    uploaded = request.files.getlist("images")
    description = (request.form.get("description") or "").strip()

    if not uploaded or any(not item.filename for item in uploaded):
        return jsonify({"success": False, "error": "Добавьте изображения в поле images."}), 400

    try:
        images = [(item.filename, item.read()) for item in uploaded]
        result = analyze_references(images, description)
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

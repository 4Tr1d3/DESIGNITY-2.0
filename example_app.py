"""Точка входа Designity: Flask одновременно отдаёт сайт и API."""
import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, current_app, jsonify, request, send_from_directory

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

from backend.api import ai_bp  # noqa: E402
from backend.projects import ProjectRepository  # noqa: E402
from backend.projects_api import projects_bp  # noqa: E402

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 105 * 1024 * 1024
app.config["PROJECT_UPLOAD_DIR"] = os.getenv(
    "DESIGNITY_UPLOAD_DIR", str(BASE_DIR / "data" / "uploads")
)
app.register_blueprint(ai_bp)
app.register_blueprint(projects_bp)

# SQLite is local, free and durable across container restarts when /app/data is mounted.
project_repository = ProjectRepository(
    os.getenv("DESIGNITY_DB_PATH", str(BASE_DIR / "data" / "designity.sqlite3"))
)
project_repository.initialize()
app.extensions["project_repository"] = project_repository

def _history_entry(summary: dict) -> dict:
    """Формирует запись истории из сохраняемых данных."""
    return {
        "id": str(uuid.uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "description": summary.get("description", ""),
        "analysis": summary.get("analysis", {}),
        "selected_features": summary.get("selected_features", []),
        "brief": summary.get("brief", {}),
    }


def _history_list_item(entry: dict) -> dict:
    """Формирует краткий элемент для списка истории."""
    analysis = entry.get("analysis", {}) or {}
    brief = entry.get("brief", {}) or {}
    return {
        "id": entry["id"],
        "created_at": entry["created_at"],
        "description": entry.get("description", ""),
        "summary": analysis.get("summary", ""),
        "concept": brief.get("concept", ""),
        "image_count": len(analysis.get("images_analysis", []) or []),
    }


@app.get("/")
@app.get("/main.html")
def index():
    """Главная страница сайта."""
    return send_from_directory(FRONTEND_DIR / "html", "main.html")


@app.get("/create-project.html")
@app.get("/create-project")
def create_project():
    """Страница загрузки и анализа референсов."""
    return send_from_directory(FRONTEND_DIR / "html", "create-project.html")


@app.get("/board")
@app.get("/board.html")
def project_board():
    """Dedicated project design board."""
    return send_from_directory(FRONTEND_DIR / "html", "board.html")


@app.get("/css/<path:filename>")
def frontend_css(filename):
    return send_from_directory(FRONTEND_DIR / "css", filename)


@app.get("/js/<path:filename>")
def frontend_js(filename):
    return send_from_directory(FRONTEND_DIR / "js", filename)


@app.get("/assets/<path:filename>")
def frontend_assets(filename):
    return send_from_directory(FRONTEND_DIR / "assets", filename)


@app.get("/api/health")
def health():
    return jsonify({
        "success": True,
        "service": "Designity",
        "status": "running",
    }), 200


@app.get("/api/history")
def history_list():
    """Возвращает список записей истории генераций (сначала новые)."""
    repository = current_app.extensions["project_repository"]
    items = [_history_list_item(entry) for entry in repository.list_history()]
    return jsonify({"success": True, "data": items}), 200


@app.post("/api/history")
def history_create():
    """Сохраняет новую запись генерации в историю."""
    payload = request.get_json(silent=True) or {}
    entry = _history_entry(payload)
    current_app.extensions["project_repository"].add_history_entry(entry)
    return jsonify({"success": True, "data": {"id": entry["id"]}}), 201


@app.get("/api/history/<entry_id>")
def history_get(entry_id):
    """Возвращает полную запись истории по идентификатору."""
    entry = current_app.extensions["project_repository"].get_history_entry(entry_id)
    if entry is not None:
        return jsonify({"success": True, "data": entry}), 200
    return jsonify({"success": False, "error": "Запись не найдена"}), 404


@app.delete("/api/history/<entry_id>")
def history_delete(entry_id):
    """Удаляет запись истории по идентификатору."""
    if current_app.extensions["project_repository"].remove_history_entry(entry_id):
        return jsonify({"success": True}), 200
    return jsonify({"success": False, "error": "Запись не найдена"}), 404


@app.errorhandler(413)
def request_entity_too_large(_error):
    return jsonify({
        "success": False,
        "error": "Размер запроса превышает допустимые 105 МБ.",
    }), 413


@app.errorhandler(500)
def internal_server_error(error):
    app.logger.exception("Внутренняя ошибка Flask: %s", error)
    return jsonify({
        "success": False,
        "error": "Внутренняя ошибка сервера.",
    }), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.logger.info("Запуск Designity на порту %s", port)
    app.run(host="0.0.0.0", port=port, debug=debug_mode)

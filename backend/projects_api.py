"""HTTP boundary for the shared project system."""

from flask import Blueprint, current_app, jsonify, request

from .projects import ProjectValidationError

projects_bp = Blueprint("designity_projects", __name__)


def _repository():
    return current_app.extensions["project_repository"]


@projects_bp.get("/api/projects")
def list_projects():
    try:
        projects = _repository().list(request.args.get("mode"))
    except ProjectValidationError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    return jsonify({"success": True, "data": projects}), 200


@projects_bp.post("/api/projects")
def create_project():
    try:
        project = _repository().create(request.get_json(silent=True))
    except ProjectValidationError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    return jsonify({"success": True, "data": project}), 201


@projects_bp.get("/api/projects/<project_id>")
def get_project(project_id):
    project = _repository().get(project_id)
    if project is None:
        return jsonify({"success": False, "error": "Проект не найден."}), 404
    return jsonify({"success": True, "data": project}), 200


@projects_bp.patch("/api/projects/<project_id>")
def update_project(project_id):
    try:
        project = _repository().update(project_id, request.get_json(silent=True))
    except ProjectValidationError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    if project is None:
        return jsonify({"success": False, "error": "Проект не найден."}), 404
    return jsonify({"success": True, "data": project}), 200

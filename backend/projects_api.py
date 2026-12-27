"""HTTP boundary for the shared project system."""

import json
import re
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from flask import Blueprint, current_app, jsonify, request, send_file
from werkzeug.utils import secure_filename

from .ai_service import ReferenceAnalysisError, _prepare_image, continue_project_work
from .projects import ProjectValidationError

projects_bp = Blueprint("designity_projects", __name__)


def _contrast_ratio(first: str, second: str) -> float:
    """WCAG contrast ratio for two validated six digit HEX colors."""
    def luminance(value):
        channels = [int(value[index:index + 2], 16) / 255 for index in (1, 3, 5)]
        linear = [channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4 for channel in channels]
        return sum(weight * channel for weight, channel in zip((0.2126, 0.7152, 0.0722), linear))
    light, dark = sorted((luminance(first), luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


@projects_bp.post("/api/projects/checks/contrast")
def check_contrast():
    payload = request.get_json(silent=True) or {}
    foreground, background = payload.get("foreground"), payload.get("background")
    pattern = r"#[0-9a-fA-F]{6}"
    if not isinstance(foreground, str) or not re.fullmatch(pattern, foreground) or not isinstance(background, str) or not re.fullmatch(pattern, background):
        return jsonify({"success": True, "data": {"status": "insufficient_data", "message": "Укажи оба цвета в формате HEX."}})
    ratio = _contrast_ratio(foreground, background)
    return jsonify({"success": True, "data": {"status": "pass" if ratio >= 4.5 else "attention", "ratio": round(ratio, 2), "threshold": 4.5, "foreground": foreground, "background": background, "message": "Контраст достаточен для обычного текста." if ratio >= 4.5 else "Контраст ниже 4.5:1. Затемни текст или осветли фон." if ratio < 4.5 else ""}})


def _repository():
    return current_app.extensions["project_repository"]


def _validate_palette(payload):
    colors = payload.get("colors") if isinstance(payload, dict) else None
    if not isinstance(colors, list) or len(colors) > 24:
        return "Палитра должна содержать не более 24 цветов."
    for color in colors:
        if not isinstance(color, dict) or not re.fullmatch(r"#[0-9a-fA-F]{6}", str(color.get("hex", ""))):
            return "Каждый цвет должен содержать корректный HEX-код."
        if len(str(color.get("name", ""))) > 80 or len(str(color.get("usage", ""))) > 240:
            return "Название цвета или описание роли слишком длинное."
    return None


def _validate_typography(payload):
    roles = payload.get("roles") if isinstance(payload, dict) else None
    allowed_families = {
        "system-ui, sans-serif", "Arial, sans-serif", "Georgia, serif",
        "Trebuchet MS, sans-serif", "Courier New, monospace",
    }
    if not isinstance(roles, list) or len(roles) > 4:
        return "Система должна содержать не более четырёх типографических ролей."
    for role in roles:
        if not isinstance(role, dict) or role.get("role") not in {"heading", "body", "accent"}:
            return "Недопустимая роль типографики."
        if role.get("family") not in allowed_families:
            return "Выберите шрифт из доступного системного списка."
        if not isinstance(role.get("size"), int) or not 10 <= role["size"] <= 96:
            return "Размер шрифта должен быть от 10 до 96 px."
    for field in ("style", "recommendations", "sample"):
        if not isinstance(payload.get(field, ""), str) or len(payload.get(field, "")) > 1200:
            return "Текст типографических настроек должен быть короче 1200 символов."
    return None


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
    workspace = _repository().get_workspace(project_id)
    if workspace is None:
        return jsonify({"success": False, "error": "Проект не найден."}), 404
    return jsonify({"success": True, "data": workspace}), 200


@projects_bp.post("/api/projects/<project_id>/continue")
def continue_project(project_id):
    repository = _repository()
    workspace = repository.get_workspace(project_id)
    if workspace is None:
        return jsonify({"success": False, "error": "Проект не найден."}), 404
    message = (request.form.get("message") or "").strip()
    language = (request.form.get("language") or "ru").strip().lower()
    if language not in {"ru", "en"}:
        language = "ru"
    review_iteration = request.form.get("review_iteration") == "1"
    if review_iteration and workspace["project"].get("mode") != "quick":
        return jsonify({"success": False, "error": "Проверка итерации доступна в Quick-проектах."}), 400
    if not message or len(message) > 2000:
        return jsonify({"success": False, "error": "Напиши сообщение до 2000 символов."}), 400

    artifacts = workspace["artifacts"]
    analysis = next((item["payload"] for item in reversed(artifacts) if item["kind"] == "analysis"), {})
    brief = next((item["payload"] for item in reversed(artifacts) if item["kind"] == "brief"), {})
    palette = next((item["payload"].get("colors", []) for item in reversed(artifacts) if item["kind"] == "palette"), None)
    typography = next((item["payload"] for item in reversed(artifacts) if item["kind"] == "typography"), None)
    moodboard = next((item["payload"] for item in reversed(artifacts) if item["kind"] == "moodboard"), {})
    design_board = next((item["payload"] for item in reversed(artifacts) if item["kind"] == "design_board"), {})
    quick_direction_artifact = next((item["payload"] for item in reversed(artifacts) if item["kind"] == "quick_direction"), None)
    conversation_artifact = next((item for item in reversed(artifacts) if item["kind"] == "conversation"), None)
    conversation = conversation_artifact.get("payload", {}) if conversation_artifact else {}
    history = conversation.get("messages", []) if isinstance(conversation, dict) else []
    if not isinstance(history, list):
        history = []

    uploaded_image = request.files.get("image")
    image_bytes = None
    prepared_image = None
    if uploaded_image and uploaded_image.filename:
        if uploaded_image.mimetype not in {"image/jpeg", "image/png", "image/webp"}:
            return jsonify({"success": False, "error": "Поддерживаются JPG, PNG и WEBP."}), 400
        image_bytes = uploaded_image.read(10 * 1024 * 1024 + 1)
        if len(image_bytes) > 10 * 1024 * 1024:
            return jsonify({"success": False, "error": "Фото должно быть меньше 10 МБ."}), 400
        try:
            prepared_image, _ = _prepare_image(image_bytes, uploaded_image.filename)
        except ReferenceAnalysisError as exc:
            return jsonify({"success": False, "error": str(exc)}), 400

    model_images = []
    if workspace["project"]["mode"] == "quick":
        root = Path(current_app.config.get("PROJECT_UPLOAD_DIR", "data/uploads")).resolve()
        with repository._connection() as connection:
            original = connection.execute(
                "SELECT storage_path, filename FROM project_assets WHERE project_id = ? AND kind = 'object' ORDER BY created_at LIMIT 1",
                (project_id,),
            ).fetchone()
        if original:
            original_path = Path(original["storage_path"]).resolve()
            if root in original_path.parents and original_path.is_file():
                try:
                    original_image, _ = _prepare_image(original_path.read_bytes(), original["filename"])
                    model_images.append(original_image)
                except ReferenceAnalysisError:
                    pass
    if prepared_image:
        model_images.append(prepared_image)
    if review_iteration and not prepared_image:
        return jsonify({"success": False, "error": "Добавь обновлённое фото, чтобы сравнить его с исходником."}), 400
    if review_iteration and len(model_images) < 2:
        return jsonify({"success": False, "error": "Исходное фото проекта недоступно. Загрузить сравнение без него нельзя."}), 400

    board_elements = design_board.get("elements", []) if isinstance(design_board, dict) else []
    board_summary = [
        {
            "type": item.get("type"),
            "text": str(item.get("text", ""))[:160],
            "x": item.get("x", 0),
            "y": item.get("y", 0),
            "width": item.get("width", 0),
            "height": item.get("height", 0),
            "color": item.get("backgroundColor") or item.get("strokeColor"),
        }
        for item in board_elements[:30]
        if isinstance(item, dict) and not item.get("isDeleted")
    ] if isinstance(board_elements, list) else []
    context = {
        "palette": palette if palette is not None else analysis.get("color_palette", []),
        "typography": typography if typography is not None else analysis.get("typography", {}),
        "selected_quick_direction": quick_direction_artifact.get("direction") if isinstance(quick_direction_artifact, dict) else None,
        "design_board": board_summary,
        "moodboard_notes": [
            item.get("text", "") for item in (moodboard.get("items", []) if isinstance(moodboard, dict) else [])
            if isinstance(item, dict) and item.get("type") == "note"
        ],
    }
    try:
        reply = continue_project_work(
            project=workspace["project"], analysis=analysis, brief=brief,
            project_context=context, history=history, user_message=message,
            images=model_images or ([prepared_image] if prepared_image else None),
            language=language,
            review_iteration=review_iteration,
        )
    except ReferenceAnalysisError as exc:
        return jsonify({"success": False, "error": str(exc)}), 502

    if isinstance(reply, dict):
        board_actions = reply.get("board_actions", [])
        assistant_reply = reply.get("reply", "")
    else:  # compatibility with existing mocked providers and stored integrations
        board_actions, assistant_reply = [], str(reply)
    image_asset_id = None
    if image_bytes and uploaded_image:
        safe_name = secure_filename(uploaded_image.filename) or "iteration-image"
        root = Path(current_app.config.get("PROJECT_UPLOAD_DIR", "data/uploads"))
        destination = root / project_id / f"{uuid.uuid4().hex}_{safe_name}"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(image_bytes)
        asset = repository.add_asset(
            project_id, kind="iteration", filename=safe_name,
            content_type=uploaded_image.mimetype, storage_path=str(destination),
        )
        if asset is None:
            destination.unlink(missing_ok=True)
            return jsonify({"success": False, "error": "Не удалось сохранить фото проекта."}), 404
        image_asset_id = asset["id"]

    messages = [item for item in history if isinstance(item, dict)][-22:]
    messages.extend([
        {"role": "user", "content": message, "image_asset_id": image_asset_id},
        {"role": "assistant", "content": assistant_reply, "board_actions": board_actions},
    ])
    payload = {"messages": messages[-24:]}
    if conversation_artifact:
        saved = repository.update_artifact(
            project_id, conversation_artifact["id"],
            payload=json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
            kind="conversation",
        )
    else:
        saved = repository.add_artifact(
            project_id, kind="conversation",
            payload=json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        )
    if saved is None:
        return jsonify({"success": False, "error": "Не удалось сохранить диалог проекта."}), 404
    return jsonify({"success": True, "data": {"messages": payload["messages"], "image_asset_id": image_asset_id, "board_actions": board_actions}}), 200


@projects_bp.patch("/api/projects/<project_id>")
def update_project(project_id):
    try:
        project = _repository().update(project_id, request.get_json(silent=True))
    except ProjectValidationError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    if project is None:
        return jsonify({"success": False, "error": "Проект не найден."}), 404
    return jsonify({"success": True, "data": project}), 200


@projects_bp.delete("/api/projects/<project_id>")
def delete_project(project_id):
    stored_paths = _repository().remove_project(project_id)
    if stored_paths is None:
        return jsonify({"success": False, "error": "Проект не найден."}), 404
    root = Path(current_app.config.get("PROJECT_UPLOAD_DIR", "data/uploads")).resolve()
    for stored_path in stored_paths:
        path = Path(stored_path).resolve()
        if root in path.parents:
            path.unlink(missing_ok=True)
    return jsonify({"success": True}), 200


@projects_bp.post("/api/projects/<project_id>/assets")
def upload_project_assets(project_id):
    project = _repository().get(project_id)
    if project is None:
        return jsonify({"success": False, "error": "Проект не найден."}), 404
    files = request.files.getlist("files")
    kind = request.form.get("kind", "reference")
    if kind not in {"object", "reference"}:
        return jsonify({"success": False, "error": "kind должен быть object или reference."}), 400
    if not files or any(not item.filename for item in files):
        return jsonify({"success": False, "error": "Выберите хотя бы один файл."}), 400
    if len(files) > 20:
        return jsonify({"success": False, "error": "В один проект можно загрузить не более 20 файлов за раз."}), 400

    root = Path(current_app.config.get("PROJECT_UPLOAD_DIR", "data/uploads"))
    stored = []
    allowed_types = {"image/jpeg", "image/png", "image/webp"}
    prepared_files = []
    for item in files:
        if item.mimetype not in allowed_types:
            return jsonify({"success": False, "error": "Разрешены только изображения JPG, PNG и WEBP."}), 400
        content = item.read()
        if not content or len(content) > 10 * 1024 * 1024:
            return jsonify({"success": False, "error": "Изображение пустое или превышает 10 МБ."}), 400
        try:
            normalized, _ = _prepare_image(content, item.filename)
        except ReferenceAnalysisError as exc:
            return jsonify({"success": False, "error": str(exc)}), 400
        safe_name = secure_filename(item.filename) or "image"
        safe_name = f"{Path(safe_name).stem}.jpg"
        prepared_files.append((safe_name, normalized))

    for safe_name, content in prepared_files:
        relative = Path(project_id) / f"{uuid.uuid4().hex}_{safe_name}"
        destination = root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
        asset = _repository().add_asset(
            project_id, kind=kind, filename=safe_name,
            content_type="image/jpeg", storage_path=str(destination),
        )
        if asset is None:
            destination.unlink(missing_ok=True)
            return jsonify({"success": False, "error": "Проект не найден."}), 404
        stored.append({key: asset[key] for key in ("id", "kind", "filename", "content_type", "created_at")})
    if request.form.get("replace") == "1":
        removed_paths = _repository().remove_assets_except(project_id, kind, [item["id"] for item in stored])
        root_resolved = root.resolve()
        for stored_path in removed_paths:
            old_path = Path(stored_path).resolve()
            if root_resolved in old_path.parents:
                old_path.unlink(missing_ok=True)
    return jsonify({"success": True, "data": stored}), 201


@projects_bp.get("/api/projects/<project_id>/assets/<asset_id>")
def get_project_asset(project_id, asset_id):
    project = _repository().get(project_id)
    if project is None:
        return jsonify({"success": False, "error": "Проект не найден."}), 404
    # Resolve storage path through the DB, but expose content only for project assets.
    with _repository()._connection() as connection:
        row = connection.execute(
            "SELECT storage_path, content_type, filename FROM project_assets WHERE id = ? AND project_id = ?",
            (asset_id, project_id),
        ).fetchone()
    if row is None:
        return jsonify({"success": False, "error": "Файл не найден."}), 404
    path = Path(row["storage_path"]).resolve()
    root = Path(current_app.config.get("PROJECT_UPLOAD_DIR", "data/uploads")).resolve()
    if root not in path.parents or not path.is_file():
        return jsonify({"success": False, "error": "Файл не найден."}), 404
    inline = request.args.get("inline") == "1"
    return send_file(path, mimetype=row["content_type"], as_attachment=not inline, download_name=row["filename"])


@projects_bp.delete("/api/projects/<project_id>/assets/<asset_id>")
def delete_project_asset(project_id, asset_id):
    project = _repository().get(project_id)
    if project is None:
        return jsonify({"success": False, "error": "Проект не найден."}), 404
    stored_path = _repository().remove_asset(project_id, asset_id)
    if stored_path is None:
        return jsonify({"success": False, "error": "Файл не найден."}), 404
    path = Path(stored_path).resolve()
    root = Path(current_app.config.get("PROJECT_UPLOAD_DIR", "data/uploads")).resolve()
    if root in path.parents:
        path.unlink(missing_ok=True)
    return jsonify({"success": True}), 200


@projects_bp.post("/api/projects/<project_id>/artifacts")
def save_project_artifact(project_id):
    payload = request.get_json(silent=True) or {}
    kind = payload.get("kind")
    if kind not in {"analysis", "brief", "quick_direction", "moodboard", "design_board", "palette", "typography", "reference_link"}:
        return jsonify({"success": False, "error": "Недопустимый тип материала проекта."}), 400
    artifact_payload = payload.get("payload")
    if not isinstance(artifact_payload, dict):
        return jsonify({"success": False, "error": "payload должен быть JSON-объектом."}), 400
    if kind == "quick_direction":
        project = _repository().get(project_id)
        direction = artifact_payload.get("direction")
        changes = direction.get("changes") if isinstance(direction, dict) else None
        if project is None:
            return jsonify({"success": False, "error": "Проект не найден."}), 404
        if project.get("mode") != "quick":
            return jsonify({"success": False, "error": "Quick-направления можно сохранять только в Quick-проекты."}), 400
        if (not isinstance(direction, dict) or not isinstance(direction.get("title"), str)
                or not direction["title"].strip() or len(direction["title"]) > 100
                or not isinstance(direction.get("concept"), str) or not direction["concept"].strip() or len(direction["concept"]) > 280
                or not isinstance(changes, list) or not 1 <= len(changes) <= 4):
            return jsonify({"success": False, "error": "Направление имеет некорректный формат."}), 400
        for change in changes:
            if (not isinstance(change, dict)
                    or any(not isinstance(change.get(key), str) or not change[key].strip() or len(change[key]) > limit
                           for key, limit in (("area", 100), ("action", 280), ("reason", 280)))):
                return jsonify({"success": False, "error": "Изменения направления заполнены некорректно."}), 400
        if len(json.dumps(artifact_payload, ensure_ascii=False)) > 12_000:
            return jsonify({"success": False, "error": "Направление слишком большое для сохранения."}), 413
    if kind in {"moodboard", "design_board", "palette", "typography"}:
        project = _repository().get(project_id)
        if project is None:
            return jsonify({"success": False, "error": "Проект не найден."}), 404
        if kind != "design_board" and project.get("mode") != "pro":
            return jsonify({"success": False, "error": "Инструменты доступны в Pro-проектах."}), 400
    if kind == "palette":
        validation_error = _validate_palette(artifact_payload)
        if validation_error:
            return jsonify({"success": False, "error": validation_error}), 400
    if kind == "typography":
        validation_error = _validate_typography(artifact_payload)
        if validation_error:
            return jsonify({"success": False, "error": validation_error}), 400
    if kind == "design_board":
        if len(json.dumps(artifact_payload, ensure_ascii=False)) > 80_000_000:
            return jsonify({"success": False, "error": "Доска слишком большая для сохранения (максимум 80 МБ)."}), 413
    if kind == "moodboard":
        items = artifact_payload.get("items")
        if not isinstance(items, list) or len(items) > 100:
            return jsonify({"success": False, "error": "Moodboard должен содержать не более 100 карточек."}), 400
        with _repository()._connection() as connection:
            valid_assets = {row["id"] for row in connection.execute(
                "SELECT id FROM project_assets WHERE project_id = ? AND kind = 'reference'", (project_id,)
            ).fetchall()}
        for item in items:
            if not isinstance(item, dict) or item.get("type") not in {"reference", "note", "circle", "rectangle", "text", "stroke", "line", "arrow"}:
                return jsonify({"success": False, "error": "Недопустимый элемент Moodboard."}), 400
            item["id"] = item.get("id") if isinstance(item.get("id"), str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", item["id"]) else str(uuid.uuid4())
            if item["type"] == "reference" and item.get("asset_id") not in valid_assets:
                return jsonify({"success": False, "error": "Референс не принадлежит этому проекту."}), 400
            if item["type"] == "note" and not isinstance(item.get("text"), str):
                return jsonify({"success": False, "error": "Заметка должна быть текстом."}), 400
            if item["type"] in {"note", "text"} and not isinstance(item.get("text", ""), str):
                return jsonify({"success": False, "error": "Текст карточки должен быть строкой."}), 400
            if item["type"] in {"note", "text"}:
                item["text"] = item.get("text", "")[:1000]
            for coordinate in ("x", "y", "w", "h"):
                if coordinate in item and (not isinstance(item[coordinate], (int, float)) or abs(item[coordinate]) > 1000000):
                    return jsonify({"success": False, "error": "Некорректные размеры или координаты карточки."}), 400
            if item["type"] == "stroke":
                points = item.get("points")
                if not isinstance(points, list) or not 2 <= len(points) <= 500 or any(not isinstance(point, list) or len(point) != 2 or any(not isinstance(value, (int, float)) or abs(value) > 1000000 for value in point) for point in points) or not isinstance(item.get("fill"), str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", item["fill"]):
                    return jsonify({"success": False, "error": "Некорректные данные линии кисти."}), 400
            if not isinstance(item.get("color", "#fff4e8"), str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", item.get("color", "#fff4e8")):
                return jsonify({"success": False, "error": "Цвет карточки должен быть HEX-кодом."}), 400
    if kind == "reference_link":
        project = _repository().get(project_id)
        if project is None:
            return jsonify({"success": False, "error": "Проект не найден."}), 404
        if project.get("mode") != "pro":
            return jsonify({"success": False, "error": "Ссылки на внешние референсы доступны в Pro-проектах."}), 400
        url = artifact_payload.get("url")
        try:
            parsed_url = urlsplit(url) if isinstance(url, str) and len(url) <= 2048 else None
            valid_url = (parsed_url and parsed_url.scheme in {"http", "https"}
                         and parsed_url.hostname and not parsed_url.username and not parsed_url.password)
        except ValueError:
            valid_url = False
        if not valid_url:
            return jsonify({"success": False, "error": "Ссылка должна быть корректным HTTP(S)-адресом."}), 400
        artifact_payload = {"url": url, "host": parsed_url.hostname}
    serialized_payload = json.dumps(artifact_payload, ensure_ascii=False, separators=(",", ":"))
    if kind in {"analysis", "brief"}:
        artifact, created = _repository().save_project_artifact(
            project_id, kind=kind, payload=serialized_payload,
        )
    else:
        artifact = _repository().add_artifact(project_id, kind=kind, payload=serialized_payload)
        created = True
    if artifact is None:
        return jsonify({"success": False, "error": "Проект не найден."}), 404
    artifact["payload"] = artifact_payload
    return jsonify({"success": True, "data": artifact}), (201 if created else 200)


@projects_bp.put("/api/projects/<project_id>/artifacts/<artifact_id>")
def update_project_artifact(project_id, artifact_id):
    project = _repository().get(project_id)
    if project is None:
        return jsonify({"success": False, "error": "Проект не найден."}), 404
    payload = request.get_json(silent=True) or {}
    kind = payload.get("kind")
    board = payload.get("payload")
    if kind not in {"moodboard", "design_board", "palette", "typography"}:
        return jsonify({"success": False, "error": "Недопустимый тип данных доски."}), 400
    if kind != "design_board" and project.get("mode") != "pro":
        return jsonify({"success": False, "error": "Инструменты доступны в Pro-проектах."}), 400
    if kind == "design_board":
        if not isinstance(board, dict) or len(json.dumps(board, ensure_ascii=False)) > 80_000_000:
            return jsonify({"success": False, "error": "Некорректная или слишком большая доска (максимум 80 МБ)."}), 400
        saved = _repository().update_artifact(
            project_id, artifact_id,
            payload=json.dumps(board, ensure_ascii=False, separators=(",", ":")), kind=kind,
        )
        if saved is None:
            return jsonify({"success": False, "error": "Доска не найдена."}), 404
        saved["payload"] = board
        return jsonify({"success": True, "data": saved}), 200
    if kind == "palette":
        validation_error = _validate_palette(board)
        if validation_error:
            return jsonify({"success": False, "error": validation_error}), 400
        saved = _repository().update_artifact(
            project_id, artifact_id,
            payload=json.dumps(board, ensure_ascii=False, separators=(",", ":")), kind=kind,
        )
        if saved is None:
            return jsonify({"success": False, "error": "Палитра не найдена."}), 404
        saved["payload"] = board
        return jsonify({"success": True, "data": saved}), 200
    if kind == "typography":
        validation_error = _validate_typography(board)
        if validation_error:
            return jsonify({"success": False, "error": validation_error}), 400
        saved = _repository().update_artifact(
            project_id, artifact_id,
            payload=json.dumps(board, ensure_ascii=False, separators=(",", ":")), kind=kind,
        )
        if saved is None:
            return jsonify({"success": False, "error": "Типографическая система не найдена."}), 404
        saved["payload"] = board
        return jsonify({"success": True, "data": saved}), 200
    items = board.get("items") if isinstance(board, dict) else None
    if not isinstance(items, list) or len(items) > 100:
        return jsonify({"success": False, "error": "Moodboard должен содержать не более 100 карточек."}), 400
    with _repository()._connection() as connection:
        valid_assets = {row["id"] for row in connection.execute(
            "SELECT id FROM project_assets WHERE project_id = ? AND kind = 'reference'", (project_id,)
        ).fetchall()}
    for item in items:
        if not isinstance(item, dict) or item.get("type") not in {"reference", "note", "circle", "rectangle", "text", "stroke", "line", "arrow"}:
            return jsonify({"success": False, "error": "Недопустимый элемент Moodboard."}), 400
        item["id"] = item.get("id") if isinstance(item.get("id"), str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", item["id"]) else str(uuid.uuid4())
        if item["type"] == "reference" and item.get("asset_id") not in valid_assets:
            return jsonify({"success": False, "error": "Референс не принадлежит этому проекту."}), 400
        if item["type"] in {"note", "text"} and not isinstance(item.get("text", ""), str):
            return jsonify({"success": False, "error": "Текст карточки должен быть строкой."}), 400
        if item["type"] in {"note", "text"}:
            item["text"] = item.get("text", "")[:1000]
        for coordinate in ("x", "y", "w", "h"):
            if coordinate in item and (not isinstance(item[coordinate], (int, float)) or abs(item[coordinate]) > 1000000):
                return jsonify({"success": False, "error": "Некорректные размеры или координаты карточки."}), 400
        if item["type"] == "stroke":
            points = item.get("points")
            if not isinstance(points, list) or not 2 <= len(points) <= 500 or any(not isinstance(point, list) or len(point) != 2 or any(not isinstance(value, (int, float)) or abs(value) > 1000000 for value in point) for point in points):
                return jsonify({"success": False, "error": "Некорректные данные линии кисти."}), 400
            if not isinstance(item.get("fill"), str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", item["fill"]):
                return jsonify({"success": False, "error": "Некорректный цвет линии кисти."}), 400
        if not isinstance(item.get("color", "#fff4e8"), str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", item.get("color", "#fff4e8")):
            return jsonify({"success": False, "error": "Цвет карточки должен быть HEX-кодом."}), 400
        item["color"] = item.get("color", "#fff4e8")
    saved = _repository().update_artifact(
        project_id, artifact_id, payload=json.dumps(board, ensure_ascii=False, separators=(",", ":")), kind=kind
    )
    if saved is None:
        return jsonify({"success": False, "error": "Доска не найдена."}), 404
    saved["payload"] = board
    return jsonify({"success": True, "data": saved}), 200

"""HTTP-клиент для локального Ollama API."""

from __future__ import annotations

import logging
import os
from typing import Any

import requests

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = "http://ollama:11434"
DEFAULT_MODEL = "qwen3-vl:4b"


class OllamaClientError(RuntimeError):
    """Ошибка соединения с Ollama или выполнения запроса к модели."""


def get_base_url() -> str:
    return os.getenv("OLLAMA_BASE_URL", DEFAULT_BASE_URL).rstrip("/")


def get_model_name() -> str:
    return os.getenv("OLLAMA_MODEL", DEFAULT_MODEL)


def is_ollama_available() -> tuple[bool, str]:
    """Проверяет доступность Ollama и возвращает короткий статус."""
    try:
        response = requests.get(f"{get_base_url()}/api/tags", timeout=5)
        response.raise_for_status()
        payload = response.json()
        installed = {
            item.get("name") or item.get("model")
            for item in payload.get("models", [])
            if isinstance(item, dict)
        }
        model_name = get_model_name()
        if model_name not in installed:
            return False, (
                f"Ollama доступна, но модель {model_name} ещё не скачана. "
                f"Выполните: docker compose exec ollama ollama pull {model_name}"
            )
        return True, "Ollama и выбранная модель доступны."
    except requests.RequestException as exc:
        logger.warning("Ollama health-check failed: %s", exc)
        return False, "Не удаётся подключиться к Ollama. Проверьте контейнер Ollama."


def chat(
    prompt: str,
    images: list[bytes] | None = None,
    *,
    timeout: tuple[int, int] = (10, 600),
) -> str:
    """Отправляет текст и необязательные изображения в локальную модель."""
    import base64

    payload: dict[str, Any] = {
        "model": get_model_name(),
        "messages": [
            {
                "role": "user",
                "content": prompt,
            }
        ],
        "stream": False,
        # Для Qwen отключаем отдельный режим рассуждений:
        # приложению нужен итоговый JSON в поле message.content.
        "think": False,
        "format": "json",
        "options": {
            "temperature": 0.2,
            "num_ctx": 16384,
            "num_predict": 4500,
        },
        "keep_alive": "10m",
    }

    if images:
        payload["messages"][0]["images"] = [
            base64.b64encode(image).decode("ascii") for image in images
        ]

    try:
        response = requests.post(
            f"{get_base_url()}/api/chat",
            json=payload,
            timeout=timeout,
        )
    except requests.Timeout as exc:
        raise OllamaClientError(
            "Локальная нейросеть не успела завершить анализ за отведённое время. "
            "Попробуйте загрузить меньше изображений."
        ) from exc
    except requests.ConnectionError as exc:
        raise OllamaClientError(
            "Не удалось подключиться к Ollama. Убедитесь, что AI-контейнер запущен."
        ) from exc
    except requests.RequestException as exc:
        raise OllamaClientError("Ошибка при отправке запроса в Ollama.") from exc

    if response.status_code == 404:
        raise OllamaClientError(
            f"Модель {get_model_name()} не найдена. "
            "Скачайте её командой: docker compose exec ollama ollama pull "
            f"{get_model_name()}"
        )

    if not response.ok:
        logger.error(
            "Ollama returned HTTP %s: %s",
            response.status_code,
            response.text[:1000],
        )
        raise OllamaClientError(
            f"Ollama вернула ошибку HTTP {response.status_code}. "
            "Подробности доступны в логах контейнера."
        )

    try:
        result = response.json()
    except ValueError as exc:
        logger.error("Ollama вернула не-JSON ответ: %s", response.text[:1000])
        raise OllamaClientError(
            "Ollama вернула ответ в неизвестном формате."
        ) from exc

    message = result.get("message", {}) if isinstance(result, dict) else {}
    if not isinstance(message, dict):
        logger.error("Неожиданная структура ответа Ollama: %s", str(result)[:1000])
        raise OllamaClientError(
            "Ollama вернула ответ без корректного объекта message."
        )

    content = message.get("content", "")
    if not isinstance(content, str) or not content.strip():
        thinking = message.get("thinking", "")
        logger.error(
            "Пустой content от Ollama. Ключи ответа: %s; ключи message: %s; "
            "длина thinking: %s; done: %s; done_reason: %s.",
            list(result.keys()) if isinstance(result, dict) else "не dict",
            list(message.keys()),
            len(thinking) if isinstance(thinking, str) else "не строка",
            result.get("done") if isinstance(result, dict) else None,
            result.get("done_reason") if isinstance(result, dict) else None,
        )
        raise OllamaClientError(
            "Ollama завершила запрос, но не вернула итоговый текст в content. "
            "Подробности доступны в логах backend."
        )

    return content

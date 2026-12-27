"""HTTP-клиент для локального Ollama API."""

from __future__ import annotations

import logging
import os
from typing import Any

import requests

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = "http://ollama:11434"
DEFAULT_MODEL = "qwen3-vl:4b-instruct"
DEFAULT_NUM_PREDICT = 5500
DEFAULT_NUM_CTX = 24576
DEFAULT_NUM_GPU = -1


class OllamaClientError(RuntimeError):
    """Ошибка соединения с Ollama или выполнения запроса к модели."""


def get_base_url() -> str:
    return os.getenv("OLLAMA_BASE_URL", DEFAULT_BASE_URL).rstrip("/")


def get_model_name() -> str:
    return os.getenv("OLLAMA_MODEL", DEFAULT_MODEL)


def get_num_ctx() -> int:
    """Возвращает лимит контекста из окружения с безопасным значением по умолчанию."""
    raw_value = os.getenv("OLLAMA_NUM_CTX", str(DEFAULT_NUM_CTX))
    try:
        value = int(raw_value)
    except (TypeError, ValueError):
        logger.warning("Некорректный OLLAMA_NUM_CTX=%r; используется %s", raw_value, DEFAULT_NUM_CTX)
        return DEFAULT_NUM_CTX
    if value < 4096:
        logger.warning("OLLAMA_NUM_CTX=%s слишком мал; используется %s", value, DEFAULT_NUM_CTX)
        return DEFAULT_NUM_CTX
    return value


def get_num_gpu() -> int:
    """Returns how many model layers Ollama should place on GPU; -1 is automatic."""
    raw_value = os.getenv("OLLAMA_NUM_GPU", str(DEFAULT_NUM_GPU))
    try:
        value = int(raw_value)
    except (TypeError, ValueError):
        logger.warning("Некорректный OLLAMA_NUM_GPU=%r; используется автоматическое распределение", raw_value)
        return DEFAULT_NUM_GPU
    if value < -1:
        logger.warning("OLLAMA_NUM_GPU=%s недопустим; используется автоматическое распределение", value)
        return DEFAULT_NUM_GPU
    return value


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
    think: bool = False,
    num_predict: int = DEFAULT_NUM_PREDICT,
    num_ctx: int | None = None,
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
        "think": think,
        "format": "json",
        "options": {
            "temperature": 0.2,
            "num_ctx": num_ctx if isinstance(num_ctx, int) and num_ctx >= 4096 else get_num_ctx(),
            "num_predict": num_predict,
            "num_gpu": get_num_gpu(),
        },
        "keep_alive": os.getenv("OLLAMA_KEEP_ALIVE", "30m"),
    }

    if images:
        payload["messages"][0]["images"] = [
            base64.b64encode(image).decode("ascii") for image in images
        ]

    logger.info(
        "Ollama request: model=%s images=%d think=%s num_predict=%d num_ctx=%d num_gpu=%d format=%s",
        payload["model"],
        len(images or []),
        payload["think"],
        num_predict,
        payload["options"]["num_ctx"],
        payload["options"]["num_gpu"],
        payload["format"],
    )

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
            "Ollama returned HTTP %s; response_length=%d",
            response.status_code,
            len(response.text),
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
    thinking = message.get("thinking", "")
    content_length = len(content) if isinstance(content, str) else 0
    thinking_length = len(thinking) if isinstance(thinking, str) else 0
    done_reason = result.get("done_reason") if isinstance(result, dict) else None
    eval_count = result.get("eval_count") if isinstance(result, dict) else None
    prompt_eval_count = result.get("prompt_eval_count") if isinstance(result, dict) else None

    # Время работы Ollama приходит в наносекундах.
    total_duration = result.get("total_duration", 0) / 1_000_000_000
    load_duration = result.get("load_duration", 0) / 1_000_000_000
    prompt_eval_duration = result.get("prompt_eval_duration", 0) / 1_000_000_000
    eval_duration = result.get("eval_duration", 0) / 1_000_000_000

    logger.info(
        "Ollama performance: "
        "total=%.2fs load=%.2fs prompt_eval=%.2fs eval=%.2fs "
        "prompt_tokens=%r generated_tokens=%r done_reason=%r",
        total_duration,
        load_duration,
        prompt_eval_duration,
        eval_duration,
        prompt_eval_count,
        eval_count,
        done_reason,
    )

    logger.info(
        "Ollama response: done_reason=%r content_length=%d thinking_length=%d "
        "eval_count=%r prompt_eval_count=%r",
        done_reason,
        content_length,
        thinking_length,
        eval_count,
        prompt_eval_count,
    )
    if not isinstance(content, str) or not content.strip():
        logger.error(
            "Пустой content от Ollama. Ключи ответа: %s; ключи message: %s; "
            "длина thinking: %s; done: %s; done_reason: %s.",
            list(result.keys()) if isinstance(result, dict) else "не dict",
            list(message.keys()),
            len(thinking) if isinstance(thinking, str) else "не строка",
            result.get("done") if isinstance(result, dict) else None,
            result.get("done_reason") if isinstance(result, dict) else None,
        )
        reason = done_reason or "неизвестно"
        if reason == "length":
            raise OllamaClientError(
                "Модель исчерпала лимит генерации до выдачи итогового текста "
                f"(num_predict={num_predict}, thinking_length={thinking_length}). "
                "Проверьте instruct renderer/parser и лимит генерации."
            )
        raise OllamaClientError(
            "Ollama завершила запрос, но не вернула итоговый текст в content "
            f"(done_reason={reason}, thinking_length={thinking_length}). "
            "Проверьте конфигурацию instruct renderer/parser."
        )

    return content

"""Тесты контракта Ollama для итогового content и параметров thinking."""

import unittest
from unittest.mock import patch

from backend.ollama_client import OllamaClientError, chat


class FakeResponse:
    status_code = 200
    ok = True
    text = ""

    def __init__(self, payload):
        self.payload = payload

    def json(self):
        return self.payload


class OllamaChatTests(unittest.TestCase):
    @patch("backend.ollama_client.requests.post")
    def test_empty_content_with_thinking_is_reported_as_error(self, post):
        post.return_value = FakeResponse({
            "message": {
                "content": "",
                "thinking": "длинное рассуждение модели",
            },
            "done": True,
            "done_reason": "length",
            "eval_count": 2843,
            "prompt_eval_count": 5512,
        })

        with self.assertRaises(OllamaClientError):
            chat("Сформируй краткий JSON-бриф", num_predict=1800)

        payload = post.call_args.kwargs["json"]
        self.assertFalse(payload["think"])
        self.assertEqual(payload["format"], "json")
        self.assertEqual(payload["options"]["num_predict"], 1800)
        self.assertEqual(payload["options"]["num_ctx"], 24576)
        self.assertIn("num_gpu", payload["options"])

        # Диагностические метрики не должны содержать prompt или изображения.
        # Они проверяются отдельным успешным вызовом ниже через logging.

    @patch("backend.ollama_client.requests.post")
    def test_chat_returns_non_empty_content(self, post):
        post.return_value = FakeResponse({
            "message": {"content": '{"concept":"Готово"}', "thinking": ""},
            "done": True,
            "done_reason": "stop",
        })

        result = chat("Сформируй краткий JSON-бриф", num_predict=1800, num_ctx=4096)

        self.assertEqual(result, '{"concept":"Готово"}')
        self.assertEqual(post.call_args.kwargs["json"]["options"]["num_ctx"], 4096)

    @patch("backend.ollama_client.requests.post")
    def test_chat_passes_requested_gpu_layer_count(self, post):
        post.return_value = FakeResponse({"message": {"content": "ok"}, "done": True})
        with patch.dict("os.environ", {"OLLAMA_NUM_GPU": "30"}):
            chat("Ответь коротко")
        payload = post.call_args.kwargs["json"]
        self.assertEqual(payload["options"]["num_gpu"], 30)


    @patch("backend.ollama_client.requests.post")
    def test_response_metrics_are_logged_without_response_body(self, post):
        post.return_value = FakeResponse({
            "message": {"content": "", "thinking": "reasoning"},
            "done_reason": "length",
            "eval_count": 12,
            "prompt_eval_count": 34,
        })

        with self.assertLogs("backend.ollama_client", level="INFO") as logs:
            with self.assertRaises(OllamaClientError):
                chat("json")

        output = "\n".join(logs.output)
        self.assertIn("done_reason='length'", output)
        self.assertIn("content_length=0", output)
        self.assertIn("thinking_length=9", output)
        self.assertIn("eval_count=12", output)
        self.assertIn("prompt_eval_count=34", output)
        self.assertNotIn("reasoning", output)


if __name__ == "__main__":
    unittest.main()

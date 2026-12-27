"""Проверки локальной конфигурации Ollama без скачивания модели."""

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.ollama_client import DEFAULT_MODEL, get_num_ctx, get_num_gpu


ROOT = Path(__file__).resolve().parents[1]


class OllamaSetupConfigTests(unittest.TestCase):
    def test_default_model_is_local_instruct_variant(self):
        self.assertEqual(DEFAULT_MODEL, "qwen3-vl:4b-instruct")

    def test_modelfile_uses_existing_base_weights_and_instruct_parser(self):
        modelfile = (ROOT / "Modelfile").read_text(encoding="utf-8")
        self.assertIn("FROM qwen3-vl:4b", modelfile)
        self.assertIn("RENDERER qwen3-vl-instruct", modelfile)
        self.assertIn("PARSER qwen3-vl-instruct", modelfile)

    def test_compose_downloads_base_and_creates_instruct_alias_before_backend(self):
        compose = (ROOT / "compose.yaml").read_text(encoding="utf-8")
        self.assertIn("./Modelfile:/Modelfile:ro", compose)
        self.assertIn('entrypoint: ["/bin/sh", "-c"]', compose)
        self.assertIn("command:\n      - |", compose)
        self.assertIn("ollama show qwen3-vl:4b", compose)
        self.assertIn("ollama pull qwen3-vl:4b", compose)
        self.assertIn("ollama show qwen3-vl:4b-instruct", compose)
        self.assertIn("ollama create qwen3-vl:4b-instruct", compose)
        self.assertIn("service_completed_successfully", compose)
        self.assertIn("OLLAMA_MODEL: qwen3-vl:4b-instruct", compose)
        self.assertNotIn("capabilities: [gpu]", compose)

    def test_gpu_is_an_explicit_optional_override(self):
        compose = (ROOT / "compose.gpu.yaml").read_text(encoding="utf-8")
        self.assertIn("capabilities:", compose)
        self.assertIn("[gpu]", compose)
        self.assertIn("OLLAMA_NUM_GPU: ${OLLAMA_NUM_GPU:-30}", compose)

    def test_num_ctx_can_be_overridden_and_invalid_value_falls_back(self):
        with patch.dict(os.environ, {"OLLAMA_NUM_CTX": "32768"}):
            self.assertEqual(get_num_ctx(), 32768)
        with patch.dict(os.environ, {"OLLAMA_NUM_CTX": "bad"}):
            self.assertEqual(get_num_ctx(), 24576)

    def test_num_gpu_can_be_overridden_and_invalid_value_uses_automatic(self):
        with patch.dict(os.environ, {"OLLAMA_NUM_GPU": "30"}):
            self.assertEqual(get_num_gpu(), 30)
        with patch.dict(os.environ, {"OLLAMA_NUM_GPU": "bad"}):
            self.assertEqual(get_num_gpu(), -1)


if __name__ == "__main__":
    unittest.main()

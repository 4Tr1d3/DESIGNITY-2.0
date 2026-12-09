# Журнал использования MCP — Designity

## Подключённые серверы

Конфигурация: `.vscode/mcp.json`.

- Microsoft Learn MCP: `https://learn.microsoft.com/api/mcp`
- DeepWiki MCP: `https://mcp.deepwiki.com/mcp`

## Microsoft Learn MCP

- Инструмент: `microsoft_docs_search`.
- Запрос: `Ollama Qwen3-VL multimodal image API structured JSON response`.
- Результат: поиск вернул общие материалы об изображениях, мультимодальном вводе и структурированных выходах. Точного API-руководства Ollama + Qwen3-VL среди результатов не было.
- Использование: общий технический контекст. Точные сведения об Ollama/Qwen3-VL в проектном исследовании основаны на DeepWiki.
- Скриншот страницы результата: `docs/screenshots/mcp-microsoft-learn-search.png`.

## DeepWiki MCP

- Инструмент: `ask_wiki_question`.
- Репозиторий: `ollama/ollama`.
- Запрос: поддержка Qwen3-VL, передача изображений через Ollama API и структурированный JSON.
- Результат: описаны `/api/chat`, массив изображений и параметры структурированного вывода; MCP вернул успешный ответ.
- Использование: справка для изучения интеграции Ollama и мультимодальных запросов; MCP не является функцией Designity.
- Ссылка на результат: https://deepwiki.com/search/ef657d86-261d-47d2-81d8-0922ec63e6f8
- Скриншот страницы результата: `docs/screenshots/mcp-deepwiki-search.png`.

Подробные параметры и оговорки: [docs/mcp-evidence.md](docs/mcp-evidence.md). Скриншоты фиксируют страницы результатов, а не интерфейс запуска инструментов; они не описываются как записи экрана вызовов.

## Проверка

- [x] Серверы объявлены в `.vscode/mcp.json`.
- [x] В документации зафиксирован Microsoft Learn `microsoft_docs_search` и результаты поиска.
- [x] В документации зафиксирован DeepWiki `ask_wiki_question`, успешный ответ и ссылка на результат.
- [x] Снимки страниц результатов находятся в `docs/screenshots/`.
- [x] В журнале указаны имена инструментов, запросы и краткие результаты.

## Агентные роли и Skills

Инструкции находятся в `.github/skills/analyst/SKILL.md`, `.github/skills/designer/SKILL.md`, `.github/skills/developer/SKILL.md` и `.github/skills/qa/SKILL.md`. Прослеживаемая передача артефактов и пределы подтверждения описаны в [docs/skills-handoff-evidence.md](docs/skills-handoff-evidence.md).

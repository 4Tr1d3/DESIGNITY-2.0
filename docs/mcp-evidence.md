# MCP technical verification evidence

Date: 2026-12-02
Project: DESIGNITY

## Scope

Read-only verification of the MCP configuration and the two servers declared in `.vscode/mcp.json`. No architecture, Qwen3-VL model choice, Docker volumes, or application code was changed.

## Configuration inspected

File: `.vscode/mcp.json`

```json
{
  "servers": {
    "microsoft-learn": {
      "type": "http",
      "url": "https://learn.microsoft.com/api/mcp"
    },
    "deepwiki": {
      "type": "http",
      "url": "https://mcp.deepwiki.com/mcp"
    }
  }
}
```

Both entries use HTTP transport and valid MCP endpoint URLs.

## Connected servers and available tools

| Server | Connected | Tools discovered |
|---|---:|---|
| `microsoft-learn` | Yes | `microsoft_docs_search`, `microsoft_docs_fetch`, `microsoft_code_sample_search` |
| `deepwiki` | Yes | `read_wiki_structure`, `read_wiki_contents`, `ask_wiki_question` |

## Real MCP calls

### DeepWiki — successful call

- Server: `deepwiki`
- Tool: `ask_wiki_question`
- Parameters:

```json
{
  "repoName": "ollama/ollama",
  "question": "How does Ollama support multimodal vision models such as Qwen3-VL? Explain how images are passed through the API and how structured JSON responses can be requested or produced. Include relevant API endpoints, request parameters, and limitations, grounded in the repository documentation."
}
```

- MCP result status: `isError: false`
- Result reference returned by MCP: `https://deepwiki.com/search/ef657d86-261d-47d2-81d8-0922ec63e6f8`

The returned DeepWiki result states:

1. Native Ollama uses `POST /api/chat`; image data is supplied in a message `images` array as base64 in REST requests.
2. The OpenAI-compatible endpoint is `POST /v1/chat/completions`; the example uses model `qwen3-vl:8b` and a user message containing text plus an `image_url` content part with a base64 data URL.
3. Native structured output uses `format: "json"` or a JSON schema in `format`; `stream: false` requests one response object.
4. OpenAI-compatible structured output is exposed through `response_format`.
5. The result notes that image URLs are unsupported in the OpenAI-compatible feature list, while base64 images and arrays of content parts are supported.
6. Ollama Cloud currently does not support structured outputs, according to the returned repository documentation summary.

### Microsoft Learn — successful call

- Server: `microsoft-learn`
- Tool: `microsoft_docs_search`
- Parameters:

```json
{
  "query": "Ollama Qwen3-VL multimodal image API structured JSON response"
}
```

- MCP result status: `isError: false`
- Returned results included Microsoft Learn pages on structured outputs for multimodal images, multimodal content, and Ollama integration. The search did not return an exact Ollama + Qwen3-VL API reference, so the precise Qwen3-VL/Ollama claims above are attributed to the DeepWiki call.

## Evidence screenshots

- `docs/screenshots/mcp-deepwiki-search.png` — browser capture of the DeepWiki result page linked by the MCP call.
- `docs/screenshots/mcp-microsoft-learn-search.png` — browser capture of the Microsoft Learn search result page used to corroborate multimodal and structured-output concepts.

These are captures of result pages, not necessarily recordings of the tool invocation itself. Invocation details and returned result summaries above are the textual record; a screenshot alone should not be described as proof of the invocation UI.

## Verification conclusion

Both configured MCP servers are connected and expose callable tools. The DeepWiki tool call completed successfully and returned repository-grounded information directly relevant to Ollama + Qwen3-VL image input and structured responses. The Microsoft Learn tool call also completed successfully, but its results were broader and not a substitute for the exact DeepWiki repository evidence.

No manual MCP setup is required for these two configured servers in the current environment.

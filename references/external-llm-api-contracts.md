# External LLM API Contracts — HellGate

Standard HTTP+JSON request formats for user-supplied External API Keys (executed via stdlib `urllib.request`, never logged with credentials).

## 1. Google Gemini (`provider: "gemini"`)
- **Base URL:** `https://generativelanguage.googleapis.com/v1beta`
- **Endpoint:** `POST {base_url}/models/{model}:generateContent`
- **Headers:** `Content-Type: application/json`, `x-goog-api-key: {api_key}`
- **Default Model:** `gemini-2.5-flash` (configurable per route/key)
- **Body:** `{"contents": [{"role": "user", "parts": [{"text": prompt}]}]}`

## 2. OpenAI / OpenRouter / Custom OpenAI-Compatible (`provider: "openai" | "openrouter" | "openai-compatible"`)
- **Base URLs:**
  - `openai`: `https://api.openai.com/v1`
  - `openrouter`: `https://openrouter.ai/api/v1`
  - `openai-compatible`: user-provided `https://...` (validated scheme `http`/`https`)
- **Endpoint:** `POST {base_url}/chat/completions`
- **Headers:** `Content-Type: application/json`, `Authorization: Bearer {api_key}`
- **Body:** `{"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2}`

## 3. Anthropic Messages API (`provider: "anthropic"`)
- **Base URL:** `https://api.anthropic.com/v1`
- **Endpoint:** `POST {base_url}/messages`
- **Headers:** `Content-Type: application/json`, `x-api-key: {api_key}`, `anthropic-version: 2023-06-01`
- **Body:** `{"model": model, "max_tokens": 4096, "messages": [{"role": "user", "content": prompt}]}`

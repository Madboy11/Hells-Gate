# External API Key Vault & Task Routing Matrix

Hell'sGate includes a zero-dependency multi-provider HTTP client (`src/hellgate/keys.py`), OS keychain integration (`src/hellgate/secrets.py`), and a per-capability **Task Routing Matrix** (`src/hellgate/router.py`) so you control exactly which agent account or API key powers every action.

---

## 1. Supported LLM Providers

| Provider ID | Default Base URL | Auth Header | Default Model Hint |
|---|---|---|---|
| `gemini` | `https://generativelanguage.googleapis.com/v1beta` | `x-goog-api-key` | `gemini-2.5-flash` |
| `openai` | `https://api.openai.com/v1` | `Authorization: Bearer` | Configurable |
| `anthropic` | `https://api.anthropic.com/v1` | `x-api-key` + `anthropic-version: 2023-06-01` | Configurable |
| `openrouter` | `https://openrouter.ai/api/v1` | `Authorization: Bearer` | Configurable |
| `openai-compatible` | Custom `http://` or `https://` URL (e.g., Ollama / vLLM / LM Studio) | `Authorization: Bearer` | Configurable |

*(See [`references/external-llm-api-contracts.md`](../references/external-llm-api-contracts.md) for exact JSON request shapes.)*

---

## 2. How Secrets Are Stored (`secrets.py`)

When you save an External API key in **Agents & Keys** or via `hellsgate key add`:

1. **Primary OS Keyring Backend:**
   - **Linux:** `secret-tool store/lookup/clear` via GNOME Keyring / D-Bus Secret Service (when `DBUS_SESSION_BUS_ADDRESS` is active and `HELLGATE_DISABLE_KEYRING` is not set).
   - **macOS:** `security add-generic-password` / `find-generic-password` / `delete-generic-password` in login Keychain.
   - **Windows:** PowerShell DPAPI `ProtectedData` scoped to `CurrentUser` (`secrets.dpapi.json`).
2. **Private File Fallback (`secrets.json`):**
   Used safely in headless/CI/no-D-Bus environments with `chmod 0600` (POSIX) or user-private directory permissions, atomic writes via `.tmp` + `os.replace`.
3. **Strict Never-Expose Boundary:**
   - SQLite `external_keys` stores **only** `id`, `label`, `provider`, `base_url`, `default_model`, `secret_ref`, and `masked_preview` (e.g., `AIza...9xQp`).
   - `/api/keys`, `/api/state`, `hellsgate key list`, and crash logs **never** contain plaintext keys.

### Managing Keys via Web UI or CLI

- **Web UI:** Under **Agents & Keys -> External API Keys**, add a key, click **Test** (`POST /api/keys/test`) to send a live minimal verification call, toggle **Enabled / Disabled** (`POST /api/keys/toggle`), or **Delete** (`POST /api/keys/delete`).
- **CLI (hidden prompt, never touches shell history):**
  ```bash
  hellsgate key list
  hellsgate key add --label "Gemini Studio" --provider gemini --model gemini-2.5-flash
  hellsgate key delete <key_id>
  ```

---

## 3. Task Routing Matrix (`TaskRouter`)

Rather than hardcoding one LLM across the whole application, Hell'sGate defines **7 independent task slots** persisted in SQLite (`task_routes`):

| Task Key | Label | Default Route | Supported Target Types |
|---|---|---|---|
| `pathway_builder` | Study Pathway / Syllabus Builder | `agent` (`agy`) | `agent`, `key`, `local` (`local-parser`) |
| `tutor` | Study Concept Tutor | `agent` (`agy`) | `agent`, `key` |
| `quiz_pyq` | Quiz & PYQ Generator | `agent` (`agy`) | `agent`, `key` |
| `solution_grader` | Solution & Mistake Grader | `agent` (`agy`) | `agent`, `key` |
| `raw_ingest` | Raw Clip / Note Ingestion | `local` (`obsidian-ingest`) | `agent`, `key`, `local` |
| `yt_fallback` | YouTube Fallback Extractor | `local` (`local-transcribe`) | `agent`, `key`, `local` |
| `general_chat` | Quick Command / Agent Run | `agent` (`agy`) | `agent`, `key` |

### Target Types Explained

- **`agent:<platform_id>:<account_name>`:** Executes via headless CLI (`execute_text`) or interactive terminal (`launch_interactive`) using the selected connected platform & optional account profile. Disconnecting a platform automatically prevents dispatching to it.
- **`key:<key_id>:<model_override>`:** Sends the prompt directly via HTTPS (`urllib.request`) using the decrypted secret from `SecretStore`.
- **`local:<tool_id>`:** Invokes offline local helpers (`local-parser`, `obsidian-ingest`, `local-transcribe`) with zero external AI calls.

Update routes visually in **Agents & Keys -> Task Routing Matrix** (`POST /api/routing`) or read them via `GET /api/routing`.
